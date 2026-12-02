# Security Sweep Epic

**Status**: ✅ COMPLETED (2026-12-01). Merged to `dev` in #61; the GitHub App, the `dev` ruleset and the setting changes are done, and the first live run passed (see Live Proof). The daily schedule starts when `dev` reaches `main` (PR #59), because a schedule fires only from the default branch's copy of the workflow. Decisions 1-7 approved by the maintainer 2026-12-01 (decision 4 as "yes, with a `dev` ruleset").
**Goal**: a vulnerability in a pinned dependency is found within a day, fixed on `dev` by a bot, and offered to `main` as a PR for the maintainer's review.

**Changed during the work (2026-12-01):**
- The App variable is `SECURITY_BOT_CLIENT_ID` (the App's Client ID), not `SECURITY_BOT_APP_ID`: `actions/create-github-app-token` v3 deprecates `app-id` in favour of `client-id`.
- The token is minted with `permission-contents`, `permission-pull-requests` and `permission-issues` set to `write`, so it carries no more than the sweep uses even if the App is granted more. (fab-test relies on the App's own permissions.)
- The App must be named `pql-test-security-bot`, so `cla.yml` can allowlist `pql-test-security-bot[bot]` before the App exists.
- The script is `.github/scripts/security_sweep.py` (not `tools/`) and its tests are in `python/tests/`, which already hold the SHA-pinning, SPDX and duplicate-key guards that now cover the new files.
- The `dev` ruleset (decision 4) is a repository setting for the maintainer; [docs/security-sweep.md](../../docs/security-sweep.md) lists the required checks (exact names, taken from the check runs GitHub recorded) and why stage 3b is left out. The picker lists only checks that ran in the last 7 days, so CI must run first.
## Overview

WHY: pql-test's `security.yml` runs `pip-audit` only when something is pushed or a PR opens, and only over the runtime dependencies (`--no-dev`). An advisory published against an unchanged `uv.lock` stays unseen until someone pushes, and a flaw in a dev or test dependency is never audited. Dependabot's security PRs target `main`, which skips `dev`. The maintainer wants vulnerabilities found sooner, fixed on `dev`, and promoted to `main` only after review. CodeQL is already on (default setup, weekly) and has four open alerts to close.

**What pql-test already has (not repeated here):** gitleaks, bandit, and pip-audit on every push (`security.yml`, Stage 0 of `ci.yml`); every action pinned by commit SHA; `permissions:` on every workflow; Dependabot for pip and GitHub Actions; CodeQL default setup (`actions`, `python`); secret scanning with push protection; `SECURITY.md`. See [2026-10-28-open-source-security.md](2026-10-28-open-source-security.md) and [2026-11-03-security-audit.md](2026-11-03-security-audit.md).

**Baseline 2026-12-01:** `pip-audit` over every extra and group of `uv.lock` (68 pins) reports no known vulnerability; no open Dependabot alert; `dev` is 24 commits ahead of `main` with PR #59 open; the repository has no `SECURITY_BOT_CLIENT_ID` variable or `SECURITY_BOT_PRIVATE_KEY` secret.

**Decisions** (approved 2026-12-01; modelled on fab-test's Security Sweep epic, `fab-test/tasks/archive/2026-12-01-security-sweep.md`):

1. **A scheduled workflow, not Dependabot security updates.** `security-sweep.yml` audits `dev`'s `uv.lock` every day and fixes on `dev`. Dependabot security updates are on today and always target `main`; turn them off (a setting) so the two paths don't race. Dependabot alerts stay on.
2. **Daily at 05:00 UTC, plus by hand.** A schedule fires only from the default branch's copy of the workflow, so the sweep starts once this reaches `main`; it checks out `dev` explicitly.
3. **The smallest fix:** each vulnerable package moves to the lowest version that fixes all its advisories (`uv lock --upgrade-package pkg==version`), not the latest release. Anything left goes in one `security` issue that each run updates rather than duplicates.
4. **The fix PR into `dev` merges itself only when `dev` requires checks.** Auto-merge is enabled only if a ruleset on `dev` requires status checks. `dev` has no ruleset today, so the PR waits for review.
5. **A GitHub App token, not `GITHUB_TOKEN`.** A PR opened with `GITHUB_TOKEN` triggers no workflow, so `ci.yml` would never run on it. The App gets Contents, Pull requests and Issues write on `pql-test` only, and no Workflows permission. Without it the sweep fails red and names the variable and secret to add.
6. **Everything the sweep adds follows pql-test's existing rules:** the new workflow's actions are pinned by SHA (fab-test pinned by tag; pql-test's 2026-11-03 audit requires SHA), the script carries the AGPL-3.0-only SPDX header, and `security.yml` audits the same export as the sweep (all extras and groups) so the PR gate and the sweep agree.
7. **Dependabot version updates target `dev`** (`target-branch: dev`), still weekly.

pql-test specifics to handle (not in fab-test):
- `cla.yml` allowlists `dependabot[bot]` and `github-actions[bot]`; the App's `<slug>[bot]` account must join it, or `cla` (to be a required check on `main`) blocks the promote PR's author.
- `ci.yml` gives bot-authored PRs no secrets, so live tests skip on the sweep's PR. That is intended: the PR changes only `uv.lock`; a maintainer can run the live tests with `workflow_dispatch` on the branch before merging.
- The lock is a uv workspace at the repository root (`pyproject.toml` → member `python`), so the sweep runs `uv` from the root, and the audit exports with `--no-emit-workspace`.

Repo settings the maintainer turns on, not code: the GitHub App and its two credentials, Dependabot security updates **off**, optionally a `dev` ruleset with required checks and **Allow auto-merge**.

---

## Fix Planner

`.github/scripts/security_sweep.py plan`: from `pip-audit --format json`, the `uv lock` arguments that fix each package with the smallest move.

**Requirements**:
- Given a package with several advisories, should pick the lowest version above the installed one that is past every advisory's fix on its own release line.
- Given an advisory with no fixed version, should leave the package out of the plan and list it as unfixable.
- Given an audit with no vulnerabilities, should print nothing, so the workflow stops early.
- Given audit output that isn't pip-audit JSON, should exit 2 naming the file, never report "nothing to fix".
- Given a package that fixes on two release lines, should stay on the installed major version when a fix exists there.

## Sweep Report

`security_sweep.py report` compares the audits before and after the lock and writes the PR and issue text; `auto-merge` decides from `dev`'s rules.

**Requirements**:
- Given a fixed package, should show it in the PR body with its old and new version and each advisory ID it closes, and flag a new major version.
- Given a vulnerability still present after the lock, should name it in the issue body with its fixed versions, and keep the issue title stable so a re-run updates the same issue.
- Given `dev`'s branch rules, should allow auto-merge only when a rule requires status checks.

## Sweep Workflow

`.github/workflows/security-sweep.yml`: audit `dev`, lock the fix, re-audit, push `security/sweep`, open or update its PR into `dev`, and open, update or close the issue.

**Requirements**:
- Given the schedule, should check out `dev`, not the default branch it runs from.
- Given no App configured, should fail naming `SECURITY_BOT_CLIENT_ID` and `SECURITY_BOT_PRIVATE_KEY`.
- Given a fix PR already open, should force-push the branch and edit that PR, never open a second one; and not push when the tree is unchanged.
- Given a lock where one fix conflicts, should retry each fix alone and keep every one that locked.
- Given a pull request that changes the sweep, should run it dry (audit, plan, lock, report to the job summary) with no token, push, PR or issue.
- Given the workflow, should reference every action by commit SHA, declare only the token permissions it uses, pass no `${{ }}` into a `run:`, and leave no credential in `.git/config` during `uv lock`.
- Given `dev` with no known vulnerability, should close a stale fix PR and the issue.

## Promote To Main

A `promote` job opens a `dev` → `main` PR for review, or comments on the one already open (today's PR #59).

**Requirements**:
- Given a sweep fix on `dev` that `main` lacks and an open `dev` → `main` PR, should comment once per set of fixes, not open a second PR.
- Given no open `dev` → `main` PR, should open one labelled `security`.
- Given the same fixes on the next run, should not comment again (a hash marker).

## Audit Parity

`security.yml` audits the same lock export as the sweep.

**Requirements**:
- Given `security.yml`, should export with `--all-extras --all-groups`, so a vulnerable dev or test dependency fails the PR gate too.
- Given the sweep and `security.yml`, should use the same pinned `pip-audit` and `uv`.

## CodeQL Alerts

Close the four open code-scanning alerts.

**Requirements**:
- Given `py/incomplete-url-substring-sanitization` in `python/tests/test_pql_test_runner.py` (two) and `python/tests/test_live_service.py`, should assert the connection string's host exactly (parse it), not by substring.
- Given `py/overly-large-range` in `python/pql_test/odcs/mapping/dax_rules.py`, should replace the character range with the characters it means, with the same matching behaviour (a test proves it).
- Given the next CodeQL scan, should report no open alert.

## Dependabot Into Dev

**Requirements**:
- Given `.github/dependabot.yml`, should give pip and github-actions `target-branch: dev`.
- Given `.github/dependabot.yml`, should keep `exclude-paths` for the generated `issue-review-agent.lock.yml`.

## CLA Allowlist

**Requirements**:
- Given the sweep's App, should add its bot account to `cla.yml`'s allowlist.

## Documentation

`docs/security-sweep.md` (creating the App, the repo settings, what each run does, a what-goes-wrong table), linked from CONTRIBUTING's "Secrets and security checks", `docs/security-threat-model.md`, `.github/workflows/README.md`, and `SECURITY.md` if it lists dependency handling.

**Requirements**:
- Given a maintainer with no context, should get from the doc to a working sweep without reading the workflow.
- Given the documentation step, should pass `pql-test-docs-check` (links, README copies, skill copies).
- Given no change under `python/pql_test` beyond the regex, should not need a version bump (the regex fix is internal; decide at review with `pql-test-version-bump`).

## Live Proof

**Requirements**:
- Given the sweep run by hand on `dev`, should show the App token working and leave no PR or issue on a clean lock.
- Given a real advisory, should audit, report and leave no duplicate PR or issue on a second run.

**Done 2026-12-01 (first requirement).** After the App, the `dev` ruleset (four required checks) and the settings were in place, `gh workflow run security-sweep.yml --ref dev` (run 46752889549) passed: both jobs minted the App token, the audit of `dev`'s `uv.lock` found no known vulnerability, `plan` printed nothing, `promote` said "No security fix on dev waiting for main", and the run left no PR and no issue. The dry run on #61 had passed earlier.

**Not yet proven live (second requirement):** the write path (push `security/sweep`, open the PR, open the issue, auto-merge, the promote comment) and the second-run no-duplicate check, because there was no real advisory to fix. The workflow's policy tests cover them, and they run for real on the first advisory against a pinned package.

**Local proof 2026-12-01:** the sweep's own steps run on the real `uv.lock` (`uv export` → `pip-audit --format json` → `plan` → `report`): audit exit 0, `plan` prints nothing, `report` writes no PR title and no issue.

## Quality Gates

`cd python && pytest -m "not live"`, `bandit` and `pip-audit` as in `security.yml`, `pre-commit run --all-files`, the offline link check, and the dry run of the sweep on the PR.

**Done 2026-12-01.** Full non-live suite: 1646 passed; two `test_dotenv_loading.py` tests fail the same way on a clean `dev` (pre-existing, unrelated) and `tests/odcs/test_properties.py` needs `hypothesis`, which the local environment lacked. bandit, `uv lock --check`, the link check and the pre-commit hooks pass. CI on #61 passed, including CodeQL with no open alert on the PR.

## Review (2026-12-01)

An independent review of the diff found no issue in the workflow or script: no write step or token reachable from a pull request, no `${{ }}` in a `run:`, no credential left in `.git/config`, and `--upgrade-package=name==version` works with the pinned uv. It found stale variable names in this epic, fixed. The ruleset picker came up empty because no check had run in 7 days; the doc now says to run CI first.

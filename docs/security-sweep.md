# Security Sweep

`security.yml` (Stage 0 of `ci.yml`) audits `uv.lock` with `pip-audit` only when something is pushed or a pull request opens. An advisory published against a version you already pin stays unseen until the next push. The security sweep ([`security-sweep.yml`](../.github/workflows/security-sweep.yml)) closes that gap. Every day it:

1. Audits every version `dev`'s `uv.lock` pins, including all extras and groups, using the same export as `security.yml`.
2. Moves each vulnerable package to the **lowest** version that fixes all of its advisories. It stays on the installed major version when a fix exists there.
3. Audits the lock again, then force-pushes `security/sweep` and opens a PR into `dev`. If that PR is already open, it updates it instead.
4. Keeps one issue, **"Security sweep: known vulnerabilities without an automatic fix"**, listing whatever the lock couldn't fix: advisories with no release yet, or versions a constraint holds back. When a run finds `dev` clean, it closes that issue.
5. Once a fix is on `dev`, opens or comments on the `dev` → `main` PR, labelled `security`. A fix reaches `main` only through your review.

It also runs:

- **By hand:** `gh workflow run security-sweep.yml --ref dev`.
- **As a dry run on any PR that changes the sweep** (the workflow or [`security_sweep.py`](../.github/scripts/security_sweep.py)): it audits, plans, locks and writes a report to the job summary, but pushes nothing and needs no token.

The sweep changes only `uv.lock`. `python/pyproject.toml` floors (for example `requests>=2.33.0`) are yours to raise; the sweep never edits them. If a constraint there holds a package back, the package appears in the issue.

## Setup (once)

You need to be an organization owner, or ask one, for these steps.

### 1. Create a GitHub App

The sweep can't use the default `GITHUB_TOKEN`. A PR opened with that token triggers no workflows, so `ci.yml` would never run on the bot's PR.

1. Go to the organization's **Settings → Developer settings → GitHub Apps → New GitHub App**.
   - **Name:** `pql-test-security-bot`. Keep this exact name: [`cla.yml`](../.github/workflows/cla.yml) lists `pql-test-security-bot[bot]` so the bot doesn't have to sign the CLA. If you pick another name, change the allowlist to match.
   - **Homepage URL:** the repository URL.
   - **Webhook:** untick **Active**.
2. Under **Repository permissions**, set these and leave everything else at *No access*:

   | Permission | Access | Used for |
   |---|---|---|
   | Contents | Read and write | pushing `security/sweep` |
   | Pull requests | Read and write | the PRs into `dev` and `main` |
   | Issues | Read and write | the issue and the `security` label |

   Leave **Workflows** at *No access*. The bot changes only `uv.lock`, so it can never edit a workflow. The workflow asks for the same three permissions when it mints its token, so even a wider App can't give it more.
3. Under **Where can this GitHub App be installed?**, choose **Only on this account**, then click **Create GitHub App**.
4. On the App's page, copy the **Client ID** (not the numeric App ID). Then click **Generate a private key**; a `.pem` file downloads.
5. Click **Install App**, choose the organization, then **Only select repositories** → `pql-test`.

### 2. Give the repository the App's credentials

In the repo, go to **Settings → Secrets and variables → Actions**:

- **Variables** tab: add `SECURITY_BOT_CLIENT_ID` with the Client ID.
- **Secrets** tab: add `SECURITY_BOT_PRIVATE_KEY` and paste the whole `.pem` file, including its `BEGIN` and `END` lines.

Then delete the downloaded `.pem`. Each run turns these into a token that expires after an hour.

Until both exist, every scheduled run fails and names them. A security check that silently stops running is worse than a red one.

### 3. Set the repository's own scanning

Go to **Settings → Advanced Security** (or **Code security**):

- **Dependabot alerts:** on.
- **Dependabot security updates:** **off.** GitHub sends those PRs to `main`, which skips `dev`, and they would race the sweep. The sweep handles that path, and [`dependabot.yml`](../.github/dependabot.yml) sends weekly version updates to `dev`.
- **Secret scanning** and **Push protection:** on.
- **CodeQL analysis:** **Default setup**, already on.

## Should fixes merge into dev by themselves?

By default, the PR into `dev` waits for your review. The sweep turns on auto-merge only when `dev`'s branch rules require status checks, so a fix can't merge before CI passes. To make it automatic:

1. Make the checks selectable first. The ruleset's status-check picker lists only checks that ran in the last 7 days, so a quiet repository shows none. Open a PR into `dev` (CI runs on every pull request) or start `ci.yml` by hand (`gh workflow run ci.yml --ref dev`), wait for it to finish, then continue. You can also type a name into the picker's search box and add it, but it must match exactly, en dash included.
2. Go to **Settings → Rules → Rulesets** and create a ruleset for `dev` (target: branch `dev`, enforcement: active) that requires status checks to pass. Pick these; the live-credential stage 3b is skipped on bot PRs, so don't require it:
   - `Stage 0 – Security / Secrets, bandit, pip-audit, links`
   - `Stage 3a – pytest suite (Windows) / pytest (Windows + ADOMD.NET)`
   - `Stage 3c – Linux (file-based commands) / Linux (ubuntu, py3.10)` and `Stage 3c – Linux (file-based commands) / Linux (ubuntu, py3.13)`
3. Go to **Settings → General** and tick **Allow auto-merge**.

The sweep reads rulesets only. Required checks set through classic branch protection (**Settings → Branches**) aren't seen, so with those alone the PR keeps waiting for review.

The next run then enables auto-merge on its PR. No change to the workflow is needed.

Live tests skip on the bot's PR, because a bot-authored PR gets no secrets (see `BOT_PR` in [`ci.yml`](../.github/workflows/ci.yml)). A lock-only change doesn't need them. To run them before merging, start `ci.yml` with `workflow_dispatch` on `security/sweep`.

## When something goes wrong

| You see | Why | What to do |
|---|---|---|
| A red run: "needs its GitHub App" | The variable or the secret is missing | Do Setup step 2 |
| A run log line: "uv lock … failed; it stays in the issue" | A constraint in `python/pyproject.toml` or another package holds that version back | Loosen the constraint by hand, or wait for a release, using the issue |
| A PR marked **(new major version)** | Only a new major version fixes the advisory | Read the package's changelog before merging; CI has already run on it |
| The push fails: "refusing to allow a GitHub App to create or update workflow" | `security/sweep` was reset to a `dev` that changed a workflow since the branch's last push, and the App has no Workflows permission | Delete the stale `security/sweep` branch, and turn on **Settings → General → Automatically delete head branches** so merged ones go. If it recurs, give the App **Workflows: Read and write** |
| A notice: "PR #N waits for review" | `dev` doesn't require checks, or auto-merge is off | Review it, or see [Should fixes merge into dev by themselves?](#should-fixes-merge-into-dev-by-themselves) |
| The ruleset's check picker is empty | Checks that haven't run in the last 7 days aren't listed | Run CI on a PR or with `gh workflow run ci.yml --ref dev`, then reopen the picker |
| The `cla` check blocks the bot's PR | The App isn't named `pql-test-security-bot` | Rename it, or change the allowlist in `cla.yml` |

The schedule fires only from the copy of `security-sweep.yml` on `main`, the default branch. The workflow then checks out `dev` and uses `dev`'s `.github/scripts/security_sweep.py`. So a change to the script's command line must reach `main` together with the workflow change that calls it.

## Related

- [Security threat model](security-threat-model.md) — the authentication flows and their risks.
- [Secrets and security checks](../CONTRIBUTING.md#secrets-and-security-checks) — the hooks and CI checks that run on every change.
- [SECURITY.md](../SECURITY.md) — how to report a vulnerability.

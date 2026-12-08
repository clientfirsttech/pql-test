# Security Release Automation Epic

**Status**: 📋 PLANNED
**Goal**: A security fix that reaches what PyPI users install ships to PyPI without anyone editing `python/pyproject.toml`, bumping the version or tagging by hand.

## Overview

WHY: the daily sweep fixes the workspace `uv.lock`, but a PyPI install never reads `uv.lock`: a fix to a package users install changes nothing for them until `python/pyproject.toml` requires the fixed version and a release carries it, and today a person has to notice, add the floor (as was done by hand for `certifi`, `requests` and `urllib3`), bump the version across every manifest and push a `v*` tag. A fix that only reaches the `dev` extra (`pytest`, `build`, `twine`, `hypothesis` and what they pull in) needs no release, and nobody should have to work out which is which. Decisions (2026-12-06, shared with fab-test's epic of the same name): a transitive package users install gets its own floor in `python/pyproject.toml`; publishing is automatic only when nothing but sweep fixes has changed since the last release tag; the merge of the dev -> main PR stays the one human review, and the `pypi` Environment's approval that `release.yml` already requires is a deployment click on what that merge reviewed, not a second review.

---

## Decide what ships

The sweep finds which fixed packages a PyPI install of `pql-test` pulls in, and on which platforms, from `python/pyproject.toml`'s `dependencies`, never the `dev` extra or the root `dev` dependency group.

**Requirements**:
- Given a fixed package that only the `dev` extra or the root `dev` group pulls in, should mark it as not shipped and say so in the PR body
- Given a fixed package that `dependencies` pulls in, should mark it as shipped even when the `dev` extra pulls it in too
- Given a fixed package that only a marked requirement pulls in (such as `pythonnet` under `pyadomd; sys_platform == 'win32'`), should carry that marker to its floor so Linux installs don't gain the package
- Given `uv.lock` forks a package by Python version (as it does `pythonnet` at 3.1.0 and 3.2.1), should floor only the fork that was fixed, under its `python_full_version` marker
- Given a non-`dev` extra added to `python/pyproject.toml` later, should place a fix that only it pulls in under that extra, not `dependencies`

---

## Raise the floor

For each shipped fix, `python/pyproject.toml` excludes the vulnerable version with a comment naming the advisory, then `uv lock` from the repository root re-locks without moving anything.

**Requirements**:
- Given a direct requirement that still allows the vulnerable version, should require `>=` the fixed version and drop a lower `>=` or `>`, keeping markers and the trailing advisory comment style (`# PYSEC-...`)
- Given a requirement that already excludes the vulnerable version, should leave it alone
- Given a transitive package, should add it as its own requirement with the fixed floor and a comment naming the advisory and the package that pulls it in, as the hand-added `certifi` floor does
- Given the sweep commit now changes more than `uv.lock`, should still touch no file under `.github/workflows/`, since the App has no Workflows permission

---

## Bump the version

When a shipped fix lands, the sweep commit also moves the static `version` in `python/pyproject.toml` if PyPI already has it, and moves every file the `pql-test-version-bump` skill lists with it.

**Requirements**:
- Given the current version is unpublished (such as `0.4.0` while PyPI's newest is `0.3.0`), should leave it so the fix ships in it
- Given the current version is published, should move a beta or rc to the next number and a final to the next patch
- Given a `.devN` version, should refuse rather than guess
- Given PyPI can't be reached, should fail the step rather than assume either answer
- Given a bump, should move `plugin.json`, the `pql-test` entry in `uv.lock` and both the source and packaged `SKILL.md` copies too, so `test_version_alignment.py` and `validate-plugin.yml` pass on the bot's PR

---

## Publish from main

A workflow on each push to `main` pushes the `v*` tag with the security bot's App token when a sweep release is waiting, and the dev -> main PR says in advance whether merging it publishes.

**Requirements**:
- Given every non-merge commit since the last `v*` tag is a sweep commit by `pql-test-security-bot[bot]`, and the pyproject version is neither on PyPI nor tagged, should push `v<version>` on that commit
- Given a tag pushed with `GITHUB_TOKEN` starts no workflow, should push it with the App token so `release.yml`'s existing tag-push path runs, rather than adding a second publish route
- Given the `v*` tag ruleset planned for launch, should list the App as its only bypass actor so the bot can create a release tag and nobody can move one
- Given any other commit since the last tag, should not publish and should say which commit held it back
- Given the version is already on PyPI or tagged, should do nothing (a rerun is harmless)
- Given the dev -> main PR, should say "merging publishes vX after the `pypi` approval" or why it won't

---

## Document

Update `docs/security-sweep.md`, the release section of `CONTRIBUTING.md`, the `pql-test-version-bump` skill and the workflow header comments.

**Requirements**:
- Given a maintainer reading the sweep docs, should learn when a fix releases itself, when it waits for a hand release, and why a dev-only fix never does, replacing "the sweep never edits" the pyproject floors
- Given a maintainer setting up the App, should learn it now pushes `v*` tags and needs a bypass on the tag ruleset
- Given fab-test pins `pql-test==0.3.0`, should say its pin needn't move for a dependency fix, because fab-test's own sweep floors the same package in fab-test's `pyproject.toml`

---

## Quality gates

Always the last task of every epic -- nothing is planned after it.

**Requirements**:
- Given the finished epic, should pass `cd python && pytest -m "not live"` with the 80% coverage floor, `bandit`, `uv lock --check` and `pip-audit` as `security.yml` runs them, `pre-commit run --all-files`, the offline link check, and the sweep's dry run on the PR

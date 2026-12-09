# Skill Command Parity Epic

**Status**: 🔄 IN PROGRESS (2026-12-03) on `fix/skill-flat-prefixed-install`: the first two tasks are done for 0.4.0. Decisions approved 2026-12-03: `skills` alias (1), shared flag set without a command-level `--version` (2), bare `--uninstall` removes every harness (3), harnesses only where the load path is checked (4), one HTML-comment marker (5), pql-test first (6); and the conventions' D1 (`--all` stays, hidden), D2 (two harnesses: `claude` and `agents`) and D3 (skills prefixed `pql-test-`).
**Goal**: `pql-test skill` matches the shared `skill` contract, and `--install claude` installs skills Claude Code actually loads.

## Overview

WHY: pql-test 0.3.0's `skill --install claude` writes `.claude/skills/pql-test/<skill>/SKILL.md`, and Claude Code loads only `.claude/skills/<name>/SKILL.md`, so a person who follows the README gets skills their agent never sees. The command also differs from fab-test's and pql-lint's, so what an agent learns in one product doesn't carry over.

The contract is `aidd-custom/skills/cli-command-review/references/conventions.md`, rule C6.1, shared byte-for-byte with fab-test and pq-lint. pql-test's deviations, with the rule each breaks, are in `references/known-gaps.md` next to it. fab-test and pq-lint have twin epics (`tasks/skill-command-parity-epic.md` in each).

**Evidence for the Claude bug (2026-12-03):** Claude Code's docs show `.claude/skills/<skill-name>/SKILL.md` only. Claude Code 2.1.319, in a scratch repository with `.claude/skills/flat-probe/` and `.claude/skills/grp/nested-probe/`, listed `flat-probe` only. Windsurf's docs (now Devin Local) also show one level only.

---

## Flat, prefixed skill folders

C6.1.6, C6.1.7, C6.1.9; D2, D3. Ship first, as a release of its own: it fixes a released bug. The layout, the harness names and the skill names change together, so a person's install moves once, not twice.

**Requirements**:
- Given `--install claude`, should write `.claude/skills/pql-test-<name>/SKILL.md` for each skill, with the folder name equal to its frontmatter `name`.
- Given `--install agents`, or its hidden aliases `copilot`, `cursor`, `windsurf` and `devin`, should write the same folders in `.agents/skills/`.
- Given a 0.3.0 install carrying pql-test's marker (`.claude/skills/pql-test/`, `.cursor/skills/pql-test/`, `.windsurf/skills/pql-test/`, `.github/skills/<name>/`), should report it as `legacy` in `--show`, name it in `--install`, and remove it in `--uninstall`.
- Given a person's own skill already at a target path with no marker, should keep it and exit 1 naming it (C5.3), unless `--force`.
- Given the packaged skills, should install each under its new name, unchanged apart from the marker.

**Done 2026-12-03 (0.4.0).** `_get_harness_paths()` is `claude` → `.claude/skills` and `agents` → `.agents/skills`; `_HARNESS_ALIASES` maps `copilot`, `cursor`, `windsurf` and `devin` to `agents`, and `--help` names only the two. `_legacy_installs()` finds marked skills in `.claude/skills/pql-test/`, `.cursor/skills/pql-test/`, `.windsurf/skills/pql-test/` and `.github/skills/`, plus the 0.2.x `copilot-instructions.md`: `--show` and `--install` list them under `Legacy:`, `--uninstall` removes them and the emptied `pql-test/` folder. An unknown harness now exits 2 (C6.1.2), and `--all` is hidden (D1); both were on the lines this task rewrote. Tests: `test_skill_install.py`, rewritten around the two harnesses, the four aliases and the four legacy locations.

## Prefixed skill names

C6.1.9; D3.

**Requirements**:
- Given `skills/<name>/` and `python/pql_test/skills/<name>/`, should rename each folder and its frontmatter `name` to `pql-test-<name>`, byte-identical in both copies.
- Given `pql-test skill run-tests` (an old name), should still print the skill, without listing the old names.
- Given a `skills/<name>/` folder in the working directory whose name does not start with `pql-test-`, should not list, print, install, overwrite or remove it as a pql-test skill.
- Given `plugin.json`, the promptfoo evaluations, `validate-plugin.yml` and the README, should use the new names; `pql-test-docs-check` and the plugin validation pass.

**Done 2026-12-03 (0.4.0).** `git mv` of the six folders in `skills/` and `python/pql_test/skills/`, frontmatter `name` updated in both. `resolve_skill_dir` falls back to `pql-test-<name>`, so `pql-test skill run-tests` prints the same text and `--list` shows only the new names. `plugin.json` and `validate-plugin.yml` read `skills/` and needed no change; the promptfoo `skill` vars and `skill-command.yaml` moved to the new names and harnesses. Guard: `test_every_skill_is_named_after_the_product_and_its_folder`.

## The `skills` alias

C1.2.

**Requirements**:
- Given `pql-test skills <args>`, should behave exactly as `pql-test skill <args>`, through one command object.
- Given `pql-test --help`, should list `skill` only.

## JSON in every mode

C3.2, C3.3, C6.1.3, C6.1.4, C6.1.5.

**Requirements**:
- Given `--format json` with no NAME, `--show`, `--install`, `--uninstall` or `--dry-run`, should print one document in the C6.1.3 shape, carrying `version`.
- Given `--show`, should report the C6.1.4 states per harness, in text and JSON.
- Given an install or uninstall, should report the C6.1.5 action per file and exit 1 on `preserve` or `refuse`.

## Names and harnesses

C6.1.1, C6.1.2.

**Requirements**:
- Given an unknown NAME, should exit 2 and list the available skills.
- Given `--uninstall --install HARNESS`, should remove only that harness's marked files.
- Given `--uninstall` alone, should keep removing every harness's marked files.
- Given `--all`, should keep working but be hidden from `--help` (D1).
- Given `skill --version`, should keep working but be hidden from `--help` (C2.3).

## README and skill docs

C7.1, C7.2.

**Requirements**:
- Given `README.md` and `python/README.md`, should document `--format text|json`, no `-l`, the two harnesses and their folders, the new skill names, how to remove a 0.3.0 install, and the real `--version` line, identically in both.
- Given the documentation step, should pass `pql-test-docs-check`.

**Partly done 2026-12-03 (0.4.0).** The `skill` section of both READMEs and CONTRIBUTING's install block describe the two harnesses, the new names, the upgrade from 0.3.x, `--format text|json` and no `-l`. The rest follows as the remaining tasks change the output.

## Contract test

**Requirements**:
- Given the C6.1.1 forms, the alias, and the C4 exit codes for an unknown NAME and HARNESS, should be pinned by one test that runs the console script, matching the twin tests in fab-test and pq-lint.

## Quality Gates

`cd python && pytest -m "not live"`, bandit, `pre-commit run --all-files`, `pql-test-docs-check`, `/cli-command-review skill` with no finding left outside known-gaps.md, the fixed entries removed from known-gaps.md, a real Claude Code session and a real Copilot session that each list the installed skills, and a version bump per `pql-test-version-bump` (the rename changes skill names, so a minor version, not a patch).

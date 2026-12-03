# Known deviations: pql-test

pql-test's commands against `conventions.md` Version 1, surveyed 2026-12-03 on `origin/dev`
(0.3.0). Backlog, not precedent: don't copy them into a new command. Remove an entry when
it's fixed. The fixes for `skill` are planned in `tasks/skill-command-parity-epic.md`.

## `skill`

| Rule | What pql-test does | Fix |
|---|---|---|
| C6.1.6 | **Bug:** `--install claude` writes `.claude/skills/pql-test/<skill>/SKILL.md`. Claude Code loads only `.claude/skills/<name>/SKILL.md` (docs; Claude Code 2.1.319 ignored a grouped folder), so the installed skills never load. `cursor` and `windsurf` are grouped the same way, in folders D2 retires. | `claude` → flat `.claude/skills/<name>/`; the grouped folders become legacy (C6.1.7) |
| C6.1.6 (D2) | Four harnesses: `copilot` → `.github/skills/<name>/` (flat, loads), `cursor` → `.cursor/skills/pql-test/`, `windsurf` → `.windsurf/skills/pql-test/` | One `agents` harness → `.agents/skills/<name>/`, with `copilot`, `cursor`, `windsurf`, `devin` as hidden aliases; the old folders become legacy |
| C6.1.9 (D3) | Skill names `check-prereqs`, `code-coverage`, `contract`, `retrieve-test`, `retrieve-tests`, `run-tests` | `pql-test-<name>`; `pql-test skill <old name>` keeps printing it, hidden |
| C6.1.1 (D1) | `--all` is in `--help` | Keep it, hidden |
| C1.2 | `pql-test skills` fails: `No such command 'skills'` | Hidden alias |
| C3.2, C6.1.3 | `--format json` only when printing one skill; list, `--show`, install and uninstall print text | JSON in every mode, with the C6.1.3 shapes |
| C6.1.2, C4 | An unknown NAME exits 1 | Exit 2, listing the available names |
| C6.1.4 | `--show` prints per-harness emoji summaries (`installed`, `partially installed`, `not installed`) | The C6.1.4 states, per harness |
| C6.1.1 | `--uninstall` can't be narrowed with `--install HARNESS` | Accept it |
| C2.3 | `skill --version` repeats the root `--version` | Keep it, hidden, for existing scripts |
| C7.1 | README and `python/README.md` document `--format {markdown,json}` (the code takes `text|json`), a `-l` flag that doesn't exist, and sample output `pql-test skills version 0.1.13` | Match `--help` |

Conforms: the marker (C6.1.8), `--dry-run`, `--force`.

## Other commands

| Rule | What pql-test does | Fix |
|---|---|---|
| C2.2 | `--version` prints `pql-test, version 0.3.0` (Click's default) | `pql-test 0.3.0` |
| C1.3 | A close misspelling (`pql-test skil`) prints `No such command 'skil'.` with no suggestion | Name the closest command |
| C1.4, C6.2 | `check-prereqs` does the job fab-test and pql-lint call `doctor` | Decide when C6.2 is specified |

Not yet reviewed: `auth`, `run-tests`, `retrieve-test`, `retrieve-tests`, `code-coverage`, `contract` (run `/cli-command-review audit`).

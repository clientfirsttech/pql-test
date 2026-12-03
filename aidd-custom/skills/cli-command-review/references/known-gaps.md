# Known deviations: pql-test

pql-test's commands against `conventions.md` Version 1, surveyed 2026-12-03 on `origin/dev`
(0.3.0) and updated for 0.4.0 the same day. Backlog, not precedent: don't copy them into a new
command. Remove an entry when it's fixed. The fixes for `skill` are planned in
`tasks/skill-command-parity-epic.md`.

## `skill`

| Rule | What pql-test does | Fix |
|---|---|---|
| C1.2 | `pql-test skills` fails: `No such command 'skills'` | Hidden alias |
| C3.2, C6.1.3 | `--format json` only when printing one skill; list, `--show`, install and uninstall print text | JSON in every mode, with the C6.1.3 shapes |
| C6.1.2, C4 | An unknown NAME exits 1 | Exit 2, listing the available names |
| C6.1.4 | `--show` prints per-harness emoji summaries (`installed`, `partially installed`, `not installed`) and a separate `Legacy:` list | The C6.1.4 states, per harness |
| C6.1.1 | `--uninstall` can't be narrowed with `--install HARNESS` | Accept it |
| C2.3 | `skill --version` repeats the root `--version` | Keep it, hidden, for existing scripts |

Conforms (0.4.0): the `claude` and `agents` harnesses with flat folders and the hidden aliases `copilot`, `cursor`, `windsurf`, `devin` (C6.1.6); legacy installs shown, named on install and removed on uninstall (C6.1.7); the marker (C6.1.8); `pql-test-` skill names, with old names still printing (C6.1.9); `--all` hidden (D1); an unknown harness exits 2 listing the valid ones (C6.1.2); `--dry-run`, `--force`; the README section matches `--help` (C7.1).

## Other commands

| Rule | What pql-test does | Fix |
|---|---|---|
| C2.2 | `--version` prints `pql-test, version 0.4.0` (Click's default) | `pql-test 0.4.0` |
| C1.3 | A close misspelling (`pql-test skil`) prints `No such command 'skil'.` with no suggestion | Name the closest command |
| C1.4, C6.2 | `check-prereqs` does the job fab-test and pql-lint call `doctor` | Decide when C6.2 is specified |

Not yet reviewed: `auth`, `run-tests`, `retrieve-test`, `retrieve-tests`, `code-coverage`, `contract` (run `/cli-command-review audit`).
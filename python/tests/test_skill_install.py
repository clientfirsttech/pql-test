# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for `pql-test skill --install / --show / --uninstall`.

The shared CLI conventions (aidd-custom/skills/cli-command-review/references/conventions.md,
C6.1.6-C6.1.9) fix two harnesses, each a flat folder of `<name>/SKILL.md`:
`claude` -> `.claude/skills` (Claude Code) and `agents` -> `.agents/skills` (Copilot, Cursor,
Devin). Claude Code doesn't load a grouped `.claude/skills/pql-test/<name>/`, which is what
0.3.0 wrote, so those old locations are reported and removed as legacy.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from click.testing import CliRunner
from pql_test.cli import cli

RUN_TESTS = "pql-test-run-tests"


@contextmanager
def _in_new_dir(base: Path):
    """Run the block in a fresh directory under *base* (replaces Click's deprecated isolated_filesystem)."""
    previous = os.getcwd()
    os.chdir(tempfile.mkdtemp(dir=base))
    try:
        yield
    finally:
        os.chdir(previous)


@pytest.fixture
def runner():
    """Provide a Click CLI test runner."""
    return CliRunner()


def _skill_names() -> list[str]:
    from pql_test.skills_resolver import list_available_skills

    return [skill["name"] for skill in list_available_skills()]


def _marked(path: Path, version: str = "0.3.0") -> None:
    """Write a SKILL.md as pql-test *version* installed it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nname: {path.parent.name}\ndescription: old\n---\n<!-- Installed by pql-test skill v{version} -->\nold\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Harnesses
# ---------------------------------------------------------------------------


def test_harnesses_are_claude_and_agents_with_flat_folders():
    """Given the harness map, should be exactly claude -> .claude/skills and agents -> .agents/skills."""
    from pql_test.cli import _get_harness_paths

    assert {name: path.as_posix() for name, path in _get_harness_paths().items()} == {
        "claude": ".claude/skills",
        "agents": ".agents/skills",
    }


def test_install_claude_writes_each_skill_flat_under_its_own_name(runner, tmp_path):
    """Given --install claude, should write .claude/skills/<name>/SKILL.md, which Claude Code loads."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0, result.output
        names = _skill_names()
        assert names and all(Path(f".claude/skills/{n}/SKILL.md").is_file() for n in names)
        assert not Path(".claude/skills/pql-test").exists()


def test_install_agents_writes_the_same_folders_under_dot_agents(runner, tmp_path):
    """Given --install agents, should write .agents/skills/<name>/SKILL.md for every skill."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", "agents"])

        assert result.exit_code == 0, result.output
        assert all(Path(f".agents/skills/{n}/SKILL.md").is_file() for n in _skill_names())


@pytest.mark.parametrize("alias", ["copilot", "cursor", "windsurf", "devin"])
def test_old_harness_names_install_the_agents_folder(runner, tmp_path, alias):
    """Given --install copilot, cursor, windsurf or devin, should install the agents harness."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", alias])

        assert result.exit_code == 0, result.output
        assert Path(f".agents/skills/{RUN_TESTS}/SKILL.md").is_file()
        assert not Path(".github/skills").exists()


def test_help_names_only_the_canonical_harnesses_and_hides_all(runner):
    """Given `skill --help`, should name claude and agents, not the aliases, and not --all (D1)."""
    result = runner.invoke(cli, ["skill", "--help"])

    assert result.exit_code == 0
    assert "claude" in result.output and "agents" in result.output
    assert not any(word in result.output for word in ("cursor", "windsurf", "--all"))


def test_unknown_harness_exits_2_listing_the_valid_ones(runner, tmp_path):
    """Given an unknown harness, should exit 2 (usage) and name claude and agents."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", "invalid-harness"])

        assert result.exit_code == 2
        assert "claude" in result.output and "agents" in result.output


def test_all_still_installs_both_harnesses(runner, tmp_path):
    """Given the hidden --all, should keep installing every harness for existing scripts."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--all"])

        assert result.exit_code == 0, result.output
        assert Path(f".claude/skills/{RUN_TESTS}/SKILL.md").is_file()
        assert Path(f".agents/skills/{RUN_TESTS}/SKILL.md").is_file()


# ---------------------------------------------------------------------------
# Installed content
# ---------------------------------------------------------------------------


def test_installed_skill_keeps_frontmatter_first_then_the_marker(runner, tmp_path):
    """Installed SKILL.md must start with frontmatter whose name is the folder, then the marker."""
    from importlib.metadata import version as _pkg_version

    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "agents"])

        content = Path(f".agents/skills/{RUN_TESTS}/SKILL.md").read_text(encoding="utf-8")
        assert content.startswith(f"---\nname: {RUN_TESTS}\n")
        frontmatter_end = content.index("\n---\n", 4) + len("\n---\n")
        assert content[frontmatter_end:].startswith(f'<!-- Installed by pql-test skill v{_pkg_version("pql-test")} -->')


def test_install_and_uninstall_leave_a_persons_own_skills_alone(runner, tmp_path):
    """A skill with no pql-test marker survives install, --force and uninstall."""
    with _in_new_dir(tmp_path):
        own = Path(".agents/skills/my-skill/SKILL.md")
        own.parent.mkdir(parents=True)
        own.write_text("---\nname: my-skill\ndescription: mine\n---\n", encoding="utf-8")

        runner.invoke(cli, ["skill", "--install", "agents", "--force"])
        runner.invoke(cli, ["skill", "--uninstall"])

        assert own.read_text(encoding="utf-8") == "---\nname: my-skill\ndescription: mine\n---\n"
        assert not Path(f".agents/skills/{RUN_TESTS}").exists()


def test_a_repos_own_skills_folder_is_never_installed_overwritten_or_removed(runner, tmp_path):
    """Given a repository's own `skills/deploy/` and `.claude/skills/deploy/`, should leave both alone on install, --force and uninstall."""
    with _in_new_dir(tmp_path):
        source = Path("skills/deploy/SKILL.md")
        source.parent.mkdir(parents=True)
        source.write_text("---\nname: deploy\ndescription: the source copy\n---\n", encoding="utf-8")
        own = Path(".claude/skills/deploy/SKILL.md")
        own.parent.mkdir(parents=True)
        own.write_text("---\nname: deploy\ndescription: mine\n---\n", encoding="utf-8")

        install = runner.invoke(cli, ["skill", "--install", "claude", "--force"])
        runner.invoke(cli, ["skill", "--install", "agents"])
        installed_for_agents = Path(".agents/skills/deploy").exists()
        runner.invoke(cli, ["skill", "--uninstall"])

        assert install.exit_code == 0, install.output
        assert own.read_text(encoding="utf-8") == "---\nname: deploy\ndescription: mine\n---\n"
        assert not installed_for_agents
        assert source.exists()


def test_install_never_touches_copilot_instructions(runner, tmp_path):
    """A person's own .github/copilot-instructions.md must survive install, --force, and uninstall."""
    with _in_new_dir(tmp_path):
        instructions = Path(".github/copilot-instructions.md")
        instructions.parent.mkdir(parents=True)
        instructions.write_text("# My project instructions\n", encoding="utf-8")

        runner.invoke(cli, ["skill", "--install", "agents", "--force"])
        runner.invoke(cli, ["skill", "--uninstall"])

        assert instructions.read_text(encoding="utf-8") == "# My project instructions\n"


# ---------------------------------------------------------------------------
# Legacy locations (C6.1.7)
# ---------------------------------------------------------------------------

LEGACY_SKILL_FILES = [
    ".claude/skills/pql-test/run-tests/SKILL.md",  # 0.3.0 claude: grouped, never loaded
    ".cursor/skills/pql-test/run-tests/SKILL.md",  # 0.3.0 cursor
    ".windsurf/skills/pql-test/run-tests/SKILL.md",  # 0.3.0 windsurf
    ".github/skills/run-tests/SKILL.md",  # 0.3.0 copilot
]


@pytest.mark.parametrize("legacy", LEGACY_SKILL_FILES)
def test_a_marked_old_install_is_shown_named_on_install_and_removed_on_uninstall(runner, tmp_path, legacy):
    """Given a 0.3.0 install with pql-test's marker, should report it, keep it on install, and remove it on uninstall."""
    with _in_new_dir(tmp_path):
        old = Path(legacy)
        _marked(old)

        show = runner.invoke(cli, ["skill", "--show"])
        install = runner.invoke(cli, ["skill", "--install", "claude"])
        kept_after_install = old.exists()
        uninstall = runner.invoke(cli, ["skill", "--uninstall"])

        assert show.exit_code == 0 and "legacy" in show.output.lower() and old.parent.as_posix() in show.output
        assert install.exit_code == 0 and old.parent.as_posix() in install.output and kept_after_install
        assert uninstall.exit_code == 0 and not old.exists() and not old.parent.exists()


def test_an_unmarked_skill_in_an_old_location_is_not_legacy(runner, tmp_path):
    """Given a person's own .github/skills/run-tests/ with no pql-test marker, should neither report nor remove it."""
    with _in_new_dir(tmp_path):
        own = Path(".github/skills/run-tests/SKILL.md")
        own.parent.mkdir(parents=True)
        own.write_text("---\nname: run-tests\ndescription: mine\n---\n", encoding="utf-8")

        show = runner.invoke(cli, ["skill", "--show"])
        runner.invoke(cli, ["skill", "--uninstall"])

        assert "legacy" not in show.output.lower()
        assert own.exists()


@pytest.mark.parametrize("folder", [".github/skills/mine", ".agents/skills/mine", f".agents/skills/{RUN_TESTS}"])
def test_a_persons_skill_that_is_not_utf8_breaks_nothing(runner, tmp_path, folder):
    """Given a person's own SKILL.md saved as UTF-16 (Windows PowerShell 5's default), should show, install and uninstall without touching it."""
    with _in_new_dir(tmp_path):
        own = Path(folder) / "SKILL.md"
        own.parent.mkdir(parents=True)
        own.write_text("---\nname: mine\ndescription: mine\n---\n", encoding="utf-16")
        before = own.read_bytes()

        results = [runner.invoke(cli, ["skill", *args]) for args in (["--show"], ["--install", "agents"], ["--uninstall"])]

        assert [r.exit_code for r in results] == [0, 0, 0], [r.output for r in results]
        assert own.read_bytes() == before


def test_legacy_copilot_instructions_file_is_reported_and_uninstalled(runner, tmp_path):
    """A copilot-instructions.md generated by pql-test < 0.3.0 is flagged and removed by --uninstall."""
    with _in_new_dir(tmp_path):
        legacy = Path(".github/copilot-instructions.md")
        legacy.parent.mkdir(parents=True)
        legacy.write_text("<!-- Installed by pql-test skill v0.2.1 -->\n\n# pql-test Skills\n", encoding="utf-8")

        install = runner.invoke(cli, ["skill", "--install", "copilot"])
        assert ".github/copilot-instructions.md" in install.output
        assert legacy.exists()

        runner.invoke(cli, ["skill", "--uninstall"])
        assert not legacy.exists()


# ---------------------------------------------------------------------------
# Install reporting, idempotence, --dry-run, --show
# ---------------------------------------------------------------------------


def test_install_dry_run_reports_changes_without_writing(runner, tmp_path):
    """Given --install claude --dry-run, should report what would change without writing."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", "claude", "--dry-run"])

        assert result.exit_code == 0
        assert "would create" in result.output.lower()
        assert not Path(".claude").exists()


def test_install_reports_each_created_file(runner, tmp_path):
    """Given --install, should name each file it created."""
    with _in_new_dir(tmp_path):
        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0
        assert f"Created: {Path('.claude/skills') / RUN_TESTS / 'SKILL.md'}" in result.output


def test_install_twice_reports_unchanged(runner, tmp_path):
    """Given --install run twice, should not error and report unchanged."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0
        assert "0 created" in result.output and "unchanged" in result.output.lower()


def test_show_reports_each_harness(runner, tmp_path):
    """Given --show after installing claude, should report claude installed and agents not."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])

        result = runner.invoke(cli, ["skill", "--show"])

        assert result.exit_code == 0
        lines = {line.split()[0]: line for line in result.output.splitlines() if line.strip().startswith(("claude", "agents"))}
        assert "not installed" not in lines["claude"] and "installed" in lines["claude"]
        assert "not installed" in lines["agents"]


def test_show_detects_an_older_marker(runner, tmp_path):
    """Given an installed skill from another version, should report a version mismatch."""
    from importlib.metadata import version as _pkg_version

    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        skill_file = Path(f".claude/skills/{RUN_TESTS}/SKILL.md")
        skill_file.write_text(skill_file.read_text().replace(f'v{_pkg_version("pql-test")}', "v0.1.0"))

        result = runner.invoke(cli, ["skill", "--show"])

        assert result.exit_code == 0
        assert "mismatch" in result.output.lower()


def test_uninstall_removes_installed_files(runner, tmp_path):
    """Given --uninstall, should remove every file with the pql-test marker."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        runner.invoke(cli, ["skill", "--install", "agents"])

        result = runner.invoke(cli, ["skill", "--uninstall"])

        assert result.exit_code == 0
        assert not Path(".claude/skills").exists() and not Path(".agents/skills").exists()


# ---------------------------------------------------------------------------
# Customization preservation (--force)
# ---------------------------------------------------------------------------


def test_install_preserves_customization_when_marker_version_matches(runner, tmp_path):
    """A person edits an installed skill; a second --install must not clobber it."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        skill_file = Path(f".claude/skills/{RUN_TESTS}/SKILL.md")
        customized = skill_file.read_text() + "\n\n<!-- USER CUSTOMIZATION -->\n"
        skill_file.write_text(customized)

        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0
        assert skill_file.read_text() == customized
        assert "preserved" in result.output.lower() and "--force" in result.output


def test_install_force_overwrites_customization(runner, tmp_path):
    """--force must overwrite a modified file regardless of the marker version."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        skill_file = Path(f".claude/skills/{RUN_TESTS}/SKILL.md")
        original = skill_file.read_text()
        skill_file.write_text(original + "\n\n<!-- USER CUSTOMIZATION -->\n")

        result = runner.invoke(cli, ["skill", "--install", "claude", "--force"])

        assert result.exit_code == 0
        assert skill_file.read_text() == original
        assert "updated" in result.output.lower()


def test_install_updates_when_marker_version_differs(runner, tmp_path):
    """When the installed marker is from another version, install must update it."""
    with _in_new_dir(tmp_path):
        runner.invoke(cli, ["skill", "--install", "claude"])
        skill_file = Path(f".claude/skills/{RUN_TESTS}/SKILL.md")
        skill_file.write_text(skill_file.read_text().replace("Installed by pql-test skill v", "Installed by pql-test skill v0.0.1-", 1))

        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0
        assert "Updated:" in result.output
        assert "Preserved" not in result.output


def test_install_preserves_unmanaged_files_without_marker(runner, tmp_path):
    """A file at the target path with no pql-test marker must not be clobbered without --force."""
    with _in_new_dir(tmp_path):
        unmanaged = Path(f".claude/skills/{RUN_TESTS}/SKILL.md")
        unmanaged.parent.mkdir(parents=True)
        unmanaged.write_text("# Someone else's file\n")

        result = runner.invoke(cli, ["skill", "--install", "claude"])

        assert result.exit_code == 0
        assert unmanaged.read_text() == "# Someone else's file\n"
        assert "no pql-test marker" in result.output.lower()


@pytest.mark.skipif(sys.platform != "win32", reason="the UTF-8 guard in main() is Windows-only")
def test_skill_show_survives_cp1252_pipe(tmp_path):
    """`pql-test skill --show` piped on a cp1252 console must not crash on the status emoji.

    main() switches stdout to UTF-8 on Windows; calling cli() directly would raise
    UnicodeEncodeError here, so this guards the console-script entry point.
    """
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    result = subprocess.run(
        [sys.executable, "-c", "from pql_test.cli import main; main()", "skill", "--show"],
        cwd=tmp_path, env=env, capture_output=True,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert "❌".encode("utf-8") in result.stdout

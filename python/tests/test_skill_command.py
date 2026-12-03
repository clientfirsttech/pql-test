# SPDX-License-Identifier: AGPL-3.0-only
"""Tests for pql-test skill command."""

from __future__ import annotations

import json
import pytest
from pathlib import Path
from click.testing import CliRunner
from pql_test.cli import cli


@pytest.fixture
def runner():
    """Provide a Click CLI test runner."""
    return CliRunner()


def test_skill_list_shows_all_skills(runner):
    """Given pql-test skill, should list every skill under its pql-test- name."""
    result = runner.invoke(cli, ['skill'])
    
    assert result.exit_code == 0
    for name in ('pql-test-check-prereqs', 'pql-test-retrieve-test', 'pql-test-retrieve-tests', 'pql-test-run-tests'):
        assert name in result.output


def test_skill_print_single_skill(runner):
    """Given pql-test skill pql-test-run-tests, should print the SKILL.md content."""
    result = runner.invoke(cli, ['skill', 'pql-test-run-tests'])
    
    assert result.exit_code == 0
    assert 'name: pql-test-run-tests' in result.output
    assert 'MODEL_PATH' in result.output
    assert 'Execute all DAX test suites' in result.output


def test_skill_old_name_still_prints_the_renamed_skill(runner):
    """Given a name from before the pql-test- prefix (run-tests), should print the same skill (C6.1.9)."""
    old = runner.invoke(cli, ['skill', 'run-tests'])
    new = runner.invoke(cli, ['skill', 'pql-test-run-tests'])

    assert old.exit_code == 0
    assert old.output == new.output


def test_skill_print_with_json_format(runner):
    """Given pql-test skill pql-test-run-tests --format json, should output JSON."""
    from importlib.metadata import version as _pkg_version

    result = runner.invoke(cli, ['skill', 'pql-test-run-tests', '--format', 'json'])
    
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data['name'] == 'pql-test-run-tests'
    assert data['version'] == _pkg_version('pql-test')
    assert 'content' in data


def test_skill_list_flag_shows_names_only(runner):
    """Given pql-test skill --list, should output the current skill names only, one per line."""
    result = runner.invoke(cli, ['skill', '--list'])
    
    assert result.exit_code == 0
    lines = result.output.strip().split('\n')
    assert 'pql-test-check-prereqs' in lines
    assert 'pql-test-run-tests' in lines
    assert 'run-tests' not in lines  # the old name prints, but isn't listed
    # Should not include descriptions
    assert 'Execute all DAX' not in result.output


def test_skill_nonexistent_fails(runner):
    """Given a nonexistent skill name, should exit with code 1 and helpful error."""
    result = runner.invoke(cli, ['skill', 'nonexistent-skill'])
    
    assert result.exit_code == 1
    assert 'not found' in result.output.lower()
    assert 'pql-test skill' in result.output  # Suggest how to list skills


def test_skill_version_flag(runner):
    """Given pql-test skill --version, should print package version."""
    from importlib.metadata import version as _pkg_version

    result = runner.invoke(cli, ['skill', '--version'])
    
    assert result.exit_code == 0
    assert _pkg_version('pql-test') in result.output

# SPDX-License-Identifier: AGPL-3.0-only
"""Repository security configuration the Security Sweep epic depends on.

Dependabot's version updates go to ``dev``, where the daily sweep also lands its fixes, so routine
bumps and security fixes reach ``main`` through the same dev -> main review. The sweep's GitHub App
opens pull requests, so its bot account is on the CLA allowlist like the other bots.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

GITHUB = Path(__file__).resolve().parents[2] / ".github"
SWEEP_BOT = "pql-test-security-bot[bot]"


def _dependabot() -> dict:
    return yaml.safe_load((GITHUB / "dependabot.yml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("ecosystem", ["pip", "github-actions"])
def test_given_dependabot_version_updates_should_target_dev(ecosystem):
    updates = [u for u in _dependabot()["updates"] if u["package-ecosystem"] == ecosystem]

    assert len(updates) == 1
    assert updates[0]["target-branch"] == "dev"


def test_given_dependabot_should_keep_skipping_the_generated_agent_lock_file():
    actions = next(u for u in _dependabot()["updates"] if u["package-ecosystem"] == "github-actions")

    assert actions["exclude-paths"] == [".github/workflows/issue-review-agent.lock.yml"]


def test_given_the_sweeps_app_should_not_have_to_sign_the_cla():
    workflow = yaml.safe_load((GITHUB / "workflows" / "cla.yml").read_text(encoding="utf-8"))
    step = workflow["jobs"]["cla"]["steps"][0]

    assert SWEEP_BOT in step["with"]["allowlist"].split(",")

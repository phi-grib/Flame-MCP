"""Contract tests for the Flame agent skills shipped with this MCP server."""

from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
NAMES = (
    "flame-model-audit",
    "flame-prediction",
    "flame-model-development",
    "flame-model-release",
    "flame-chemical-space",
)


def test_all_skill_frontmatter_and_scopes():
    assert {p.parent.name for p in SKILLS.glob("*/SKILL.md")} == set(NAMES)
    descriptions = set()
    for name in NAMES:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\n")
        frontmatter, body = text[4:].split("\n---\n", 1)
        assert re.search(rf"(?m)^name: {re.escape(name)}$", frontmatter)
        match = re.search(r'(?m)^description: "(.+)"$', frontmatter)
        assert match and len(match.group(1)) <= 60
        descriptions.add(match.group(1))
        assert "author: Giacomo Ferretti, Hermes Agent" in frontmatter
        assert "license: Apache-2.0" in frontmatter
        assert "platforms: [linux, macos, windows]" in frontmatter
        assert all(section in body for section in ("## When to Use", "## Prerequisites", "## Procedure", "## Pitfalls", "## Verification"))
        assert not re.search(r"/home/[^/\s]+/|/Users/[^/\s]+/|[A-Za-z]:\\Users\\", text)
        assert name in (ROOT / "README.md").read_text(encoding="utf-8")
    assert len(descriptions) == len(NAMES)


def test_documented_tool_names_exist_in_mcp_registry():
    registry_sources = "\n".join(
        p.read_text(encoding="utf-8")
        for p in (ROOT / "src" / "flame_mcp" / "resources").glob("*.py")
    )
    registered = set(re.findall(r'registry\.register\(\s*name="([a-z_]+)"', registry_sources))
    for name in NAMES:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        referenced = set(re.findall(r"`([a-z][a-z_]+)`", text))
        # Ignore non-tool terms (`flame` is the MCP server namespace).
        tools = {s for s in referenced if s.startswith(("get_", "list_", "check_", "predict_", "profile_", "search_", "build_", "create_", "publish_", "delete_", "update_", "refresh_", "export_", "set_", "sign_", "parameters_"))}
        assert tools <= registered, (name, sorted(tools - registered))


@pytest.mark.parametrize("name", ("flame-model-audit", "flame-prediction", "flame-chemical-space"))
def test_read_only_scopes_do_not_authorize_model_mutations(name):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    assert "Do not" in text or "Never" in text
    assert "UNKNOWN" in text


def test_prediction_and_release_have_disjoint_roles():
    prediction = (SKILLS / "flame-prediction" / "SKILL.md").read_text()
    release = (SKILLS / "flame-model-release" / "SKILL.md").read_text()
    assert "get_prediction_result" in prediction
    assert "PREDICTED — NOT EXPERIMENTALLY CONFIRMED" in prediction
    assert "Do not call" in prediction
    assert "publish_model" in release and "Re-call `list_models`" in release
    assert "explicit authorization" in release

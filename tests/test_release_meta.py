"""release_meta + skill catalog Resources/Prompts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MCP_SRC = Path(__file__).resolve().parents[1] / "mcp" / "src"
if str(MCP_SRC) not in sys.path:
    sys.path.insert(0, str(MCP_SRC))

from release_meta import release_meta  # noqa: E402
from skill_catalog_surface import (  # noqa: E402
    get_skill_prompt,
    list_skill_prompts,
    list_skill_resources,
    read_skill_resource,
)


def test_release_meta_has_urls():
    meta = release_meta()
    assert meta["mcp_version"]
    assert "obsproxy" in meta["version_url"]


def test_list_resources_includes_index_and_skills():
    resources = list_skill_resources()
    uris = {str(r.uri) for r in resources}
    assert "gangtise://skills/research-mcp" in uris
    assert "gangtise://plugins/version" in uris
    assert any(str(u).startswith("gangtise://skills/research-mcp/") for u in uris)


def test_read_index_and_single_skill():
    overview = json.loads(read_skill_resource("gangtise://skills/research-mcp"))
    assert "skills" in overview
    assert overview["skill_count"] >= 1
    name = next(iter(overview["skills"]))
    one = json.loads(read_skill_resource(f"gangtise://skills/research-mcp/{name}"))
    assert one["name"] == name
    assert one["version"]
    assert one["download_url"].endswith(f"{name}.zip")


def test_prompts_guide_and_upgrade():
    names = {p.name for p in list_skill_prompts()}
    assert "research-skills-guide" in names
    assert "upgrade-research-skill" in names
    guide = get_skill_prompt("research-skills-guide")
    text = guide.messages[0].content.text
    assert "research-mcp" in text
    assert "gangtise://skills/research-mcp" in text

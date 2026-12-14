"""Gangtise MCP / 插件包版本元数据（health、Resources 同源）。"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

_DEFAULT_MCP = "2.1.10"
_DEFAULT_PLUGIN_BUNDLE = "1.0.0"
_DEFAULT_SKILLS = "1.0.0"
_DEFAULT_VERSION_URL = (
    "https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json"
)
_DEFAULT_SKILLS_URL = (
    "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/"
    "combined/research-mcp-skills.zip"
)
_DEFAULT_SKILLS_BASE = (
    "https://open.gangtise.com/obsproxy/agent-manager/skills/research-mcp/"
)

_REPO_VERSION_JSON = (
    Path(__file__).resolve().parents[2] / "plugins" / "shared" / "version.json"
)


def _version_json_candidates() -> list[Path]:
    paths: list[Path] = []
    env = os.getenv("GANGTISE_VERSION_JSON")
    if env:
        paths.append(Path(env))
    paths.append(Path("/opt/mcp/version.json"))
    paths.append(_REPO_VERSION_JSON)
    return paths


def _read_repo_version() -> Dict[str, Any]:
    for path in _version_json_candidates():
        try:
            if path.is_file():
                data = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
        except Exception:
            continue
    return {}


def _pkg_version() -> str:
    try:
        from importlib.metadata import version

        return version("gangtise-mcp")
    except Exception:
        return _DEFAULT_MCP


def release_meta() -> Dict[str, Any]:
    """返回可 JSON 序列化的版本字典。"""
    repo = _read_repo_version()
    mcp_ver = (
        os.getenv("GANGTISE_MCP_VERSION")
        or str(repo.get("mcp_compat") or "").strip()
        or _pkg_version()
        or _DEFAULT_MCP
    )
    plugin_ver = (
        os.getenv("GANGTISE_PLUGIN_BUNDLE_VERSION")
        or str(repo.get("plugin_bundle") or "").strip()
        or _DEFAULT_PLUGIN_BUNDLE
    )
    skills_ver = (
        os.getenv("GANGTISE_SKILLS_VERSION")
        or str(repo.get("skills_research_mcp") or "").strip()
        or _DEFAULT_SKILLS
    )
    version_url = (
        os.getenv("GANGTISE_VERSION_URL")
        or str(repo.get("version_url") or "").strip()
        or _DEFAULT_VERSION_URL
    )
    skills_url = (
        os.getenv("GANGTISE_SKILLS_COMBINED_URL")
        or str(repo.get("skills_combined_url") or "").strip()
        or _DEFAULT_SKILLS_URL
    )
    return {
        "mcp_version": mcp_ver,
        "plugin_bundle": plugin_ver,
        "skills_research_mcp": skills_ver,
        "version_url": version_url,
        "skills_combined_url": skills_url,
        "skills_base_url": str(repo.get("skills_base_url") or "").strip()
        or _DEFAULT_SKILLS_BASE,
        "released_at": repo.get("released_at"),
        "notes": repo.get("notes") or "",
    }

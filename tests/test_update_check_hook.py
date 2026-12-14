"""Smoke tests for plugins/shared/hooks/update_check.py."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "plugins" / "shared" / "hooks" / "update_check.py"


def _load():
    spec = importlib.util.spec_from_file_location("update_check", HOOK)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_newer():
    mod = _load()
    assert mod.newer("1.0.1", "1.0.0")
    assert not mod.newer("1.0.0", "1.0.1")
    assert not mod.newer("1.0.0", "1.0.0")


def test_check_warns_when_remote_newer(tmp_path, monkeypatch):
    mod = _load()
    local = {
        "plugin_bundle": "1.0.0",
        "skills_research_mcp": "1.0.0",
        "version_url": "https://example.invalid/version.json",
    }
    (tmp_path / "VERSION.json").write_text(json.dumps(local), encoding="utf-8")
    monkeypatch.setenv("CURSOR_PLUGIN_ROOT", str(tmp_path))
    monkeypatch.setattr(mod, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(
        mod,
        "_fetch_remote",
        lambda url: {
            "plugin_bundle": "1.1.0",
            "skills_research_mcp": "1.0.0",
            "notes": "test bump",
            "skills_combined_url": "https://example/skills.zip",
        },
    )
    out = mod.check()
    assert "1.1.0" in out["_message"]
    assert "test bump" in out["_message"]


def test_check_quiet_when_same(tmp_path, monkeypatch):
    mod = _load()
    local = {"plugin_bundle": "1.0.0", "skills_research_mcp": "1.0.0"}
    (tmp_path / "VERSION.json").write_text(json.dumps(local), encoding="utf-8")
    monkeypatch.setenv("CURSOR_PLUGIN_ROOT", str(tmp_path))
    monkeypatch.setattr(mod, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(
        mod,
        "_fetch_remote",
        lambda url: {"plugin_bundle": "1.0.0", "skills_research_mcp": "1.0.0"},
    )
    assert mod.check() == {}


def test_check_per_skill_upgrade(tmp_path, monkeypatch):
    mod = _load()
    local = {
        "plugin_bundle": "1.0.0",
        "skills_research_mcp": "1.0.0",
        "skills": {"gangtise-one-pager": {"version": "1.0.0"}},
    }
    (tmp_path / "VERSION.json").write_text(json.dumps(local), encoding="utf-8")
    monkeypatch.setenv("CURSOR_PLUGIN_ROOT", str(tmp_path))
    monkeypatch.setattr(mod, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(
        mod,
        "_fetch_remote",
        lambda url: {
            "plugin_bundle": "1.0.0",
            "skills_research_mcp": "1.0.0",
            "skills": {
                "gangtise-one-pager": {
                    "version": "1.9.22",
                    "download_url": "https://example/gangtise-one-pager.zip",
                }
            },
        },
    )
    out = mod.check()
    assert "gangtise-one-pager" in out["_message"]
    assert "1.9.22" in out["_message"]
    assert "gangtise-one-pager.zip" in out["_message"]

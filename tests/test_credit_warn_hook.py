"""Smoke tests for plugins/shared/hooks/credit_warn.py."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "plugins" / "shared" / "hooks" / "credit_warn.py"


def _load():
    spec = importlib.util.spec_from_file_location("credit_warn", HOOK)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_parse_consumed_note(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setenv("GANGTISE_HOOK_STYLE", "cursor")
    out, code = mod.advise(
        {
            "hook_event_name": "afterMCPExecution",
            "tool_name": "quote",
            "tool_output": "ok\n本次积分消耗：3",
        }
    )
    assert code == 0
    assert "本次积分消耗：3" in out["agent_message"]


def test_before_large_limit_asks_legacy(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.setenv("GANGTISE_HOOK_STYLE", "legacy")
    out, code = mod.advise(
        {
            "hook_event_name": "beforeMCPExecution",
            "tool_name": "opinion",
            "arguments": {"limit": 80},
        }
    )
    assert code == 0
    assert out.get("permission") == "ask"


def test_codex_post_tool_use_schema(tmp_path, monkeypatch):
    """Codex deny_unknown_fields：禁止 user_message 等 legacy 字段。"""
    mod = _load()
    monkeypatch.setattr(mod, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.delenv("GANGTISE_HOOK_STYLE", raising=False)
    for key in (
        "CODEX_HOME",
        "CODEX_PLUGIN_ROOT",
        "PLUGIN_ROOT",
        "PLUGIN_DATA",
        "CLAUDE_PLUGIN_ROOT",
        "CLAUDE_PLUGIN_DATA",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GANGTISE_HOOK_STYLE", "codex")
    out, code = mod.advise(
        {
            "hook_event_name": "PostToolUse",
            "tool_name": "mcp__gangtise__quote",
            "tool_response": "宁德时代\n本次积分消耗：0",
        }
    )
    assert code == 0
    assert "user_message" not in out
    assert "agent_message" not in out
    assert "additional_context" not in out
    assert out["systemMessage"].startswith("本次积分消耗：0")
    assert out["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    assert "本次积分消耗：0" in out["hookSpecificOutput"]["additionalContext"]
    # 确保整段可被 JSON 解析且字段合法
    json.loads(json.dumps(out))


def test_codex_env_without_style_uses_agent_plugins(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "STATE_PATH", tmp_path / "state.json")
    monkeypatch.delenv("GANGTISE_HOOK_STYLE", raising=False)
    monkeypatch.setenv("PLUGIN_ROOT", "/tmp/fake-codex-plugin")
    out, code = mod.advise(
        {
            "hook_event_name": "PostToolUse",
            "tool_output": "本次积分消耗：1",
        }
    )
    assert code == 0
    assert "hookSpecificOutput" in out
    assert "user_message" not in out

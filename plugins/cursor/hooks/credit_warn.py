#!/usr/bin/env python3
"""Parse Gangtise MCP / tool hook stdin JSON and emit credit warnings.

Compatible with Cursor/Claude/CodeX/WorkBuddy-style hooks that pass event JSON on stdin.
Prints JSON advice on stdout when credits look high; always exits 0 (fail-open).

Codex (Agent Plugins) uses deny_unknown_fields：PostToolUse/PreToolUse 必须是
hookSpecificOutput + systemMessage，不能顶层写 user_message / additional_context。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

NOTE_RE = re.compile(r"本次积分消耗[：:]\s*([0-9]+(?:\.[0-9]+)?)")
USAGE_RE = re.compile(r'"consumed_point"\s*:\s*([0-9]+(?:\.[0-9]+)?)')

WARN_THRESHOLD = float(os.getenv("GANGTISE_CREDIT_WARN", "200") or "200")
BLOCK_HINT_THRESHOLD = float(os.getenv("GANGTISE_CREDIT_BLOCK_HINT", "1000") or "1000")
STATE_PATH = Path(
    os.getenv("GANGTISE_CREDIT_STATE")
    or (Path.home() / ".gangtise" / "credit_session.json")
)


def _read_stdin() -> Dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {"_raw": raw}


def _extract_text(payload: Dict[str, Any]) -> str:
    chunks: list[str] = []
    for key in (
        "tool_output",
        "toolOutput",
        "tool_response",
        "toolResponse",
        "output",
        "result",
        "response",
        "content",
        "message",
        "text",
    ):
        val = payload.get(key)
        if isinstance(val, str):
            chunks.append(val)
        elif isinstance(val, (dict, list)):
            chunks.append(json.dumps(val, ensure_ascii=False))
    for nest in ("tool_response", "toolResponse", "data"):
        nested = payload.get(nest)
        if isinstance(nested, dict):
            chunks.append(_extract_text(nested))
        elif isinstance(nested, str):
            chunks.append(nested)
    if payload.get("_raw"):
        chunks.append(str(payload["_raw"]))
    return "\n".join(chunks)


def _parse_points(text: str) -> Optional[float]:
    m = NOTE_RE.search(text or "")
    if m:
        return float(m.group(1))
    m = USAGE_RE.search(text or "")
    if m:
        return float(m.group(1))
    return None


def _load_state() -> Dict[str, Any]:
    try:
        if STATE_PATH.is_file():
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"session_total": 0.0, "calls": 0}


def _save_state(state: Dict[str, Any]) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _tool_name(payload: Dict[str, Any]) -> str:
    for key in ("tool_name", "toolName", "tool", "name", "matcher"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _raw_event(payload: Dict[str, Any]) -> str:
    for key in ("hook_event_name", "hookEventName", "event"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _normalize_event(event: str) -> str:
    e = (event or "").strip()
    low = e.lower()
    if e in {"PreToolUse", "PostToolUse", "SessionStart"}:
        return e
    if low.startswith("before") or e in {"beforeMCPExecution", "preToolUse"}:
        return "PreToolUse"
    if low.startswith("after") or e in {"afterMCPExecution", "postToolUse", "PostToolUse"}:
        return "PostToolUse"
    if "session" in low:
        return "SessionStart"
    return e or "PostToolUse"


def _prefer_agent_plugins(payload: Dict[str, Any]) -> bool:
    """Codex / Agent Plugins：deny_unknown_fields，必须用 hookSpecificOutput。

    Codex 官方注入 PLUGIN_ROOT / CLAUDE_PLUGIN_ROOT（不一定有 CODEX_PLUGIN_ROOT）。
    渠道包装脚本应设置 GANGTISE_HOOK_STYLE=codex|agent-plugins|cursor|legacy。
    """
    style = (os.getenv("GANGTISE_HOOK_STYLE") or "").strip().lower()
    if style in {"codex", "agent-plugins", "agent_plugins", "claude"}:
        return True
    if style in {"legacy", "cursor"}:
        return False
    # Codex / Claude Code 插件运行时环境
    for key in (
        "CODEX_HOME",
        "CODEX_PLUGIN_ROOT",
        "PLUGIN_ROOT",
        "PLUGIN_DATA",
        "CLAUDE_PLUGIN_ROOT",
        "CLAUDE_PLUGIN_DATA",
    ):
        if os.getenv(key):
            return True
    ev = _raw_event(payload)
    # Cursor 常用 beforeMCPExecution / afterMCPExecution / preToolUse；
    # Codex / Claude Code 常用 PascalCase PreToolUse / PostToolUse
    if ev in {"PreToolUse", "PostToolUse", "SessionStart"}:
        return True
    return False


def _format_message(
    event_name: str,
    message: str,
    *,
    agent_plugins: bool,
    ask: bool = False,
) -> Dict[str, Any]:
    if agent_plugins:
        # Codex：顶层只能是 systemMessage / continue / stopReason / decision / hookSpecificOutput
        # 不能出现 user_message / agent_message / additional_context（deny_unknown_fields）
        return {
            "systemMessage": message,
            "hookSpecificOutput": {
                "hookEventName": event_name,
                "additionalContext": message,
            },
        }
    out: Dict[str, Any] = {
        "user_message": message,
        "agent_message": message,
        "additional_context": message,
    }
    if ask:
        out["permission"] = "ask"
    return out


def advise(payload: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
    text = _extract_text(payload)
    points = _parse_points(text)
    tool = _tool_name(payload)
    event_name = _normalize_event(_raw_event(payload))
    use_plugins = _prefer_agent_plugins(payload)

    if event_name == "PreToolUse":
        args = payload.get("arguments") or payload.get("tool_input") or payload.get("toolInput") or {}
        limit = None
        if isinstance(args, dict):
            for k in ("limit", "size", "page_size", "pageSize", "top"):
                if args.get(k) is not None:
                    try:
                        limit = int(args[k])
                    except (TypeError, ValueError):
                        limit = None
                    break
        if limit and limit >= 50:
            msg = (
                f"Gangtise 积分提醒：即将调用 `{tool or 'mcp'}` 且 limit/size≈{limit}，"
                f"列表类接口可能按条计费；确认后再继续，或缩小范围。"
            )
            return (
                _format_message("PreToolUse", msg, agent_plugins=use_plugins, ask=not use_plugins),
                0,
            )
        return {}, 0

    if points is None:
        return {}, 0

    state = _load_state()
    state["session_total"] = float(state.get("session_total") or 0.0) + points
    state["calls"] = int(state.get("calls") or 0) + 1
    _save_state(state)

    msgs = [f"本次积分消耗：{points:g}（会话累计约 {state['session_total']:.4g}）"]
    if points >= BLOCK_HINT_THRESHOLD or state["session_total"] >= BLOCK_HINT_THRESHOLD:
        msgs.append("已接近/超过高消耗阈值，后续大额拉取前请先与用户确认。")
    elif points >= WARN_THRESHOLD or state["session_total"] >= WARN_THRESHOLD:
        msgs.append("积分消耗较高，请向用户转述本次与累计消耗。")

    message = " ".join(msgs)
    out_event = event_name if event_name in {"PostToolUse", "PreToolUse"} else "PostToolUse"
    return _format_message(out_event, message, agent_plugins=use_plugins), 0


def main() -> int:
    payload = _read_stdin()
    out, code = advise(payload)
    if out:
        sys.stdout.write(json.dumps(out, ensure_ascii=False))
        sys.stdout.write("\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())

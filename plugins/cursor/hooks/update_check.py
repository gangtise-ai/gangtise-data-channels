#!/usr/bin/env python3
"""SessionStart（等）hook：对比本地 VERSION.json 与 OBS version_url。

失败一律放行（fail-open）。有新版本时通过 agent_message / additional_context 提示。
环境变量：
  GANGTISE_UPDATE_CHECK=0     关闭
  GANGTISE_VERSION_URL=...  覆盖远程地址
  GANGTISE_UPDATE_CHECK_TTL=3600  本地缓存秒数，避免每会话打 OBS
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

DEFAULT_URL = (
    "https://open.gangtise.com/obsproxy/agent-manager/plugins/gangtise-research/version.json"
)
CACHE_PATH = Path(
    os.getenv("GANGTISE_UPDATE_CACHE")
    or (Path.home() / ".gangtise" / "update_check_cache.json")
)
TTL = int(os.getenv("GANGTISE_UPDATE_CHECK_TTL") or "3600")


def _enabled() -> bool:
    return (os.getenv("GANGTISE_UPDATE_CHECK") or "1").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _plugin_roots() -> list[Path]:
    roots: list[Path] = []
    for key in (
        "CURSOR_PLUGIN_ROOT",
        "CLAUDE_PLUGIN_ROOT",
        "CODEBUDDY_PLUGIN_ROOT",
        "CODEX_PLUGIN_ROOT",
        "COPILOT_PLUGIN_ROOT",
        "GROK_PLUGIN_ROOT",
        "PLUGIN_ROOT",
    ):
        raw = os.getenv(key)
        if raw:
            roots.append(Path(raw))
    # script lives in <plugin>/hooks/update_check.py or shared/hooks/
    here = Path(__file__).resolve().parent
    roots.append(here.parent)
    roots.append(here.parent.parent)  # shared/hooks -> plugins/
    return roots


def _load_local() -> Dict[str, Any]:
    for root in _plugin_roots():
        for name in ("VERSION.json", "version.json"):
            path = root / name
            if path.is_file():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        data["_path"] = str(path)
                        return data
                except Exception:
                    continue
    # fall back to shared template beside this file: plugins/shared/version.json
    shared = Path(__file__).resolve().parents[1] / "version.json"
    if shared.is_file():
        try:
            data = json.loads(shared.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data["_path"] = str(shared)
                return data
        except Exception:
            pass
    return {}


def _fetch_remote(url: str) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "gangtise-plugin-update-check/1.0", "Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def _cache_get(url: str) -> Optional[Dict[str, Any]]:
    try:
        if not CACHE_PATH.is_file():
            return None
        blob = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if blob.get("url") != url:
            return None
        if time.time() - float(blob.get("fetched_at") or 0) > TTL:
            return None
        remote = blob.get("remote")
        return remote if isinstance(remote, dict) else None
    except Exception:
        return None


def _cache_set(url: str, remote: Dict[str, Any]) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(
            json.dumps(
                {"url": url, "fetched_at": time.time(), "remote": remote},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        pass


def _ver(d: Dict[str, Any], *keys: str) -> str:
    for k in keys:
        v = d.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""


def _parse_tuple(v: str) -> Tuple[int, ...]:
    parts = []
    for p in v.replace("-", ".").split("."):
        if p.isdigit():
            parts.append(int(p))
        else:
            break
    return tuple(parts) or (0,)


def newer(remote: str, local: str) -> bool:
    if not remote or not local:
        return False
    return _parse_tuple(remote) > _parse_tuple(local)


def check() -> Dict[str, Any]:
    if not _enabled():
        return {}
    local = _load_local()
    url = (
        os.getenv("GANGTISE_VERSION_URL")
        or _ver(local, "version_url")
        or DEFAULT_URL
    )
    remote = _cache_get(url)
    if remote is None:
        remote = _fetch_remote(url)
        if remote:
            _cache_set(url, remote)
    if not remote:
        return {}

    local_bundle = _ver(local, "plugin_bundle", "version")
    remote_bundle = _ver(remote, "plugin_bundle", "version")
    local_skills = _ver(local, "skills_research_mcp")
    remote_skills = _ver(remote, "skills_research_mcp")

    msgs = []
    if newer(remote_bundle, local_bundle):
        msgs.append(
            f"Gangtise 插件有新版本：本地 plugin_bundle={local_bundle or '?'} → 远程 {remote_bundle}。"
        )
    if newer(remote_skills, local_skills):
        msgs.append(
            f"research-mcp skills 总版本有更新：本地 {local_skills or '?'} → 远程 {remote_skills}。"
        )

    # per-skill：支持只升级有变更的 zip
    local_map = local.get("skills") if isinstance(local.get("skills"), dict) else {}
    remote_map = remote.get("skills") if isinstance(remote.get("skills"), dict) else {}
    upgraded = []
    for name, rinfo in sorted(remote_map.items()):
        if not isinstance(rinfo, dict):
            continue
        rv = _ver(rinfo, "version")
        linfo = local_map.get(name) if isinstance(local_map.get(name), dict) else {}
        lv = _ver(linfo, "version") if linfo else local_skills
        if newer(rv, lv or "0"):
            dl = _ver(rinfo, "download_url", "download")
            upgraded.append(f"`{name}` {lv or '?'}→{rv}" + (f" ({dl})" if dl else ""))
    if upgraded:
        # 避免刷屏：最多列 8 个
        shown = upgraded[:8]
        extra = f" 等共 {len(upgraded)} 个" if len(upgraded) > 8 else ""
        msgs.append(
            "可单独升级的 skill：" + "；".join(shown) + extra + "。"
            "也可读 MCP Resource `gangtise://skills/research-mcp/<name>`。"
        )

    if not msgs:
        return {}

    notes = _ver(remote, "notes")
    skills_url = _ver(remote, "skills_combined_url")
    skills_base = _ver(remote, "skills_base_url")
    plugins_base = _ver(remote, "plugins_dist_base")
    detail = " ".join(msgs)
    if notes:
        detail += f" 说明：{notes}"
    if skills_base:
        detail += f" 单包目录：{skills_base}<skill>.zip"
    if skills_url:
        detail += f" 整包：{skills_url}"
    if plugins_base:
        detail += f" Plugins：{plugins_base}"
    detail += f" 版本清单：{url}"
    return {"_message": detail}


def _prefer_agent_plugins(payload: Dict[str, Any]) -> bool:
    style = (os.getenv("GANGTISE_HOOK_STYLE") or "").strip().lower()
    if style in {"codex", "agent-plugins", "agent_plugins"}:
        return True
    if style in {"legacy", "cursor", "claude"}:
        return False
    if os.getenv("CODEX_HOME") or os.getenv("CODEX_PLUGIN_ROOT"):
        return True
    ev = str(payload.get("hook_event_name") or payload.get("hookEventName") or "").strip()
    return ev in {"SessionStart", "PreToolUse", "PostToolUse"}


def _format_out(message: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if _prefer_agent_plugins(payload):
        return {
            "systemMessage": message,
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": message,
            },
        }
    return {
        "agent_message": message,
        "additional_context": message,
        "user_message": message,
    }


def main() -> int:
    raw = ""
    try:
        raw = sys.stdin.read()
    except Exception:
        pass
    payload: Dict[str, Any] = {}
    if raw.strip():
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                payload = data
        except json.JSONDecodeError:
            pass
    out = check()
    msg = out.pop("_message", None) if out else None
    if msg:
        sys.stdout.write(json.dumps(_format_out(msg, payload), ensure_ascii=False))
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

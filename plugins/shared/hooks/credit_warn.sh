#!/usr/bin/env bash
# Thin wrapper: run credit_warn.py with the same Python the agent environment has.
# Optional: export GANGTISE_HOOK_STYLE=codex|agent-plugins|cursor|legacy before exec
# (package_plugins 会按渠道写入默认值).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
# 若渠道包未预置 style，但能从路径推断 Codex / Claude 插件根，则强制 Agent Plugins schema
if [[ -z "${GANGTISE_HOOK_STYLE:-}" ]]; then
  case "$ROOT" in
    *'/codex/'*|*/.codex/*|*codex-plugin*)
      export GANGTISE_HOOK_STYLE=codex
      ;;
    *'/claude-code/'*|*'/.claude/'*)
      export GANGTISE_HOOK_STYLE=agent-plugins
      ;;
  esac
fi
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/credit_warn.py"
fi
exec python "$ROOT/credit_warn.py"

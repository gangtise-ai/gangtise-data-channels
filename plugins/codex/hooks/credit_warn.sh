#!/usr/bin/env bash
# Codex：强制 Agent Plugins schema（deny_unknown_fields）
set -euo pipefail
export GANGTISE_HOOK_STYLE=codex
ROOT="$(cd "$(dirname "$0")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/credit_warn.py"
fi
exec python "$ROOT/credit_warn.py"

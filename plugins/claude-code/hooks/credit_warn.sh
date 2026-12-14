#!/usr/bin/env bash
# Claude Code：Agent Plugins / hookSpecificOutput schema
set -euo pipefail
export GANGTISE_HOOK_STYLE=agent-plugins
ROOT="$(cd "$(dirname "$0")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/credit_warn.py"
fi
exec python "$ROOT/credit_warn.py"

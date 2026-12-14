#!/usr/bin/env bash
# Cursor / Grok：legacy user_message schema
set -euo pipefail
export GANGTISE_HOOK_STYLE=cursor
ROOT="$(cd "$(dirname "$0")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/credit_warn.py"
fi
exec python "$ROOT/credit_warn.py"

#!/usr/bin/env bash
# check-grok.sh — field-kit skills on Grok must be Grok-native (not Claude hitchhike).
#
# Uses `grok inspect --json` + scripts/lib/check_grok_policy.py.
# Fail closed. Fix: bash scripts/install-grok.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/scripts/lib/check_grok_policy.py"

if ! command -v grok >/dev/null 2>&1; then
  echo "check-grok: 'grok' not on PATH" >&2
  exit 2
fi
if [ ! -f "$PY" ]; then
  echo "check-grok: missing $PY" >&2
  exit 2
fi

tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
if ! grok inspect --json >"$tmp" 2>/tmp/check-grok-inspect.err; then
  echo "check-grok: grok inspect --json failed" >&2
  cat /tmp/check-grok-inspect.err >&2 || true
  exit 2
fi

python3 "$PY" "$tmp"

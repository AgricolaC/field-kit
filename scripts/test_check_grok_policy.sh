#!/usr/bin/env bash
# Unit tests for scripts/lib/check_grok_policy.py against fixtures.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/scripts/lib/check_grok_policy.py"
TD="$ROOT/scripts/testdata"
fail=0

run_case() {
  local name="$1" file="$2" want_exit="$3"
  set +e
  out=$(python3 "$PY" "$file" 2>&1)
  ec=$?
  set -e
  if [ "$ec" -ne "$want_exit" ]; then
    echo "FAIL $name: exit $ec want $want_exit"
    echo "$out"
    fail=1
  else
    echo "PASS $name (exit $ec)"
  fi
}

[ -f "$PY" ] || { echo "FAIL: missing $PY"; exit 1; }

run_case native_ok "$TD/inspect_native_ok.json" 0
run_case hitchhike_fail "$TD/inspect_hitchhike_fail.json" 1
run_case missing_kit_fail "$TD/inspect_missing_kit_fail.json" 1

exit "$fail"

#!/usr/bin/env bash
# Test harness for gate.sh. Run: bash forge/scripts/test_gate.sh
set -uo pipefail
GATE="$(dirname "$0")/gate.sh"
TMP=$(mktemp -d)
pass=0; fail=0

check() { # name, expected_code, ledger_content, id
  printf '%s\n' "$3" > "$TMP/IDEAS.md"
  bash "$GATE" "$TMP/IDEAS.md" "$4" >/dev/null 2>&1
  actual=$?
  if [ "$actual" -eq "$2" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected $2, got $actual)"; fail=$((fail+1)); fi
}

HDR='| ID | Date | Pitch | Status | Type | Loop | Verdict |
|----|------|-------|--------|------|------|---------|'

check "refuses when idea absent"          1 "$HDR" "X-1"
check "refuses when status is logged"     1 "$HDR
| X-1 | d | p | logged | tool |  |  |" "X-1"
check "refuses when status is killed"     1 "$HDR
| X-1 | d | p | killed | tool |  | bad assumption |" "X-1"
check "refuses GO with empty Loop"        1 "$HDR
| X-1 | d | p | go | tool |  |  |" "X-1"
check "refuses GO with manual, no plan"   1 "$HDR
| X-1 | d | p | go | tool | manual: | |" "X-1"
check "ACCEPTS go with closed loop"       0 "$HDR
| X-1 | d | p | go | tool | closed |  |" "X-1"
check "ACCEPTS go with manual + plan"     0 "$HDR
| X-1 | d | p | go | game | manual: playtest 30min weekly |  |" "X-1"
check "ACCEPTS manual plan w/ apostrophe" 0 "$HDR
| X-1 | d | p | go | tool | manual: check each post's replies weekly, ~10 min |  |" "X-1"
# A '|' in the pitch shifts columns; a killed idea crafted to line up 'go | closed' must NOT pass.
check "refuses pipe-injected false-GO"    1 "$HDR
| X-1 | d | x | go | y | closed | z | killed | tool | closed | real |" "X-1"

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

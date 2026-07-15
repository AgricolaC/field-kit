#!/usr/bin/env bash
# Test harness for handoff.sh. Run: bash forge/scripts/test_handoff.sh
#
# Tri-state contract:  0 = split (emit brief)   2 = solo (no handoff)   1 = REFUSE
set -uo pipefail
H="$(dirname "$0")/handoff.sh"
TMP=$(mktemp -d)
pass=0; fail=0

check() { # name, expected_code, ledger_content, id
  printf '%s\n' "$3" > "$TMP/IDEAS.md"
  bash "$H" "$TMP/IDEAS.md" "$4" >/dev/null 2>&1
  actual=$?
  if [ "$actual" -eq "$2" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected $2, got $actual)"; fail=$((fail+1)); fi
}

HDR='| ID | Date | Pitch | Status | Type | Loop | Verdict | Scope |
|----|------|-------|--------|------|------|---------|-------|'

# --- ACCEPT cases first (Law 1: a broken script fails closed and passes every refuse-test) ---
check "SPLIT: go + scope=split -> emit brief"  0 "$HDR
| X-1 | d | p | go | tool | closed | v | split |" "X-1"
check "SOLO: go + scope=solo -> no handoff"    2 "$HDR
| X-1 | d | p | go | tool | closed | v | solo |" "X-1"

# --- refuse cases ---
check "refuses when not yet go (logged)"       1 "$HDR
| X-1 | d | p | logged | tool |  |  |  |" "X-1"
check "refuses when killed"                    1 "$HDR
| X-1 | d | p | killed | tool |  | nope |  |" "X-1"
check "refuses go with EMPTY scope"            1 "$HDR
| X-1 | d | p | go | tool | closed | v |  |" "X-1"
check "refuses go with garbage scope"          1 "$HDR
| X-1 | d | p | go | tool | closed | v | maybe |" "X-1"
check "refuses unknown id"                     1 "$HDR" "NOPE-9"
check "refuses missing args"                   1 "$HDR" ""

# Pipe-injection (Law 1). A '|' in a free-text cell adds a column, shifting 'split' into the
# Scope slot: WITHOUT a guard this row reads go|closed|split and misroutes to SPLIT (exit 0).
# handoff gates via gate.sh FIRST, whose live column-count guard REFUSES the off-count row —
# so the misroute is caught before the Scope read. This locks in that transitive protection.
check "refuses pipe-injected false-SPLIT"      1 "$HDR
| X-1 | d | a | go | b | closed | c | split | zzz |" "X-1"

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

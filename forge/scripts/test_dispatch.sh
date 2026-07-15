#!/usr/bin/env bash
# Test harness for the forge dispatcher (bin/forge) and bin/lib.sh.
# Run: bash forge/scripts/test_dispatch.sh
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"          # forge/
FORGE="$ROOT/bin/forge"
TMP=$(mktemp -d)
pass=0; fail=0

check() { # name expected actual
  if [ "$2" = "$3" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected [$2], got [$3])"; fail=$((fail+1)); fi
}

# Shared fixture ledger. T1 is a shippable GO/solo row; T7 is GO/split.
FIX="$TMP/IDEAS.md"
cat > "$FIX" <<'EOF'
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| T1 | 2026-07-15 | go solo row | go | tool | closed | fixture | solo | claude-kit |
| T3 | 2026-07-15 | logged row | logged | tool | | | | claude-kit |
| T7 | 2026-07-15 | go split row | go | tool | closed | fixture | split | claude-kit |
EOF

# --- Task 1: lib.sh helpers (source it with FORGE_ROOT set) ---
export FORGE_ROOT="$ROOT"
. "$ROOT/bin/lib.sh"

check "row_lookup finds T1"      "T1"  "$(row_lookup "$FIX" T1 | awk -F'|' '{gsub(/ /,"",$2);print $2}')"
check "row_lookup miss is empty" ""    "$(row_lookup "$FIX" NOPE)"
check "print_skill emits grill"  "name: grilling-a-spec" \
      "$(print_skill grilling-a-spec | grep -m1 '^name: grilling-a-spec')"

echo
echo "dispatch: $pass passed, $fail failed"
exit $fail

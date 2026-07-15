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

# --- Task 2: skeleton (self-resolve, usage, missing assets) ---
FORGE_LEDGER="$FIX" bash "$FORGE" nosuchverb >/dev/null 2>&1
check "unknown verb exits 2" "2" "$?"

FORGE_LEDGER="$FIX" bash "$FORGE" >/dev/null 2>&1
check "no verb exits 2" "2" "$?"

# Stripped copy: bin/ present, skills/ absent -> exit 3.
STRIP="$TMP/strip"; mkdir -p "$STRIP/bin" "$STRIP/scripts"
cp "$ROOT/bin/forge" "$ROOT/bin/lib.sh" "$STRIP/bin/"
cp "$ROOT/scripts/init-ledger.sh" "$STRIP/scripts/" 2>/dev/null || true
FORGE_LEDGER="$FIX" bash "$STRIP/bin/forge" grill T1 >/dev/null 2>&1
check "missing skills exits 3" "3" "$?"

# Symlinked invocation still resolves the REAL root (skills found).
ln -s "$ROOT/bin/forge" "$TMP/forge-link"
FORGE_LEDGER="$FIX" bash "$TMP/forge-link" grill T1 >/dev/null 2>&1
check "symlinked invocation resolves root (not 3)" "0" "$( [ $? -eq 3 ] && echo 1 || echo 0 )"

# --- Task 3: ls passthrough ---
out=$(FORGE_LEDGER="$FIX" bash "$FORGE" ls claude-kit 2>&1); rc=$?
check "ls exits 0" "0" "$rc"
check "ls shows T1 under claude-kit" "1" "$(echo "$out" | grep -c '^  *T1 ')"

# --- Task 4: cognitive verbs ---
check "idea emits idea-ledger skill" "name: idea-ledger" \
      "$(FORGE_LEDGER="$FIX" bash "$FORGE" idea | grep -m1 '^name: idea-ledger')"

g=$(FORGE_LEDGER="$FIX" bash "$FORGE" grill T1)
check "grill emits grill skill" "name: grilling-a-spec" "$(echo "$g" | grep -m1 '^name: grilling-a-spec')"
check "grill includes resolved row" "1" "$(echo "$g" | grep -c '| T1 |')"

check "tracer emits tracer skill" "name: tracer-bullet" \
      "$(FORGE_LEDGER="$FIX" bash "$FORGE" tracer T1 | grep -m1 '^name: tracer-bullet')"

FORGE_LEDGER="$FIX" bash "$FORGE" grill >/dev/null 2>&1
check "grill without id exits 2" "2" "$?"

# --- Task 5: prd + pre-gate ---
FORGE_LEDGER="$FIX" bash "$FORGE" prd T3 >/dev/null 2>&1   # T3 is 'logged', not GO
check "prd refuses non-GO with exit 1" "1" "$?"

p=$(FORGE_LEDGER="$FIX" bash "$FORGE" prd T1 2>/dev/null); rc=$?   # T1 is GO/solo
check "prd on GO exits 0" "0" "$rc"
check "prd on GO emits prd-writer skill" "name: prd-writer" "$(echo "$p" | grep -m1 '^name: prd-writer')"

FORGE_LEDGER="$FIX" bash "$FORGE" prd >/dev/null 2>&1
check "prd without id exits 2" "2" "$?"

# --- Task 6: handoff tri-state ---
FORGE_LEDGER="$FIX" bash "$FORGE" handoff T3 >/dev/null 2>&1   # non-GO -> REFUSE
check "handoff refuses non-GO with exit 1" "1" "$?"

s=$(FORGE_LEDGER="$FIX" bash "$FORGE" handoff T1 2>&1); rc=$?   # GO/solo -> SOLO
check "handoff solo exits 0" "0" "$rc"
check "handoff solo says SOLO" "1" "$(echo "$s" | grep -c '^SOLO')"
check "handoff solo does NOT emit builder skill" "0" "$(echo "$s" | grep -c '^name: handoff-builder')"

x=$(FORGE_LEDGER="$FIX" bash "$FORGE" handoff T7 2>&1); rc=$?   # GO/split -> SPLIT
check "handoff split exits 0" "0" "$rc"
check "handoff split says SPLIT" "1" "$(echo "$x" | grep -c '^SPLIT')"
check "handoff split emits builder skill" "1" "$(echo "$x" | grep -c '^name: handoff-builder')"

# --- Fix: cognitive verbs resolve CLAUDE_PLUGIN_ROOT ---
i=$(FORGE_LEDGER="$FIX" bash "$FORGE" idea)
check "cognitive output has no unresolved CLAUDE_PLUGIN_ROOT" "0" "$(echo "$i" | grep -c 'CLAUDE_PLUGIN_ROOT')"

echo
echo "dispatch: $pass passed, $fail failed"
exit $fail

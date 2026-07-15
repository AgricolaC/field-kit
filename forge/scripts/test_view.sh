#!/usr/bin/env bash
# Test harness for view.sh. Run: bash forge/scripts/test_view.sh
set -uo pipefail
HERE="$(dirname "$0")"
VIEW="$HERE/view.sh"
GATE="$HERE/gate.sh"
HANDOFF="$HERE/handoff.sh"
TMP=$(mktemp -d)
pass=0; fail=0

FIX="$TMP/IDEAS.md"
cat > "$FIX" <<'EOF'
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| T1 | 2026-07-15 | kit go row | go | tool | closed | fixture | solo | claude-kit |
| T2 | 2026-07-15 | football venture row | grilled | tool | | | | football,venture |
| T3 | 2026-07-15 | second kit row with a very long pitch that keeps going well past the eighty character mark to exercise truncation | logged | tool | | | | claude-kit |
| T4 | 2026-07-15 | legacy row, pre-Project format | parked | tool | | old 9-field | |
| T5 | 2026-07-15 | etsy row | logged | tool | | | | etsy-sheets,venture |
EOF

check() { # name, expected, actual
  if [ "$2" = "$3" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected [$2], got [$3])"; fail=$((fail+1)); fi
}

ids_matched()  { bash "$VIEW" "$FIX" "$1" | awk '/^== UNTAGGED/{u=1} /^  /{if(!u) printf "%s,", $1}' | sed 's/,$//'; }
ids_untagged() { bash "$VIEW" "$FIX" "$1" | awk '/^== UNTAGGED/{u=1;next} /^  /{if(u) printf "%s,", $1}' | sed 's/,$//'; }

# 1. single-tag filter returns exactly the matching rows (known non-zero)
check "claude-kit matches T1,T3"        "T1,T3" "$(ids_matched claude-kit)"

# 2. multi-tag row matches under EITHER tag
check "football matches T2"             "T2"    "$(ids_matched football)"
check "venture matches T2,T5"           "T2,T5" "$(ids_matched venture)"

# 3. legacy/untagged row surfaces in EVERY filtered view, never dropped
check "untagged shows T4 (claude-kit)"  "T4"    "$(ids_untagged claude-kit)"
check "untagged shows T4 (football)"    "T4"    "$(ids_untagged football)"

# 4. zero-match control (Law 2): nonexistent tag matches nothing, header says 0,
#    untagged still present
check "nosuch matches nothing"          ""      "$(ids_matched nosuch)"
bash "$VIEW" "$FIX" nosuch | grep -q '^== nosuch (0 matched) ==$'
check "nosuch header says 0 matched"    "0"     "$?"
check "untagged shows T4 (nosuch)"      "T4"    "$(ids_untagged nosuch)"

# 5. long pitch is truncated with ellipsis
bash "$VIEW" "$FIX" claude-kit | grep -q '\.\.\.$'
check "long pitch truncated"            "0"     "$?"

# missing ledger refuses
bash "$VIEW" "$TMP/nope.md" x >/dev/null 2>&1
check "missing ledger exits 1"          "1"     "$?"

# 6. discovery mode: distinct tags with correct counts, comma-lists split, untagged last
disc() { bash "$VIEW" "$FIX"; }
disc | grep -Eq '^claude-kit +2$';   check "discovery: claude-kit 2" "0" "$?"
disc | grep -Eq '^venture +2$';      check "discovery: venture 2"    "0" "$?"
disc | grep -Eq '^football +1$';     check "discovery: football 1"   "0" "$?"
disc | grep -Eq '^etsy-sheets +1$';  check "discovery: etsy-sheets 1" "0" "$?"
disc | grep -Eq '^\(untagged\) +1$'; check "discovery: untagged 1"   "0" "$?"
check "discovery: untagged is last line" "(untagged)" "$(disc | tail -1 | awk '{print $1}')"

# 7. gate.sh regression on Project-bearing rows: indices $5/$7 unshifted
bash "$GATE" "$FIX" T1 >/dev/null 2>&1; check "gate PASSes tagged go row"      "0" "$?"
bash "$GATE" "$FIX" T2 >/dev/null 2>&1; check "gate REFUSEs tagged grilled row" "1" "$?"

# 8. handoff.sh regression: reads Scope at $9, not the tag at $10
bash "$HANDOFF" "$FIX" T1 >/dev/null 2>&1; check "handoff reads solo (exit 2)" "2" "$?"

# 9. foreign root (Law 3): no-path invocation resolves FORGE_LEDGER, not a repo path
FH="$TMP/fakehome"; mkdir -p "$FH"
got=$(env HOME="$FH" FORGE_LEDGER="$FIX" bash "$VIEW" claude-kit \
      | awk '/^== UNTAGGED/{u=1} /^  /{if(!u) printf "%s,", $1}' | sed 's/,$//')
check "foreign-root resolve via FORGE_LEDGER" "T1,T3" "$got"

# 10. PIPE-INJECTION GUARD (Law 1). A '|' in a free-text cell shifts every column
#     after it, so a positional cell(10) read of Project lands in the WRONG cell —
#     inventing a phantom tag AND dropping the row from its real project's view.
#     Silent row-dropping is this filter's NEAREST failure mode (see view.sh header),
#     so the guard must make a malformed row VISIBLE, never drop or misattribute it.
MAL="$TMP/malformed.md"
cat > "$MAL" <<'EOF'
| ID | Date | Pitch (one line) | Status | Type | Loop | Verdict / Why | Scope | Project |
|----|------|------------------|--------|------|------|---------------|-------|---------|
| M1 | d | clean kit row | logged | tool | | | | claude-kit |
| M2 | d | rust | go benchmark | logged | tool | | | | claude-kit |
EOF
# discovery: the clean row's real tag shows; the malformed row must NOT create a
# phantom tag, and must be counted in a visible (malformed) bucket.
disc_mal() { bash "$VIEW" "$MAL"; }
disc_mal | grep -Eq '^claude-kit +1$';  check "malformed: clean row still tagged"   "0" "$?"
disc_mal | grep -Eq '^go benchmark';    check "malformed: no phantom tag invented"  "1" "$?"
disc_mal | grep -Eq '^\(malformed\) +1$'; check "malformed: counted in discovery"   "0" "$?"
# filter: the malformed row must surface (never silently dropped), under a MALFORMED
# section, and must NOT be smuggled into the claude-kit matched list by a shifted read.
bash "$VIEW" "$MAL" claude-kit | grep -Eq '^== MALFORMED \(1\) =='
check "malformed: filter shows MALFORMED section" "0" "$?"
bash "$VIEW" "$MAL" claude-kit | awk '/^== MALFORMED/{m=1} m&&/M2/{print;exit}' | grep -q M2
check "malformed: M2 surfaced in filter"          "0" "$?"
matched=$(bash "$VIEW" "$MAL" claude-kit | awk '/^== claude-kit/{c=1;next} /^==/{c=0} c&&/^  /{print $1}')
check "malformed: only clean M1 in matched list"  "M1" "$matched"

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

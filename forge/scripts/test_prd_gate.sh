#!/usr/bin/env bash
# Test harness for prd-gate.sh — the composition of the Prime Rule and the artifact check.
set -uo pipefail
G="$(dirname "$0")/prd-gate.sh"
TMP=$(mktemp -d); mkdir -p "$TMP/docs/research"
mkdir -p "$TMP/src"
seq 420 > "$TMP/src/trainer.py"   # REAL artifact cites src/trainer.py:412
seq 100 > "$TMP/src/loop.py"      # REAL artifact cites src/loop.py:88
pass=0; fail=0

check() { # name, expected, ledger, id
  printf '%s\n' "$3" > "$TMP/IDEAS.md"
  bash "$G" "$TMP/IDEAS.md" "$4" "$TMP" >/dev/null 2>&1
  actual=$?
  if [ "$actual" -eq "$2" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected $2, got $actual)"; fail=$((fail+1)); fi
}

HDR='| ID | Date | Pitch | Status | Type | Loop | Verdict | Scope |
|----|------|-------|--------|------|------|---------|-------|'
SOLO="$HDR
| S-1 | d | p | go | tool | closed | v | solo |"
SPLIT="$HDR
| P-1 | d | p | go | tool | closed | v | split |"

REAL='# Research: thing

## Question this research must answer
Does the trainer expose a per-step callback we can hook without forking it?

## Findings
Yes. `Trainer.add_callback()` at src/trainer.py:412 accepts a callback and fires on_step_end
with the full mutable state, confirmed by reading the call site at src/loop.py:88. We can read
loss and lr there without forking the trainer at all, which removes the main design risk.

## Constraints discovered
Callbacks fire after the optimizer step, so pre-step gradient state is unreachable from there.

## Open questions
Whether two runs load concurrently without exhausting VRAM. Does not block.'

# --- ACCEPT cases first (Law 1) ---
check "ACCEPTS solo + go (no artifact needed)"      0 "$SOLO" "S-1"

printf '%s\n' "$REAL" > "$TMP/docs/research/P-1-research.md"
check "ACCEPTS split + go + REAL artifact"          0 "$SPLIT" "P-1"

# --- refuse cases ---
rm -f "$TMP/docs/research/P-1-research.md"
check "refuses split + go + NO artifact"            1 "$SPLIT" "P-1"

printf '# Research: <idea>\n\n## Question this research must answer\n<the thing>\n\n## Findings\n<facts>\n\n## Constraints discovered\n<limits>\n' \
  > "$TMP/docs/research/P-1-research.md"
check "refuses split + UNFILLED template artifact"  1 "$SPLIT" "P-1"

printf '# Research: x\n\n## Question this research must answer\nHow?\n\n## Findings\nIt works.\n\n## Constraints discovered\nNone.\n' \
  > "$TMP/docs/research/P-1-research.md"
check "refuses split + STUB artifact"               1 "$SPLIT" "P-1"

check "refuses not-go regardless of scope"          1 "$HDR
| L-1 | d | p | logged | tool |  |  | split |" "L-1"

# Pipe-injection (Law 1). An extra '|' shifts 'split' into the Scope slot; without a guard the
# row reads go|closed|split and prd-gate would proceed on a forged scope. prd-gate composes
# gate.sh FIRST, whose column-count guard REFUSES the off-count row before the $9 read.
check "refuses pipe-injected false-SPLIT"           1 "$HDR
| X-9 | d | a | go | b | closed | c | split | zzz |" "X-9"

printf '%s\n' '# Research: fab

## Question this research must answer
Does the loader expose a per-step hook?

## Findings
Yes, at src/ghost.py:42, with enough words in this finding to clear the eighty-word thinness
floor so the unresolvable citation is the only thing that can cause a refusal here.

## Constraints discovered
It fires after the step.

## Open questions
None that block.' > "$TMP/docs/research/P-1-research.md"
check "refuses split whose artifact cites a ghost file" 1 "$SPLIT" "P-1"

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

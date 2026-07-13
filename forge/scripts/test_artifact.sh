#!/usr/bin/env bash
# Test harness for check-artifact.sh. Run: bash forge/scripts/test_artifact.sh
#
# The failure this guards is NOT "the cheap harness did bad research". It is "the cheap harness
# returned something SHAPED like research" — a filled-in template with the placeholders still in
# it, or three lines of nothing — and you built a PRD on it without noticing.
# Law 2: the pleasant-looking artifact is the dangerous one.
set -uo pipefail
C="$(dirname "$0")/check-artifact.sh"
TMP=$(mktemp -d)
pass=0; fail=0

check() { # name, expected_code, content
  printf '%s\n' "$3" > "$TMP/research.md"
  bash "$C" "$TMP/research.md" >/dev/null 2>&1
  actual=$?
  if [ "$actual" -eq "$2" ]; then echo "PASS: $1"; pass=$((pass+1));
  else echo "FAIL: $1 (expected $2, got $actual)"; fail=$((fail+1)); fi
}

GOOD='# Research: run-differ

## Question this research must answer
Does the trainer expose a per-step callback we can hook without forking it?

## Findings
Yes. `Trainer.add_callback()` at src/trainer.py:412 accepts a TrainerCallback and fires
on_step_end with the full state. Confirmed by reading the call site at src/loop.py:88.
The metrics dict is mutable at that point, so we can read loss/lr without a fork.

## Constraints discovered
Callbacks fire AFTER the optimizer step, so pre-step gradient state is not reachable there.
That kills the gradient-norm idea; we would need a backward hook instead.

## Open questions
Whether two runs can be loaded concurrently without exhausting VRAM. Does not block the PRD.'

# --- ACCEPT first ---
check "ACCEPTS a real, filled-in artifact"     0 "$GOOD"

# --- refuse ---
bash "$C" "$TMP/does-not-exist.md" >/dev/null 2>&1
if [ $? -eq 1 ]; then echo "PASS: refuses nonexistent path"; pass=$((pass+1));
else echo "FAIL: refuses nonexistent path"; fail=$((fail+1)); fi

check "refuses empty file"                     1 ""
check "refuses unfilled <angle> placeholders"  1 '# Research: <idea>

## Question this research must answer
<the specific thing that blocks the PRD>

## Findings
<facts, with file:line or URL citations. No speculation.>

## Constraints discovered
<things that limit the design>

## Open questions
<what remains unknown, and whether it blocks>'
check "refuses a stub (too thin to be real)"   1 '# Research: thing

## Question this research must answer
How does it work?

## Findings
It works fine.

## Constraints discovered
None.

## Open questions
None.'
check "refuses when a section is missing"      1 '# Research: thing

## Findings
Long enough body here to clear the length bar, with plenty of words so that the thinness
check does not trip, and yet the required Question and Constraints headings are simply
not present anywhere in this document at all, which should be caught by the structure check.'

rm -rf "$TMP"
echo "---"; echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

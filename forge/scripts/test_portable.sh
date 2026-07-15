#!/usr/bin/env bash
# test_portable.sh — would forge work on a machine that isn't mine?
#
# WHY THIS EXISTS (Law 3): every other test in this kit runs from the repo, as me, with $HOME set
# to mine. That is the one context guaranteed to make a hardcoded ~/dev/claude-kit path resolve.
# On 2026-07-13 forge's gates all shelled out to absolute paths under my home directory: /prd and
# /handoff would have failed on the FIRST LINE of any other machine, and all 27 tests still passed.
#
# So this suite asserts the one thing the others structurally cannot: that forge runs from a
# FOREIGN $HOME, against a plugin root that is not the repo. It is the regression gate on
# portability, and it is the reason a reintroduced hardcode fails loudly instead of silently.
set -uo pipefail
PLUGIN_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
pass=0; fail=0

check() { # name, expected_exit, command...
  local name="$1" want="$2"; shift 2
  "$@" >/dev/null 2>&1; local got=$?
  if [ "$got" -eq "$want" ]; then echo "PASS: $name"; pass=$((pass+1))
  else echo "FAIL: $name (expected exit $want, got $got)"; fail=$((fail+1)); fi
}

FAKE=$(mktemp -d)
trap 'rm -rf "$FAKE"' EXIT
run() { env -u FORGE_LEDGER HOME="$FAKE" CLAUDE_PLUGIN_ROOT="$PLUGIN_ROOT" bash -c "$1"; }

# 1. No shipped file may name my filesystem. This is the check that would have caught the bug.
#    --exclude this file: it necessarily contains the pattern it searches for, and a detector that
#    trips on its own source reports a failure that is not there.
BAD="dev/claude-kit"
if grep -rq --exclude="$(basename "$0")" "$BAD" "$PLUGIN_ROOT"; then
  echo "FAIL: a shipped file hardcodes ~/$BAD — forge is broken on every other machine:"
  grep -rn --exclude="$(basename "$0")" "$BAD" "$PLUGIN_ROOT" | sed 's/^/    /'
  fail=$((fail+1))
else
  echo "PASS: no shipped file references the author's filesystem"; pass=$((pass+1))
fi

# 2. A stranger with no ledger gets one seeded, not a crash.
check "init-ledger seeds a ledger under a foreign HOME" 0 \
  bash -c 'env -u FORGE_LEDGER HOME="'"$FAKE"'" CLAUDE_PLUGIN_ROOT="'"$PLUGIN_ROOT"'" bash "'"$PLUGIN_ROOT"'/scripts/init-ledger.sh"'
LEDGER="$FAKE/.claude/forge/IDEAS.md"
[ -f "$LEDGER" ] && { echo "PASS: ledger exists at \$HOME/.claude/forge/IDEAS.md"; pass=$((pass+1)); } \
                 || { echo "FAIL: no ledger seeded at $LEDGER"; fail=$((fail+1)); }

# 3. The seeded ledger must be EMPTY of the author's ideas. A ledger that ships with someone
#    else's rows is both a leak and a wrong starting state.
if [ -f "$LEDGER" ] && [ "$(grep -c '^| ' "$LEDGER")" -le 3 ]; then
  echo "PASS: seeded ledger is empty (no inherited ideas)"; pass=$((pass+1))
else
  echo "FAIL: seeded ledger carries rows that are not the installer's"; fail=$((fail+1))
fi

# 4. The composed pre-exec line from prd.md — simplified — must run end to end
#    and REFUSE an unknown idea. Exit 1 here is SUCCESS: the gate worked instead of crashing.
check "the /prd pre-exec line (simplified) refuses an unknown idea (not crashes)" 1 \
  run 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" NOPE-1 /tmp'
check "the /prd pre-exec line (legacy nested) refuses an unknown idea (not crashes)" 1 \
  run 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" "$(bash "${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh")" NOPE-1 /tmp'

# 5. Law 1 — the ACCEPT case is the load-bearing one. A gate that is merely broken-closed passes
#    every refuse-test above while rejecting the universe. This is the test that proves it says YES.
# 9-column row (trailing Project cell): the seeded header carries Project, and gate.sh's
# column-count guard REFUSES any row whose count differs — an 8-column fixture is malformed.
printf '%s\n' '| GO-1 | 2026-07-13 | portable | go | tool | closed | ok | solo | claude-kit |' >> "$LEDGER"
check "the /prd pre-exec line (simplified) ACCEPTS a go row" 0 \
  run 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" GO-1 /tmp'
check "the /prd pre-exec line (legacy nested) ACCEPTS a go row" 0 \
  run 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/prd-gate.sh" "$(bash "${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh")" GO-1 /tmp'

# 6. Bootstrapping must never clobber a ledger. The kill-reasons in it are the compounding asset.
run 'bash "${CLAUDE_PLUGIN_ROOT}/scripts/init-ledger.sh"' >/dev/null 2>&1
grep -q "GO-1" "$LEDGER" && { echo "PASS: re-running init-ledger preserves existing rows"; pass=$((pass+1)); } \
                         || { echo "FAIL: init-ledger CLOBBERED an existing ledger"; fail=$((fail+1)); }

echo "passed=$pass failed=$fail"
[ "$fail" -eq 0 ]

#!/usr/bin/env bash
# prd-gate.sh <ledger-path> <idea-id> [project-root]
# Exit 0 = write the PRD. Exit 1 = REFUSE.
#
# Composes the two gates that stand in front of a PRD. It does NOT reimplement either — gate.sh
# is at 7/7 and has two consumers now; a second copy of the Prime Rule would be a second thing
# to keep in sync, and the copy that drifts is always the one you forgot about.
#
#   1. gate.sh          — the Prime Rule + criterion 6.  (no GO, no PRD)
#   2. check-artifact.sh — IF the idea is `split`, the cheap harness's research must be REAL.
#
# Gate 2 exists because a split idea's PRD is built on an artifact written by a model with no
# skills, no gates, and no stake. The artifact is the only thing standing between Gemini's output
# and your spec — and the failure mode is not bad research, it is research-shaped emptiness that
# reads fine when skimmed.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

# Resolve ledger and ID based on arguments.
# Support both:
#   prd-gate.sh <ledger> <id> [root]
#   prd-gate.sh <id> [root]
if [ -f "${1:-}" ] || [[ "${1:-}" == */* ]] || [[ "${1:-}" == *.md ]]; then
  LEDGER="$1"
  ID="${2:-}"
  ROOT="${3:-$PWD}"
else
  LEDGER=$(bash "$HERE/init-ledger.sh")
  ID="${1:-}"
  ROOT="${2:-$PWD}"
fi

if [ -z "$LEDGER" ] || [ -z "$ID" ]; then
  echo "REFUSE: no idea ID given. Usage: /prd <IDEA-ID>" >&2
  exit 1
fi

# Gate 1 — Prime Rule + criterion 6.
gate_out=$(bash "$HERE/gate.sh" "$LEDGER" "$ID" 2>&1) || { echo "$gate_out" >&2; exit 1; }

# Gate 2 — a `split` idea must come back with a real artifact.
row=$(awk -F'|' -v id="$ID" '
  { t = $2; gsub(/^[ \t]+|[ \t]+$/, "", t) }
  t == id { print; exit }
' "$LEDGER")
scope=$(echo "$row" | awk -F'|' '{gsub(/^[ \t]+|[ \t]+$/,"",$9); print $9}')

if [ "$scope" = "split" ]; then
  art="$ROOT/docs/research/$ID-research.md"
  if [ ! -f "$art" ]; then
    echo "REFUSE: '$ID' is scoped 'split', but there is no research artifact at:" >&2
    echo "        $art" >&2
    echo "        A split idea's PRD is supposed to REST on the cheap harness's research." >&2
    echo "        Either run /handoff and do the research, or re-scope this idea to 'solo'." >&2
    exit 1
  fi
  art_out=$(bash "$HERE/check-artifact.sh" "$art" "$ROOT" 2>&1) || {
    echo "REFUSE: '$ID' is 'split' and its research artifact did not survive inspection:" >&2
    echo "$art_out" >&2
    echo "        Send it back to the cheap harness. Do not write a PRD on this, and do not" >&2
    echo "        quietly fix it yourself — that turns a cheap stage into an expensive one and" >&2
    echo "        hides the fact that the handoff isn't working." >&2
    exit 1
  }
  echo "$gate_out"
  echo "$art_out"
  exit 0
fi

echo "$gate_out"
[ -n "$scope" ] && echo "PASS: scope is '$scope' — no research artifact required."
exit 0

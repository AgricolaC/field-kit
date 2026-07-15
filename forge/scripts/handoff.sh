#!/usr/bin/env bash
# handoff.sh <ledger-path> <idea-id>
#
# Decides whether this idea's bulk stages go to the cheap harness (Antigravity/Gemini) or stay
# in Claude Code. The decision was made at TRACER time and recorded in the ledger's Scope column
# — this script does not re-litigate it, it enforces it.
#
#   exit 0  SPLIT — big enough that the handoff pays. Emit the brief.
#   exit 2  SOLO  — small enough that the handoff costs more than it saves. Do it in-session.
#   exit 1  REFUSE — not GO, or Scope was never set.
#
# Tri-state, not boolean: SOLO is a legitimate outcome, not a failure. Forcing it into a
# pass/fail would make "this project is small" look like an error, and you would learn to
# ignore the error.
#
# NOTE: research (stage 5) is POST-gate. An idea that has not survived a tracer has no business
# consuming a research budget on any harness, so this reuses gate.sh rather than reimplementing
# the Prime Rule.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

# Resolve ledger and ID based on arguments.
# Support both:
#   handoff.sh <ledger> <id>
#   handoff.sh <id>
if [ -f "${1:-}" ] || [[ "${1:-}" == */* ]] || [[ "${1:-}" == *.md ]]; then
  LEDGER="$1"
  ID="${2:-}"
else
  LEDGER=$(bash "$HERE/init-ledger.sh")
  ID="${1:-}"
fi

if [ -z "$LEDGER" ] || [ -z "$ID" ]; then
  echo "REFUSE: no idea ID given. Usage: /handoff <IDEA-ID>" >&2
  exit 1
fi

# Gate 1 — the Prime Rule, borrowed wholesale. No GO, no research budget.
if ! gate_out=$(bash "$HERE/gate.sh" "$LEDGER" "$ID" 2>&1); then
  echo "$gate_out" >&2
  echo "        (No handoff for an idea that has not survived a tracer.)" >&2
  exit 1
fi

# Scope is field 9; Project (field 10) is appended AFTER it. Both trail the gate-read
# fields, so gate.sh's Status=$5 / Loop=$7 and this script's Scope=$9 stay valid —
# inserting a column mid-table would silently shift them.
row=$(awk -F'|' -v id="$ID" '
  { t = $2; gsub(/^[ \t]+|[ \t]+$/, "", t) }
  t == id { print; exit }
' "$LEDGER")
scope=$(echo "$row" | awk -F'|' '{gsub(/^[ \t]+|[ \t]+$/,"",$9); print $9}')

case "$scope" in
  split)
    echo "SPLIT: '$ID' is scoped for the cheap harness."
    echo
    echo "Stages 3 (aim), 5 (research), and 8 (boilerplate implementation) go to Antigravity."
    echo "Stages 2, 4, 6, 7, 9 stay in Claude Code — those are leverage stages and a cheaper"
    echo "model there is a false economy."
    exit 0
    ;;
  solo)
    echo "SOLO: '$ID' is small. No handoff."
    echo
    echo "The switch cost (new IDE, re-established context, an artifact read back) exceeds what"
    echo "you would save. Do the research in this session and go straight to /prd."
    exit 2
    ;;
  "")
    echo "REFUSE: '$ID' is 'go' but its Scope column is empty." >&2
    echo "        Scope is decided at TRACER time, not now — you have just measured this idea," >&2
    echo "        so you are the best-informed you will ever be about how big it is." >&2
    echo "        Set Scope to 'solo' or 'split' in the ledger. See ROUTER.md for the test." >&2
    exit 1
    ;;
  *)
    echo "REFUSE: '$ID' has Scope '$scope'; expected 'solo' or 'split'." >&2
    exit 1
    ;;
esac

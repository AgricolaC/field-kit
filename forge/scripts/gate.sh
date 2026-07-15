#!/usr/bin/env bash
# gate.sh <ledger-path> <idea-id>
# Exit 0 = proceed to PRD. Exit 1 = REFUSE, with reason on stderr.
#
# Enforces two gates mechanically (spec §6, §10.4):
#   1. Prime Rule    — no PRD without a `go` row (tracer survived).
#   2. Criterion 6   — an unclosable loop must have a logged verification plan.
set -uo pipefail

LEDGER="${1:-}"
ID="${2:-}"

# Missing args must produce a REFUSE, not a bash usage error. /prd is told to relay the gate's
# reason verbatim; a cryptic shell error reads like a broken tool, and a broken tool is something
# an agent will try to route around. Every failure path out of this script says REFUSE.
if [ -z "$LEDGER" ] || [ -z "$ID" ]; then
  echo "REFUSE: no idea ID given. Usage: /prd <IDEA-ID>" >&2
  echo "        The gate needs to know WHICH idea survived a tracer. Check your ledger:" >&2
  echo "        \${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}" >&2
  exit 1
fi

[ -f "$LEDGER" ] || {
  echo "REFUSE: ledger not found: $LEDGER" >&2
  echo "        Seed it with: bash \"\${CLAUDE_PLUGIN_ROOT:-\$HOME/dev/claude-kit/forge}/scripts/init-ledger.sh\"" >&2
  exit 1
}

# Pull the row whose first cell is exactly the ID. A leading-pipe markdown row splits with an
# EMPTY $1, so the columns are 1-indexed from $2: ID=$2 Date=$3 Pitch=$4 Status=$5 Type=$6 Loop=$7.
#
# Trim into a COPY, never into $2: assigning to a field makes awk rebuild $0 with OFS (a space),
# which would strip the '|' delimiters from the row we are about to print.
row=$(awk -F'|' -v id="$ID" '
  { t = $2; gsub(/^[ \t]+|[ \t]+$/, "", t) }
  t == id { print; exit }
' "$LEDGER")

[ -n "$row" ] || { echo "REFUSE: no ledger row for '$ID'. Run /idea first." >&2; exit 1; }

# A '|' inside any free-text cell (a pitch like "Rust | Go benchmark") shifts every column after
# it, so a positional read of Status/Loop silently lands in the WRONG cell — and a crafted pitch
# can make a killed idea's row read as 'go | closed' and sail through. Guard: a data row must have
# exactly as many columns as the header. If it doesn't, it's malformed — REFUSE (fail closed)
# rather than misread. The header count is read live, so this survives new columns being appended.
hdr_nf=$(awk -F'|' '/^[[:space:]]*\|/{print NF; exit}' "$LEDGER")
row_nf=$(echo "$row" | awk -F'|' '{print NF}')
if [ -n "$hdr_nf" ] && [ "$row_nf" -ne "$hdr_nf" ]; then
  echo "REFUSE: row for '$ID' has $row_nf columns but the header has $hdr_nf — the row is malformed." >&2
  echo "        A '|' in a text cell (e.g. the pitch) shifts every column; the gate refuses rather" >&2
  echo "        than misread status. Remove the pipe from the pitch, then retry." >&2
  exit 1
fi

field() { echo "$row" | awk -F'|' -v n="$1" '{gsub(/^[ \t]+|[ \t]+$/,"",$n); print $n}'; }
status=$(field 5)
loop=$(field 7)

# Gate 1 — the Prime Rule.
if [ "$status" != "go" ]; then
  echo "REFUSE: '$ID' has status '${status:-<empty>}', not 'go'." >&2
  echo "        No PRD may be written for an idea that has not survived a tracer bullet." >&2
  echo "        Run /tracer first." >&2
  exit 1
fi

# Gate 2 — criterion 6. An unclosable loop is a PRICED cost, not a free one.
case "$loop" in
  closed)
    ;;
  manual:*)
    plan="${loop#manual:}"
    # Trim with sed, NOT xargs: xargs parses quotes, so an apostrophe in the plan text
    # ("each post's replies") reads as an unterminated quote, empties the plan, and the
    # gate REFUSES legitimate input. Fails closed, but fails wrong.
    plan="$(echo "$plan" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//')"
    if [ -z "$plan" ]; then
      echo "REFUSE: '$ID' has an unclosable loop but no verification plan." >&2
      echo "        Criterion 6: name WHAT you will check by hand, HOW OFTEN, and HOW LONG." >&2
      echo "        Write it in the Loop column as: manual: <plan>" >&2
      exit 1
    fi
    ;;
  *)
    echo "REFUSE: '$ID' Loop column is '${loop:-<empty>}'; expected 'closed' or 'manual: <plan>'." >&2
    echo "        Criterion 6 must be answered before GO." >&2
    exit 1
    ;;
esac

echo "PASS: '$ID' is go (loop: $loop)."
exit 0

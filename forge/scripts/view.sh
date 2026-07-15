#!/usr/bin/env bash
# view.sh [ledger-path] [tag] — project-scoped VIEW of the single ledger of record.
#
# The ledger stays ONE file (criterion 4 needs one comparison set at gate time); this
# script is the view layer that makes it feel per-project. It never writes anything.
#
#   view.sh              discovery — distinct tags with row counts, plus untagged count
#   view.sh <tag>        filter    — rows whose Project list contains <tag>, then the
#                                    UNTAGGED section. Legacy rows are NEVER dropped:
#                                    silent row-dropping is this filter's nearest failure mode.
#
# Project is field 10, APPENDED after Scope so gate.sh (Status=$5/Loop=$7) and
# handoff.sh (Scope=$9) indices stay valid. Cell = comma-separated kebab tags;
# empty = untagged/legacy row from before the column existed.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"

# Arg resolution mirrors handoff.sh: explicit ledger path first, else resolve.
if [ -f "${1:-}" ] || [[ "${1:-}" == */* ]] || [[ "${1:-}" == *.md ]]; then
  LEDGER="${1:-}"; TAG="${2:-}"
else
  LEDGER=$(bash "$HERE/init-ledger.sh"); TAG="${1:-}"
fi

[ -f "$LEDGER" ] || { echo "REFUSE: ledger not found: $LEDGER" >&2; exit 1; }

# Column-count contract (mirrors gate.sh's guard, adapted for a read-only VIEW). A '|' in a
# free-text cell shifts every column after it, so a positional cell(10) read of Project lands
# in the WRONG cell — inventing a phantom tag AND dropping the row from its real project's
# view. That silent misattribution is this filter's nearest failure mode, so off-count rows
# are surfaced in a MALFORMED bucket instead of parsed. Three cases, by column count:
#   NF == hdr_nf      well-formed — parse Project normally.
#   NF == hdr_nf - 1  LEGACY row from before the Project column existed — untagged, never
#                     malformed (a pipe injection only ADDS columns, so it can never forge
#                     this exact count). Dropping these is the one thing the view must not do.
#   otherwise         malformed (pipe-injected or truncated) — show it, don't read its cells.
hdr_nf=$(awk -F'|' '/^[[:space:]]*\|/{print NF; exit}' "$LEDGER")

if [ -z "$TAG" ]; then
  awk -F'|' -v hdrnf="$hdr_nf" '
    function cell(n,   s) { s=$n; gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
    !/^\|/ { next }
    { id = cell(2) }
    id == "ID" || id ~ /^-+$/ || id == "" { next }
    hdrnf != "" && NF == hdrnf - 1 { untagged++; next }
    hdrnf != "" && NF != hdrnf     { malformed++; next }
    {
      proj = cell(10)
      if (proj == "") { untagged++; next }
      n = split(proj, tags, ",")
      for (i = 1; i <= n; i++) {
        t = tags[i]; gsub(/^[ \t]+|[ \t]+$/, "", t)
        if (t != "") count[t]++
      }
    }
    END {
      for (t in count) printf "%-20s %d\n", t, count[t] | "sort"
      close("sort")
      printf "%-20s %d\n", "(untagged)", untagged + 0
      if (malformed > 0) printf "%-20s %d\n", "(malformed)", malformed
    }
  ' "$LEDGER"
  exit 0
fi

awk -F'|' -v tag="$TAG" -v hdrnf="$hdr_nf" '
  function cell(n,   s) { s=$n; gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
  function line(   p) {
    p = cell(4); if (length(p) > 80) p = substr(p, 1, 77) "..."
    printf "  %-5s %-9s %-9s %s\n", cell(2), cell(5), cell(6), p
  }
  !/^\|/ { next }
  { id = cell(2) }
  id == "ID" || id ~ /^-+$/ || id == "" { next }
  hdrnf != "" && NF == hdrnf - 1 { u[++nu] = $0; next }
  hdrnf != "" && NF != hdrnf     { mal[++nmal] = $0; next }
  {
    proj = cell(10)
    if (proj == "") { u[++nu] = $0; next }
    n = split(proj, tags, ",")
    for (i = 1; i <= n; i++) {
      t = tags[i]; gsub(/^[ \t]+|[ \t]+$/, "", t)
      if (t == tag) { m[++nm] = $0; next }
    }
  }
  END {
    printf "== %s (%d matched) ==\n", tag, nm + 0
    for (i = 1; i <= nm; i++) { $0 = m[i]; line() }
    printf "== UNTAGGED (%d) ==\n", nu + 0
    for (i = 1; i <= nu; i++) { $0 = u[i]; line() }
    if (nmal > 0) {
      printf "== MALFORMED (%d) ==\n", nmal
      # ID (field 2) sits BEFORE any free-text cell, so it is the one value still reliable
      # in a pipe-shifted row. Do not read cell(4/5/6) here — they are exactly what shifted.
      for (i = 1; i <= nmal; i++) {
        $0 = mal[i]
        printf "  %-5s a '\''|'\'' in a text cell shifted its columns (%d cols, header has %d) — fix the row\n", cell(2), NF, hdrnf
      }
    }
  }
' "$LEDGER"

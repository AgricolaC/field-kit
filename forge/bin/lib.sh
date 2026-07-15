#!/usr/bin/env bash
# lib.sh — shared helpers for the forge dispatcher (bin/forge).
# SOURCED, not executed. Requires global $FORGE_ROOT (absolute path to forge/).

# resolve_ledger — echo the ledger of record (seeds on first use). Never hardcode a path.
resolve_ledger() { bash "$FORGE_ROOT/scripts/init-ledger.sh"; }

# row_lookup <ledger> <id> — echo the markdown row whose ID cell == id, else nothing.
# Trim into a COPY (t), never into $2, or awk rebuilds $0 with OFS and drops the pipes.
row_lookup() {
  awk -F'|' -v id="$2" '
    { t = $2; gsub(/^[ \t]+|[ \t]+$/, "", t) }
    t == id { print; exit }
  ' "$1"
}

# print_skill <skill-dir> — cat the skill body; fail loud (3) if the asset is missing.
print_skill() {
  local f="$FORGE_ROOT/skills/$1/SKILL.md"
  [ -f "$f" ] || { echo "forge: skill not found: $f" >&2; exit 3; }
  sed "s|\${CLAUDE_PLUGIN_ROOT[^}]*}|$FORGE_ROOT|g" "$f"
}

# print_cognitive <skill-dir> <id> — skill body + a resolved-context footer for the host agent.
print_cognitive() {
  local dir="$1" id="$2" ledger row
  ledger=$(resolve_ledger) || return 1
  row=$(row_lookup "$ledger" "$id")
  print_skill "$dir"
  echo
  echo "---"
  echo "## Idea under work: $id"
  if [ -n "$row" ]; then
    echo "Ledger row:"
    echo "$row"
  else
    echo "(no ledger row for '$id' — run 'forge idea' first, or check the id)"
  fi
  echo "Ledger file: $ledger"
}

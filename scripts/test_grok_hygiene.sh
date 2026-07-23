#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HY="$ROOT/scripts/lib/grok_hygiene.py"
TD="$ROOT/scripts/testdata"
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT

python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$TD/config_before.toml" >"$tmp"
# Must mention Claude forge path key, must NOT add bare "forge" alone as only key when dual
if ! grep -q 'claude/plugins/cache/field-kit/forge' "$tmp"; then
  echo "FAIL: expected Claude forge path in hygiene output"; cat "$tmp"; exit 1
fi
if ! grep -q 'claude/plugins/cache/field-kit/rigor' "$tmp"; then
  echo "FAIL: expected Claude rigor path in hygiene output"; cat "$tmp"; exit 1
fi
# Write mode into temp config
cp "$TD/config_before.toml" "$tmp.toml"
python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$tmp.toml" --write
if ! grep -q 'field-kit/forge' "$tmp.toml"; then
  echo "FAIL: config not updated"; cat "$tmp.toml"; exit 1
fi
# Idempotent second write
python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$tmp.toml" --write
count=$(grep -c 'field-kit/forge' "$tmp.toml" || true)
# disabled list should not explode — at most a few lines with forge path
if [ "$count" -gt 3 ]; then
  echo "FAIL: non-idempotent duplication count=$count"; cat "$tmp.toml"; exit 1
fi
# Must preserve unrelated disabled entry
grep -q 'user/54c3a520/context7' "$tmp.toml"
# Must not disable superpowers by name as a new requirement
if grep -q 'superpowers' "$tmp.toml"; then
  echo "FAIL: superpowers should not be added to disabled"; exit 1
fi
echo "PASS hygiene"

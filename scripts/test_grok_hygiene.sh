#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HY="$ROOT/scripts/lib/grok_hygiene.py"
TD="$ROOT/scripts/testdata"
tmp=$(mktemp)
tmp_toml=$(mktemp)
trap 'rm -f "$tmp" "$tmp_toml"' EXIT

# --- Dual: native + Claude forge/rigor → path keys, never bare forge/rigor ---
python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$TD/config_before.toml" >"$tmp"
if ! grep -q 'claude/plugins/cache/field-kit/forge' "$tmp"; then
  echo "FAIL: expected Claude forge path in hygiene output"; cat "$tmp"; exit 1
fi
if ! grep -q 'claude/plugins/cache/field-kit/rigor' "$tmp"; then
  echo "FAIL: expected Claude rigor path in hygiene output"; cat "$tmp"; exit 1
fi
# Parse hygiene keys JSON line; refuse bare forge/rigor when dual
python3 - "$tmp" <<'PY'
import json, re, sys
text = open(sys.argv[1]).read()
m = re.search(r"hygiene keys:\s*(\[.*\])", text)
if not m:
    raise SystemExit("FAIL: no hygiene keys line")
keys = json.loads(m.group(1))
if "forge" in keys or "rigor" in keys:
    raise SystemExit(f"FAIL: bare forge/rigor in dual keys: {keys}")
if not any("field-kit/forge" in k for k in keys):
    raise SystemExit(f"FAIL: missing forge path key: {keys}")
if not any("field-kit/rigor" in k for k in keys):
    raise SystemExit(f"FAIL: missing rigor path key: {keys}")
print("PASS dual keys (path-qualified, no bare names)")
PY

cp "$TD/config_before.toml" "$tmp_toml"
python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$tmp_toml" --write
if ! grep -q 'field-kit/forge' "$tmp_toml"; then
  echo "FAIL: config not updated"; cat "$tmp_toml"; exit 1
fi
python3 "$HY" --inspect "$TD/inspect_dual_plugins.json" --config "$tmp_toml" --write
count=$(grep -c 'field-kit/forge' "$tmp_toml" || true)
if [ "$count" -gt 3 ]; then
  echo "FAIL: non-idempotent duplication count=$count"; cat "$tmp_toml"; exit 1
fi
grep -q 'user/54c3a520/context7' "$tmp_toml"
if grep -q 'superpowers' "$tmp_toml"; then
  echo "FAIL: superpowers should not be added to disabled"; exit 1
fi

# --- Hitchhike-only: bare forge + rigor keys ---
python3 "$HY" --inspect "$TD/inspect_hitchhike_only_plugins.json" --config "$TD/config_before.toml" >"$tmp"
python3 - "$tmp" <<'PY'
import json, re, sys
text = open(sys.argv[1]).read()
m = re.search(r"hygiene keys:\s*(\[.*\])", text)
if not m:
    raise SystemExit("FAIL: no hygiene keys line (hitchhike-only)")
keys = json.loads(m.group(1))
if set(keys) != {"forge", "rigor"}:
    raise SystemExit(f"FAIL: hitchhike-only keys want {{forge,rigor}}, got {keys}")
print("PASS hitchhike-only keys (bare forge/rigor)")
PY

echo "PASS hygiene"

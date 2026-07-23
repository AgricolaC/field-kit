#!/usr/bin/env bash
# install-grok.sh — native field-kit (forge + rigor) for Grok + kit-only hitchhike hygiene.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HYGIENE_PY="$ROOT/scripts/lib/grok_hygiene.py"
CHECK="$ROOT/scripts/check-grok.sh"
FORGE_SRC="$ROOT/forge"
AXIOM_SRC="$ROOT/axiom"
CONFIG="${GROK_CONFIG:-$HOME/.grok/config.toml}"

if ! command -v grok >/dev/null 2>&1; then
  echo "install-grok: 'grok' not on PATH" >&2
  exit 2
fi
[ -d "$FORGE_SRC" ] || { echo "install-grok: missing $FORGE_SRC" >&2; exit 2; }
[ -d "$AXIOM_SRC" ] || { echo "install-grok: missing $AXIOM_SRC" >&2; exit 2; }

echo "==> grok plugin install forge from $FORGE_SRC"
grok plugin install "$FORGE_SRC" --trust

echo "==> grok plugin install rigor (./axiom) from $AXIOM_SRC"
grok plugin install "$AXIOM_SRC" --trust

echo "==> hygiene: disable Claude-path forge/rigor only"
tmp_inspect="$(mktemp)"
trap 'rm -f "$tmp_inspect"' EXIT
grok inspect --json >"$tmp_inspect"
python3 "$HYGIENE_PY" --inspect "$tmp_inspect" --config "$CONFIG" --write

echo "==> verify path policy"
bash "$CHECK"

echo
echo "OK — field-kit is Grok-native."
echo "Add forge CLI to PATH (explicit floor):"
echo "  export PATH=\"\$PATH:$ROOT/forge/bin\""
echo "Ledger remains outside plugins: bash $ROOT/forge/scripts/init-ledger.sh"
echo "After pulling skill edits: re-run this script (Grok copies on install)."

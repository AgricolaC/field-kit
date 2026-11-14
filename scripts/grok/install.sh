#!/usr/bin/env bash
# install-grok.sh — native field-kit (forge + research) for Grok + kit-only hitchhike hygiene.
GROK_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$GROK_DIR/../.." && pwd)"
HYGIENE_PY="$GROK_DIR/lib/grok_hygiene.py"
CHECK="$GROK_DIR/check.sh"
FORGE_SRC="$REPO_ROOT/plugins/forge"
RESEARCH_SRC="$REPO_ROOT/plugins/research"
CONFIG="${GROK_CONFIG:-$HOME/.grok/config.toml}"

if ! command -v grok >/dev/null 2>&1; then
  echo "install-grok: 'grok' not on PATH" >&2
  exit 2
fi
[ -d "$FORGE_SRC" ] || { echo "install-grok: missing $FORGE_SRC" >&2; exit 2; }
[ -d "$RESEARCH_SRC" ] || { echo "install-grok: missing $RESEARCH_SRC" >&2; exit 2; }

echo "==> grok plugin install forge from $FORGE_SRC"
grok plugin install "$FORGE_SRC" --trust

echo "==> grok plugin install research from $RESEARCH_SRC"
grok plugin install "$RESEARCH_SRC" --trust

echo "==> hygiene: disable Claude-path forge/research only"
tmp_inspect="$(mktemp)"
trap 'rm -f "$tmp_inspect"' EXIT
grok inspect --json >"$tmp_inspect"
python3 "$HYGIENE_PY" --inspect "$tmp_inspect" --config "$CONFIG" --write

echo "==> verify path policy"
bash "$CHECK"

echo
echo "OK — field-kit is Grok-native."
echo "Add forge CLI to PATH (explicit floor):"
echo "  export PATH=\"\$PATH:$REPO_ROOT/plugins/forge/bin\""
echo "Ledger remains outside plugins: bash $REPO_ROOT/plugins/forge/core/init-ledger.sh"
echo "After pulling skill edits: re-run this script (Grok copies on install)."

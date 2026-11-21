#!/bin/bash
# Warns at session start when a vault's .understory/scripts/ has drifted from
# the field-kit SSOT, so bin/sync-vault-scripts stays discoverable without a
# human having to remember it exists.
#
# Used by: Claude Code, SessionStart (plugins/vault/hooks/hooks.json)
# stdout:  a one-line signpost when scripts have drifted. Silence otherwise.
#
# FAIL-OPEN, deliberately. This is a signpost, not a guard: it cannot verify
# a vault it cannot reach, so it stays quiet rather than block the session.

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

plugin_root="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)" || exit 0
field_kit_root="$(CDPATH= cd -- "$plugin_root/../.." && pwd -P)" || exit 0
sync_script="$field_kit_root/bin/sync-vault-scripts"
[ -x "$sync_script" ] || exit 0

vault=$(python3 - "$plugin_root/scripts" <<'PY' 2>/dev/null
import sys
sys.path.insert(0, sys.argv[1])
import vault_root
v = vault_root.require(fallback_to_global=True)
print(v if (v / ".understory").is_dir() else "")
PY
)
[ -n "$vault" ] || exit 0

"$sync_script" --check --vault "$vault" >/dev/null 2>&1 && exit 0

cat <<TXT
Vault script projection has drifted from field-kit SSOT.
Run: bin/sync-vault-scripts --write --vault "$vault"
If it refuses because vault_config.json is missing, migrate first:
  python3 plugins/vault/scripts/vault_config.py migrate --vault "$vault"   (dry run; add --write to apply)
TXT

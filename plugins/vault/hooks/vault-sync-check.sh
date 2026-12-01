#!/bin/bash
# Warns at session start when a vault's .understory/scripts/ has drifted from
# the standalone understory SSOT (ADR-0037).
#
# Used by: Claude Code, SessionStart (plugins/vault/hooks/hooks.json)
# stdout:  a one-line signpost when scripts have drifted. Silence otherwise.
#
# FAIL-OPEN, deliberately. This is a signpost, not a guard: it cannot verify
# a vault or understory install it cannot reach, so it stays quiet rather than
# blocking the session.

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

command -v understory-sync >/dev/null 2>&1 || exit 0
understory-sync --check >/dev/null 2>&1 && exit 0

cat <<'TXT'
Vault script projection has drifted from the understory SSOT.
Run: understory-sync --write
TXT

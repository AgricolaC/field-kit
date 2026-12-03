#!/bin/bash
# Warns at session start when a vault's .understory/scripts/ has drifted from
# the standalone understory SSOT (ADR-0037).
#
# Used by:
#   Claude Code  plugins/vault/hooks/hooks.json   SessionStart
#   Antigravity  harness/antigravity/hooks.json   SessionStart (arg: antigravity)
# stdout:  plain signpost (Claude Code) or injectSteps JSON (Antigravity) on exit 1 drift;
#          quiet (or {} in Antigravity) otherwise.
#
# FAIL-OPEN, deliberately. This is a signpost, not a guard: it cannot verify
# a vault or understory install it cannot reach, so exit 2 (unreachable/sandboxed)
# and missing understory-sync stay quiet rather than falsely reporting drift.

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

emit_quiet() {
  case " $* " in
    *" antigravity "*) printf '{}\n' ;;
  esac
  exit 0
}

SYNC_BIN="${UNDERSTORY_SYNC_BIN:-$(command -v understory-sync || true)}"
[ -n "$SYNC_BIN" ] && [ -x "$SYNC_BIN" ] || emit_quiet "$@"

rc=0
"$SYNC_BIN" --check >/dev/null 2>&1 || rc=$?
[ "$rc" -eq 1 ] || emit_quiet "$@"

msg=$(cat <<'TXT'
Vault script projection has drifted from the understory SSOT.
Run: understory-sync --write
TXT
)

case " $* " in
  *" antigravity "*)
    python3 -c 'import json, sys; t = sys.stdin.read().strip(); print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": t, "metadata": {"user_markdown": t}}}]}))' <<<"$msg"
    ;;
  *)
    printf '%s\n' "$msg"
    ;;
esac

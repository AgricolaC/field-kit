#!/bin/bash
# Sub-agent spawn gate. Spawns run from an approved plan file
# (rules/global.md, ADR-0032). The logic lives in subagent_gate.py beside
# this script; this wrapper only finds it and fails closed without it.
#
# Used by:
#   Claude Code  plugins/core/hooks/hooks.json   PreToolUse + PostToolUse ("post")
#   Antigravity  harness/antigravity/hooks.json  PreToolUse + PostToolUse (arg: antigravity)
#
# stdin:  hook JSON
# stdout: Claude   pre: permissionDecision "ask", or nothing once the plan is approved
#         Antigravity pre: {"decision": "force_ask"|"allow"}; post: {}
# exit:   0 always; a decision is structured output, not a hook crash

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

# Resolve the real directory, following symlinks, so the Antigravity plugin's
# link to this script still finds subagent_gate.py.
src=$0
while [ -L "$src" ]; do
  dir=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)
  src=$(readlink "$src")
  case $src in /*) ;; *) src=$dir/$src ;; esac
done
here=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)

FK_GUARD="${FK_GUARD_BIN:-$here/../../../bin/fk-guard}"
if [ "${FK_GUARD_DISABLE:-0}" != "1" ] && [ -x "$FK_GUARD" ]; then
  exec "$FK_GUARD" subagent "$@"
fi

fallback() {
  local reason="The sub-agent gate cannot run ($1), so every spawn needs approval. rules/global.md: sub-agents run from an approved plan."
  shift
  case " $* " in
    *" post "*) case " $* " in *" antigravity "*) printf '{}\n' ;; esac ;;
    *" antigravity "*) printf '{"decision":"force_ask","reason":"%s"}\n' "$reason" ;;
    *) printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s"}}\n' "$reason" ;;
  esac
  exit 0
}

command -v python3 >/dev/null 2>&1 || fallback "python3 is not on PATH" "$@"
[ -f "$here/subagent_gate.py" ] || fallback "subagent_gate.py is missing beside ask-subagent.sh" "$@"

exec python3 -S "$here/subagent_gate.py" "$@"

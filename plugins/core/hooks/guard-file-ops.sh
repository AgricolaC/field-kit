#!/bin/bash
# PreToolUse file-operation guard. Blocks sensitive reads (~/.ssh, ~/.config/gh/hosts.yml,
# ~/.git-credentials, ~/.netrc, model-trials keys.json), protected writes (.git/hooks,
# .git/config, $STATE/{plans,approvals}), and out-of-scope edits when bound to a plan role.
#
# Used by:
#   Claude Code  plugins/core/hooks/hooks.json   PreToolUse (Write|Edit|NotebookEdit|Read)
#   Antigravity  harness/antigravity/hooks.json  PreToolUse (arg: antigravity)
#
# stdin:  hook JSON
# stdout: Claude Code  allow/no-opinion: silent (exit 0); deny: hookSpecificOutput JSON
#         Antigravity  allow/no-opinion: {"decision":"ask"}; deny: {"decision":"deny","reason":...}
# exit:   0 always (decisions are structured output, failing closed on errors)

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"

src=$0
while [ -L "$src" ]; do
  dir=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)
  src=$(readlink "$src")
  case $src in /*) ;; *) src=$dir/$src ;; esac
done
here=$(CDPATH= cd -- "$(dirname -- "$src")" && pwd -P)

FK_GUARD="${FK_GUARD_BIN:-$here/../../../bin/fk-guard}"
if [ "${FK_GUARD_DISABLE:-0}" != "1" ] && [ -x "$FK_GUARD" ]; then
  exec "$FK_GUARD" file-ops "$@"
fi

fallback() {
  local reason="The file-ops guard cannot run ($1), so file operations are blocked (fail closed)."
  shift
  case " $* " in
    *" antigravity "*) printf '{"decision":"deny","reason":"%s"}\n' "$reason" ;;
    *) printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$reason" ;;
  esac
  exit 0
}

command -v python3 >/dev/null 2>&1 || fallback "python3 is not on PATH" "$@"
[ -f "$here/write_scope_guard.py" ] || fallback "write_scope_guard.py is missing beside guard-file-ops.sh" "$@"

exec python3 -S "$here/write_scope_guard.py" "$@"

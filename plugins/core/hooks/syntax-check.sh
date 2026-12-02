#!/bin/bash
# Cross-harness PostToolUse instant syntax feedback hook (fail-open).
# Checks Python, JSON, TOML, and shell syntax right after file edits.
#
# Used by:
#   Claude Code  plugins/core/hooks/hooks.json   PostToolUse (Write|Edit|NotebookEdit)
#   Antigravity  harness/antigravity/hooks.json  PostToolUse (arg: antigravity)
#
# stdin:  hook JSON
# stdout: Claude Code  silent on pass; hookSpecificOutput.additionalContext on syntax error
#         Antigravity  {} always; diagnostic written to stderr on syntax error
# exit:   0 always (fail-open diagnostic hook)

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
  exec "$FK_GUARD" syntax "$@"
fi

fail_open() {
  case " $* " in
    *" antigravity "*) printf '{}\n' ;;
  esac
  exit 0
}

command -v python3 >/dev/null 2>&1 || fail_open "$@"
[ -f "$here/syntax_check.py" ] || fail_open "$@"

exec python3 -S "$here/syntax_check.py" "$@"

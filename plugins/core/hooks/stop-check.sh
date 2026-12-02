#!/bin/bash
# Antigravity Stop hook verification runner (ADR-0040).
# Zero-cost no-op unless .sdd/verify.cmd or .agents/verify.cmd is present.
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
  exec "$FK_GUARD" stop-check "$@"
fi

printf '{}\n'
exit 0

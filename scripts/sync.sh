#!/usr/bin/env bash
# sync.sh [plugin ...] — force Claude Code to re-read a claude-kit plugin from this repo.
#
# WHY THIS EXISTS: the plugin cache is keyed by name/version, and it is a COPY of the
# source directory, not a symlink. `claude plugin update` compares VERSION NUMBERS, not
# file contents — so after editing a skill it reports "already at the latest version"
# and keeps serving the stale copy. Editing without syncing looks exactly like a skill
# that won't trigger, which is a miserable thing to debug.
#
# Uninstall+install is the only sequence that forces a fresh copy at an unchanged version.
set -uo pipefail

PLUGINS=("$@")
[ ${#PLUGINS[@]} -eq 0 ] && PLUGINS=(forge axiom slidev)

for p in "${PLUGINS[@]}"; do
  echo "==> syncing ${p}@claude-kit"
  # Always use the FULLY QUALIFIED id: `claude plugin uninstall` resolves by bare name and
  # will happily remove a different marketplace's plugin of the same name.
  claude plugin uninstall "${p}@claude-kit" >/dev/null 2>&1
  claude plugin install   "${p}@claude-kit" >/dev/null 2>&1 \
    && echo "    ok" || { echo "    FAILED — reinstall by hand before trusting anything"; exit 1; }
done

echo
echo "Cache refreshed. Skills/commands reload in a NEW session."

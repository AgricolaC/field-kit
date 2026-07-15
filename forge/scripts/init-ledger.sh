#!/usr/bin/env bash
# init-ledger.sh — resolve the ledger of record, seeding it on first use. Echoes the path.
#
# WHY THE LEDGER CANNOT LIVE IN THE PLUGIN: ${CLAUDE_PLUGIN_ROOT:-$HOME/dev/claude-kit/forge} points into the version-keyed
# plugin cache, and the cache is a COPY that sync.sh destroys and recreates on every edit. A
# ledger written there vanishes the first time you fix a typo in a skill. That is not
# hypothetical — see learnings.md, "the ledger of record".
#
# So the ledger is per-USER state, not plugin payload and not repo payload:
#
#   $FORGE_LEDGER                    if set — point this at a git-tracked file to version your ideas
#   ~/.claude/forge/IDEAS.md         otherwise — survives cache refresh, differs per installer
#
# Seeding is create-only. It will NEVER overwrite an existing ledger: the kill-reasons in it are
# the compounding asset, and a bootstrap that clobbers them would destroy the only thing that
# stops you having the same bad idea twice.
set -uo pipefail

LEDGER="${FORGE_LEDGER:-$HOME/.claude/forge/IDEAS.md}"

if [ ! -f "$LEDGER" ]; then
  mkdir -p "$(dirname "$LEDGER")" || { echo "REFUSE: cannot create $(dirname "$LEDGER")" >&2; exit 1; }
  TEMPLATE="$(cd "$(dirname "$0")/.." && pwd)/templates/IDEAS.template.md"
  if [ -f "$TEMPLATE" ]; then
    cp "$TEMPLATE" "$LEDGER" || { echo "REFUSE: cannot seed ledger at $LEDGER" >&2; exit 1; }
  else
    echo "REFUSE: ledger template missing at $TEMPLATE — the plugin install is incomplete." >&2
    exit 1
  fi
  echo "seeded new ledger: $LEDGER" >&2
fi

echo "$LEDGER"

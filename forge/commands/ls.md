---
description: Project-scoped view of the idea ledger. No argument lists tags with counts; with a tag, shows that project's rows plus the untagged section.
allowed-tools: Bash(bash:*)
---

## Ledger view

!`bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/view.sh" $ARGUMENTS`

Relay the output above verbatim in a code block — it is already compact by design.
Do not re-read the full ledger to "add detail"; the whole point of the view is not
loading every project's rows. If the operator asks about a specific row, THEN read
that row from the ledger of record.

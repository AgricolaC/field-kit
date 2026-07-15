---
name: ledger-view
description: Use when the user wants a project-scoped slice of the idea ledger — "show me the claude-kit rows", "what's tagged X", "run /ls for <tag>". No argument lists tags with counts; with a tag, shows that project's rows plus the untagged section. Distinct from idea-ledger's whole-backlog, status-sorted review — use this for a single project's rows, not a full backlog pass.
---

# ledger-view

## Ledger view

Execute the following script to view the ledger. If the user gave a tag, substitute it
literally for `<TAG>`; if they didn't, omit `<TAG>` entirely and run the script with no
arguments (this lists tags with counts). There is no automatic argument substitution here;
unlike a slash command, a skill body has no positional-argument templating.

```bash
bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/view.sh" <TAG>
```

Relay the output above verbatim in a code block — it is already compact by design.
Do not re-read the full ledger to "add detail"; the whole point of the view is not
loading every project's rows. If the operator asks about a specific row, THEN read
that row from the ledger of record.

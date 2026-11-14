---
name: vault-health
description: Autonomous batch mode for fixing vault orphans, missing backlinks, and tags.
disable-model-invocation: true
---


# Vault Health Autonomous Batch Protocol

Execute automated health checks and repairs across an Obsidian vault (orphaned notes, dead wikilinks, expired claims, duplicate principles). Operates 100% offline via `vault_cli.py lint`.

**Reads:** Vault markdown notes and `.understory/vectors.sqlite`.
**Produces:** `.understory/conflicts.json` and repairs dead links in-place.

## Workflow

### 1. Triage & Conflict Scan

Run full vault linting:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --json
```

The output JSON provides a categorized issue breakdown:
- `dead_link`: wikilinks pointing to non-existent notes.
- `orphan_page`: notes with zero incoming or outgoing wikilinks.
- `expired_claim`: time-bound statements whose deadline has passed.
- `duplicate_principle`: high-similarity redundant statements across notes.

Output a concise triage summary:
```markdown
Vault Health: N Total Findings
- A Dead Links (Autonomous repair via --fix)
- B Orphaned Notes (User gate / MOC mapping)
- C Expired Claims (Review required)
```

### 2. Autonomous Batch Execution

#### 2.A Dead Links (Deterministic Batch Fix)
Clean up invalid or broken wikilinks automatically:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --fix
```
This strips broken links pointing to deleted/missing files in a single pass.

#### 2.B Orphaned Notes (User Gate)
For notes flagged as `orphan_page`:
1. Query semantic similarity to find candidate topic hubs:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<note_title_or_concept>" --top-k 3 --json
   ```
2. Present proposed topic hubs or MOCs to the user for placement confirmation.

#### 2.C Incremental Single-Note Linting
When editing or reviewing a specific note:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --doc "Path/To/Note.md" --json
```

### 3. Refresh & Verification

Run a final scan to verify zero open issues:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>"
```

## Operational Invariants

1. **Deterministic Repairs**: Always use `vault_cli.py lint --fix` for link cleanup rather than manual regex edits.
2. **Reversibility**: In-place link fixes preserve surrounding text and note frontmatter.
3. **Zero Dangling Links**: New notes added during triage must immediately be indexed via `vault_cli.py index`.

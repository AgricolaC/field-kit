---
name: vault-health
description: Batch triage and confirmed repair for vault dead links, orphan notes, expired claims, and duplicate principles.
disable-model-invocation: true
---


# Vault Health Batch Protocol

Run health checks and confirmed repairs across an Obsidian vault (orphaned notes, dead wikilinks, expired claims, duplicate principles) via `vault_cli.py lint`. Always run `vault_cli.py lint` first; `vault_health_summary` only reads the last lint run's `.understory/conflicts.json` and reports clean when that file is missing.

**Reads:** Vault markdown notes and `.understory/vectors.sqlite`.
**Produces:** `.understory/conflicts.json` and, upon user approval, repairs dead links in-place.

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

Output a concise triage summary and ask for confirmation before applying repairs:
```markdown
Vault Health: N Total Findings
- A Dead Links (Proposed batch repair via --fix; requires confirmation)
- B Orphaned Notes (User gate / MOC mapping)
- C Expired Claims (Review required)
```

### 2. Batch Execution (After User Confirmation)

#### 2.A Dead Links (Deterministic Batch Fix)
Present the affected files and broken links from the triage scan first. Once the user confirms, clean up the invalid wikilinks:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --fix
```
This strips broken links pointing to deleted/missing files in a single pass.

#### 2.B Orphaned Notes (User Gate)
For notes flagged as `orphan_page`:
1. Query semantic similarity to find candidate topic hubs:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<note_title_or_concept>" --vault "<vault_path>" --top-k 3 --json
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

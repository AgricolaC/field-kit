# Vault Health & Repair Protocol

Diagnose and repair vault integrity issues: dead wikilinks, orphaned notes, expired claims, and duplicate principles. Runs locally via `vault_cli.py lint` and reads `.understory/conflicts.json` via `vault_health_summary` (MCP).

---

## 1. Triage & Conflict Scan

Check the last recorded summary via `vault_health_summary` (MCP), or run a fresh lint pass:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --json
```

Findings are categorized into four classes:
- `dead_link`: wikilinks pointing to non-existent notes.
- `orphan_page`: notes with extracted principles and zero incoming or outgoing wikilinks (older than 24h).
- `expired_claim`: time-bound statements whose deadline has passed.
- `duplicate_principle`: high-similarity redundant statements across notes.

Present a compact triage summary:
```markdown
Vault Health: N Total Findings
- A dead_link (eligible for deterministic --fix)
- B orphan_page (propose MOC/hub links; operator confirms)
- C expired_claim (operator review)
- D duplicate_principle (operator review)
```

---

## 2. Remediation Rules

### 2.A Dead Links (Deterministic Cleanup)
`vault_cli.py lint --fix` strips only confirmed broken links pointing to non-existent notes while preserving surrounding text and frontmatter:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --fix
```
If the operator prefers creating missing notes instead of stripping links, inspect the `dead_link` list first and confirm before running `--fix`.

### 2.B Orphaned Notes (Operator Gate)
For each `orphan_page`:
1. Find candidate topic hubs via `vault_search` (MCP) or:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<note_title_or_concept>" --vault "<vault_path>" --top-k 3 --json
   ```
2. Present candidate MOCs or concept links and **wait for operator confirmation** before editing any note.

### 2.C Single-Note Incremental Lint
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --doc "Path/To/Note.md" --json
```

---

## 3. Re-Index & Verify

After repairs or new links, re-index and re-lint to confirm clean state:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>" --json
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" lint --vault "<vault_path>" --json
```

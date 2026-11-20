# Batch Ingest Protocol

Integrate multiple notes and documents from a folder in one workflow, sharing entity lookups across files (search once, link many).

---

## Step 1: Choose Review Mode

Ask the operator how to review the batch before scanning or editing:
- **Group review (recommended):** Analyze all files, cluster by topic, and confirm each group before writing changes.
- **Individual review:** Confirm each file one at a time.
- **Quick mode:** Show one consolidated summary table and proceed after a single confirmation.

Wait for the operator's choice.

---

## Step 2: Deterministic Scan

Enumerate the target folder locally (shell listing or Python scan — zero LLM cost):
1. Classify file types (Markdown, PDF, DOCX, XLSX, PPTX, media).
2. For Markdown files, inspect frontmatter headers to identify already-integrated notes vs. notes missing metadata.
3. Flag duplicate titles already present in the vault.

Report counts cleanly:
```markdown
Found N files in <folder>:
- X Markdown notes (Y complete, Z needing integration)
- A PDFs / Office documents
- B media files (route through media-transcript.md first if transcripts are needed)
- C already integrated (skipping)
- D potential duplicates (flagged for decision)
```

---

## Step 3: Analyze, Cache Entities & Group

For each file needing integration:
1. Stage binaries locally via `vault_cli.py ingest "<path>" --vault "<vault_path>" --json`; read Markdown files directly or via `vault_cli.py note read`.
2. Extract candidate topics, concepts, and people.
3. **In-session Entity Cache:** Normalize entity names (`lowercase, trimmed`). Before calling `vault_search` (MCP) or `vault_cli.py search`, check the in-session cache:
   - **Hit:** Reuse `{path, exists}` with zero extra lookup.
   - **Miss:** Run `vault_search` / `vault_cli.py search`, cache the result, and invalidate if a stub note is created for that entity during the run.
4. Cluster files by primary topic and present each group proposal before making edits:
   ```markdown
   Group 1: "AI Governance" (4 files)
   - model-evals.md -> moc: [[AI Governance]], concepts: [[Evaluation Harness]]
   - policy-brief.pdf -> new source mirror, moc: [[AI Governance]]

   Proceed with Group 1?
   ```

---

## Step 4: Execute Confirmed Groups

For each confirmed group:
1. Ensure a clean recovery point (git checkpoint if the vault is versioned, or report the exact list of files touched per group).
2. Stage binaries via `vault_cli.py ingest` and author/update notes via `vault_cli.py note create` / `vault_cli.py note set` (or approved diffs).
3. Create stub notes for confirmed new entities per [`single-note-categorization.md`](single-note-categorization.md) so zero dangling wikilinks are introduced.
4. Report group completion and ask before advancing to the next group.

---

## Step 5: Index & Verify

After all confirmed groups finish:
1. Re-index the vault:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>" --json
   ```
2. Report totals (files integrated, stubs created, entity-cache hits) and offer to run `vault:ops` health verification (`vault_health_summary` / `vault_cli.py lint --vault "<vault_path>" --json`).

---

## Critical Rules

1. **Always Confirm Before Mutating:** Present group or file proposals before editing existing notes or creating batches of files. (Note: `vault:ops` deterministic `--fix` only removes already-broken links to missing files; batch ingest never performs autonomous content edits.)
2. **Reuse Existing Entities:** Prefer existing vault notes over creating near-duplicate stubs.
3. **No Guesswork:** If an entity match is ambiguous, ask the operator rather than guessing.
4. **Normalize Filenames First:** When ingesting raw attachments with hash/camera filenames, run [`attachment-rename.md`](attachment-rename.md) first so embedded links stay stable.

# Deep Ingest Step-by-Step Execution Workflow

Detailed operational protocol for source staging, triage, block-anchor extraction, derived note authoring, and bidirectional backlink synchronization using `vault_cli.py` and the Vault MCP tools.

---

## Step 0: Source Type & Placement

1. **Discover Vault Folders:**
   - Read `.obsidian/app.json` inside `<vault_path>` if present to check configured `attachmentFolderPath` and `newFileFolderPath`.
   - Default staging output from `vault_cli.py ingest` goes to `00_Inbox/staging/<stem>.staged.md` unless overridden with `-o <output_dir>` and `--attachments-dir <dir>`.
2. **Naming Convention:**
   - Binary sources (`.pdf`, `.docx`, `.pptx`, `.xlsx`): `<Author>-<Year>_<Title>.<ext>` (hyphen between author and year, underscore between year and title, hyphens inside title). See [`attachment-rename.md`](attachment-rename.md).
   - Markdown mirrors live in the staging or literature folder, never inside the binary attachments directory.
3. **Stage Source Mirror:**
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest "<source_path>" \
     --vault "<vault_path>" \
     --summary "<1-sentence intent>" \
     --json
   ```

---

## Step 1: Ingest Triage & User Decision

1. **Read Staged Mirror:**
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note read "<staged_note_path>" --vault "<vault_path>" --json
   ```
2. **Check Existing Graph Neighborhood:**
   - Call the `vault_search` MCP tool (or `vault_cli.py search "<2-5 key topics>" --vault "<vault_path>" --expand-graph --json`) to discover existing notes, topic hubs, and overlapping concepts.
   - Optionally call `vault_query_principles` (MCP) to surface existing principles or potential contradictions.
3. **Present Recommendation and Halt:**
   - State an explicit recommendation (`Ingest`, `Defer`, or `Skip`), existing touchpoints (`[[Wikilinks]]`), and any gaps or redundancies.
   - **Mandatory Halt:** Wait for operator confirmation before authoring derived notes.

---

## Step 2: Topic Distillation & Output Mode

1. **Distill Topics:** Present concrete candidate takeaways in a numbered table:
   ```markdown
   | # | Topic | Core Claim |
   |---|---|---|
   | 1 | Single-context sessions | Models lack persistent memory across sessions without external stores. |
   | 2 | Jagged capability profiles | High performance on narrow benchmarks coexists with simple failure modes. |
   ```
2. **Confirm Selection & Mode:** Ask the operator which numbered items to extract (`all`, comma list, or range) and confirm the output mode:
   - **Sense-Making Note:** Bundles selected topics into one synthesis note (`type: [note]`).
   - **Multi-Zettel:** One atomic note per topic (`type: [zettel]`).
   - **Source-Mirror Only:** Keep only the staged/transcript note with updated frontmatter and block anchors.

---

## Step 3: Block Anchors

1. **Verify Existing Anchors:** For staged PDFs, cite page headings (`[[<source_stem>.staged#Page N|↗]]`). For transcripts written by `fetch_transcript.py`, cite the exact `^block-N` anchors already emitted in the file.
2. **Add Anchors to Plain Markdown Sources (if needed):** Append ` ^block-N` (preceded by a space) at the end of each cited paragraph with idempotent sequential numbering. Never fabricate a `^block-N` ID that does not exist in the source file.

---

## Step 4: Authoring Derived Notes

1. **Naming:** Use standalone concept titles without source prefixes (e.g., `Jagged Capability Profiles.md`, not `Source - Zettel 2.md`).
2. **Collision Check:** Check if `<Title>.md` already exists via `vault_get_concept` (MCP) or filesystem check. If it exists, ask whether to supplement the existing note or disambiguate with `<Title> (<Author>).md`.
3. **Write Derived Notes:** Use `vault_cli.py note create` (or apply approved diffs) following [`templates.md`](templates.md):
   - **Sense-Making shape:** `# <Title>`, `## Core Claim`, `## Takeaways` (each bullet carrying `[[<Source>#^block-N|↗]]` or `[[<Source>#Page N|↗]]`).
   - **Multi-Zettel shape:** `# <Concept Title>`, 1–3 focused paragraphs in your own words, `## Source` (`[[<Source>]] -- [[<Source>#^block-N|↗]]`).

---

## Step 5: Bidirectional Backlink Synchronization & Indexing

1. Inspect existing links and frontmatter on the source note:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note read "<source_note>" --vault "<vault_path>" --json
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note links "<source_note>" --vault "<vault_path>" --json
   ```
2. Update the source note's `status` to `processed` and merge newly created `[[Note Title]]` wikilinks into `related` without dropping existing entries:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note set "<source_note>" \
     --key "status" --val "processed" --vault "<vault_path>" --json
   ```
3. Re-index the vault so new notes are immediately searchable:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>" --json
   ```

---

## Fallback Path

If binary extraction (`vault_cli.py ingest`) fails on a damaged or unsupported file:
1. Report the exact exit code and error message; do not invent missing pages or quotes.
2. Offer to ingest available plain text or OCR output into a single fallback mirror note containing standard frontmatter (`templates.md`), `## Overview`, `## Key Claims` with verified page markers, and `## Source Text`.

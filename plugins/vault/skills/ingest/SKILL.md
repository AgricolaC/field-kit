---
name: ingest
description: "Ingest PDFs, webclips, media transcripts, meetings, and batches of notes into an Obsidian vault with block-level provenance, categorization, and attachment renaming."
disable-model-invocation: true
---

# Vault Ingest Hub

Unified, deterministic ingestion hub for turning raw sources (PDFs, Markdown, transcripts, webclips, recorded meetings, and attachment folders) into citable Obsidian vault notes with block-level provenance.

All CLI commands use `${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py` (pass `--vault "<vault_path>"` whenever running outside the vault root) and `${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py`. For semantic lookup of existing vault concepts, prefer the `vault_search` and `vault_get_concept` MCP tools (or `vault_cli.py search`).

## Dispatch Table

| Task | Load Reference |
|---|---|
| Deep single-source triage, block anchors, backlink sync | [`references/workflow-details.md`](references/workflow-details.md) |
| Frontmatter schema, hygiene rules, and note templates | [`references/templates.md`](references/templates.md) |
| Categorizing an existing note & creating concept stubs | [`references/single-note-categorization.md`](references/single-note-categorization.md) |
| Batch-integrating a folder of notes/docs with entity cache | [`references/batch-ingest.md`](references/batch-ingest.md) |
| Renaming attachments (`Author-Year_Title` / context) | [`references/attachment-rename.md`](references/attachment-rename.md) |
| Extracting video, podcast, or local audio transcripts | [`references/media-transcript.md`](references/media-transcript.md) |
| Summarizing a meeting transcript with `^block-N` quotes | [`references/meeting-summary.md`](references/meeting-summary.md) |

---

## Core 5-Step Deep Ingest Workflow

```
1. Stage Source        -> vault_cli.py ingest (or fetch_transcript.py for audio/video)
2. Triage & Confirm    -> read staged note, present topic themes, halt for confirmation
3. Select Output Mode  -> Sense-Making Note vs. Multi-Zettel vs. Source-Mirror Only
4. Author Notes        -> vault_cli.py note create + Two-Pass entity/relation extraction
5. Close Graph Loop    -> vault_cli.py note set + vault_cli.py index
```

### 1. Stage Source
Extract text, structure, and visual pages locally with zero API spend:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest "<path_to_source>" --vault "<vault_path>" --json
```
Writes `00_Inbox/staging/<stem>.staged.md` (or `-o <output_dir>`) with standard frontmatter and indexes chunks into `.understory/vectors.sqlite`. For video/audio/podcasts, extract first via [`references/media-transcript.md`](references/media-transcript.md).

### 2. Triage & Confirmation
Read the staged note:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note read "00_Inbox/staging/<stem>.staged.md" --vault "<vault_path>" --json
```
Check existing related notes via `vault_search` (MCP) or `vault_cli.py search "<topic>" --vault "<vault_path>" --json`. Present a concise summary with candidate topics and **halt for operator confirmation** before authoring derived notes.

### 3. Select Output Mode
Confirm the derivation target:
- **Sense-Making Note:** One comprehensive synthesis note (`type: [note]`).
- **Multi-Zettel:** N atomic mechanism notes (`type: [zettel]`, one idea per note).
- **Source-Mirror Only:** Keep the staged/transcript mirror with populated frontmatter and block anchors.

### 4. Author Derived Notes (Two-Pass Extraction)
Create derived notes via `vault_cli.py note create`:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note create "<vault_path>/Concept.md" \
  --title "Concept Title" \
  --tags "concept,research" \
  --body "Core mechanism synthesis..." \
  --summary "Derived from [[<source_stem>.staged]]" \
  --vault "<vault_path>" --json
```
Every factual claim cites its source page or block anchor: `[[<source_stem>.staged#Page 2|↗]]` or `[[<source_stem>#^block-N|↗]]`.

When extracting knowledge-graph notes from dense sources:
- **Pass 1 (Salience Taxonomy):** Extract only concrete Concepts, Methods, Tools, and Benchmarks/Events normalized to canonical singular names. Exclude generic nouns (`system`, `accuracy`) and isolated mentions.
- **Pass 2 (Relation Mapping):** Map directed predicates (`implements`, `extends`, `evaluates_on`, `subsumes`, `proves`) strictly between Pass 1 entities with exact passage evidence, then emit `[[wikilinks]]`.

### 5. Close Graph Loop
Mark the staged mirror as processed and update `related:` links:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note set "00_Inbox/staging/<stem>.staged.md" \
  --key "status" --val "processed" --vault "<vault_path>" --json
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" index --vault "<vault_path>" --json
```

---

## Operational Invariants

1. **Deterministic Staging First:** Stage binaries via `vault_cli.py ingest` and media via `fetch_transcript.py` before summarizing. Never summarize a source you have not read.
2. **User Confirmation Gate:** Always present proposals before batch edits, renames, or multi-note generation. Never mutate existing note prose silently.
3. **Autonomous Concept Titles:** Derived notes use standalone concept titles (`Lagrangian Duality.md`), never source prefixes.
4. **Verified Provenance:** Every summary claim cites an existing page or `^block-N` anchor. Never invent block IDs.
5. **No Dangling Wikilinks:** Reuse existing vault nodes via `vault_search` / `vault_get_concept` or create stub notes for genuinely new concepts.

---
name: knowledge-batch-ingest
description: Batch integrate a folder of notes and docs with thematic grouping and entity caching.
disable-model-invocation: true
---



# Batch Ingest

Integrate multiple notes and documents from a folder in one workflow.
Token-efficient: shares entity lookups across files (search once, link many).

## Step 1: ASK THE USER

Ask: "How would you like to handle this batch?"

- **Group review (recommended):** I analyze all files, group them by topic, and show you each group for confirmation before making changes.
- **Individual review:** I process each file like a single ingest and ask you before each one.
- **Quick mode:** I analyze all files, show you a summary, and proceed after one confirmation. Best for simple notes with clear topics.

Wait for the user's answer.

## Step 2: SCAN (deterministic, no LLM cost)

Use the host's file tools to list files in the target folder. For each file:

1. Check file type (markdown, PDF, DOCX, XLSX, PPTX)
2. For markdown: inspect frontmatter with the host's file tools or `vault_cli.py note read` (first 20 lines only)
3. Check which properties are already set (topics, concepts, description, etc.)

4. Detect duplicates: if a note with the same title already exists in the vault

Report to the user:
```
Found {N} files in {folder}:
- {X} markdown notes ({Y} with complete frontmatter, {Z} need integration)
- {A} PDFs
- {B} Office documents
- {C} already integrated (skipping)
- {D} potential duplicates (will flag)
```

## Step 3: ANALYZE AND GROUP

For each file that needs integration:

1. Read the content (markdown: the host's file tools or `vault_cli.py note read`; documents: `vault_cli.py ingest` or the host's file tools)
2. Identify entities (topics, concepts, persons)
3. **Entity cache:** Before calling `vault_search` (vault MCP tool) or `vault_cli.py search`, check the cache:
   - Cache hit: Reuse the previous search result (0 tokens)
   - Cache miss: Run `vault_search`, store result in cache
4. Group files by their primary topic/cluster

Present groups to the user (in group-review mode):
```
Group 1: "AI Ethics" (5 files)
  - ethics-of-ai.md -> Themen: [[KI]], [[Ethik]]
  - responsible-ai.pdf -> New source note, Themen: [[KI]]
  - fairness-metrics.md -> Konzepte: [[Fairness]]
  ...

Group 2: "Project Management" (3 files)
  - sprint-retro-march.md -> Themen: [[Projektmanagement]]
  ...

Shall I proceed with Group 1?
```

## Step 4: PROCESS (after confirmation)

For each confirmed group:

1. Create a checkpoint (for undo)
2. For each file in the group:
   - **PDF/Office:** Stage with `vault_cli.py ingest`, then author the Markdown note with full OKF frontmatter using the host's file tools (use `vault_cli.py note create` only for minimal new notes that only need `title`, `tags`, `aliases`, or provenance)
   - **Markdown:** Use `vault_cli.py note set` for frontmatter properties and edit the body with the host's file tools (never run `vault_cli.py note create` on an existing note; it overwrites the file and resets frontmatter to only `title`, `tags`, and `aliases`)
3. Create stub notes for genuinely new entities (same rules as ingest-deep single-note categorization: no dangling wikilinks)
4. Report progress after each file

After the group is done:
```
Group 1 complete: 5 files integrated, 2 stub notes created.
Proceed to Group 2, or undo Group 1?
```

## Step 5: SUMMARY

After all groups are processed:
```
Batch ingest complete:
- {N} files integrated
- {M} stub notes created
- {K} entities reused from cache
- {G} groups, each with a checkpoint for undo

Next: Run vault health check to verify graph integrity?
```

## Entity Cache Rules

- In-memory only, not persisted between sessions
- Key: normalized entity name (lowercase, trimmed)
- Value: { path: string, exists: boolean } from `vault_search` result
- Invalidate entry when a stub note is created for that entity
- Max 1000 entries (unlikely to exceed in one batch)

## Critical Rules

1. **NEVER modify existing notes without user confirmation** -- linking is thinking
2. **ALWAYS present proposals before making changes** -- no autonomous batch processing
3. **ONE checkpoint per group** -- each group independently reversible
4. **Prefer existing entities** -- the entity cache enforces this across the batch
5. **No AI slop** -- if unsure about an entity match, ask rather than guess

## Siblings, explicit-only

These do not compete for the router's attention. Name them when the batch
in front of you calls for one:

- `vault:knowledge-rename` -- batch-rename attachments (PDFs, images) to
  `Author-Year_Title` before ingesting them, so the links you write are stable.
- `vault:media-transcript` -- pull a transcript out of a video, podcast, or
  local recording first when the source is not already text.

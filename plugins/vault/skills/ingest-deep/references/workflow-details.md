# Ingest-Deep Step-by-Step Execution Workflow

> Vendored reference for `ingest-deep`. Detailed operational protocols, attachment storage paths, selection parsing, block anchor matching, and emergency procedures.

---

## Step 0: Source Type & Binary Placement

1. **Source Discovery**:
   - Check if source is a Chat-Attachment (`<attached_document ...>`) or an existing Vault-File (`vault://...`).
   - Read `.obsidian/app.json` for `attachmentFolderPath` (e.g. `Attachements/`) and `newFileFolderPath` (e.g. `Inbox/`). Never hardcode folder paths.
2. **Naming Convention (`Dateinamens-Konventionen.md`)**:
   - Binary format: `<attachmentFolderPath>/<Author>-<Year>_<Title>.<ext>` (hyphen between author and year, underscore between year and title, hyphens inside title). Example: `Gibson-2026_How-AI-Changes-the-IT-Operating-Model.pdf`.
3. **Storage & Markdown Mirror Creation**:
   - Binaries (`.pdf`, `.docx`, `.pptx`, `.xlsx`) live in `attachmentFolderPath`.
   - Markdown notes (`.md`) live in `newFileFolderPath`. Never move `.md` notes into `Attachements/`.
   - Stage the binary via `vault_cli.py ingest` and author the Markdown mirror with full OKF frontmatter using the host's file tools (only use `vault_cli.py note create` for minimal new notes that only need `title`, `tags`, and `aliases`):
     ```bash
     python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest \
       "<attachmentFolderPath>/<Author>-<Year>_<Title>.pdf" \
       --output-dir "<newFileFolderPath>" --json
     ```

---

## Step 1: Ingest Triage & User Decision

1. **Triage the source**: run `vault_cli.py search "<2-5 key topics>" --vault "<vault_path>" --json` (or the `vault_search` MCP tool) to find related notes and clusters. No single triage tool exists; build the card from these results: related notes, cluster match, and gaps.
2. **Present Recommendation in Chat**:
   - State explicit verdict: `Empfehlung: <Ingest | Spaeter | Verwerfen>`.
   - Detail direct touchpoints (`[[Wikilinks]]`), knowledge gaps, and potential echo-chamber risks.
3. **Ask Confirmation** (ask the user in chat):
   - Prompt: `"Wie weiter mit dieser Quelle?"` with options `["Ingest (Empfehlung folgen)", "Spaeter", "Verwerfen"]`.
   - **Mandatory Halt**: Do not execute subsequent steps before user response.

---

## Step 2: Topic Distillation & Output Mode

1. **Distill Topics**: Extract distinct, concrete takeaways from the source into a table:
   ```markdown
   | # | Thema | Kernaussage |
   |---|---|---|
   | 1 | LLMs als Ghosts | Single-context-Wesen ohne Memory zwischen Sessions. |
   | 2 | Jagged Intelligence | Punktuelle Spitzenleistung neben krassem Versagen. |
   ```
2. **Select Topics** (ask the user in chat):
   - Prompt user for topics (supports "Alle", comma list `1,3,5`, or range `2-6`).
3. **Select Output Mode** (ask the user in chat):
   - Options:
     - `Eine Sense-Making-Note` (bundles all selected topics into 1 comprehensive note, `type: - note`).
     - `Mehrere Zettel` (atomic zettel per topic, `type: - zettel`).
     - `Nur Source-Note behalten` (sets block-IDs in source, no derived notes).
     - `Doch nicht ingesten` (aborts run gracefully).

---

## Step 3: Block Anchors & `ingest_deep`

1. **Extract Verbatim Anchors**:
   - Select exactly ONE 5-10 word verbatim phrase from the source markdown for each selected topic.
   - Anchors must match source language exactly (e.g. English anchor for English transcript even if notes are in German).
2. **Execute Tool Call**:
   ```
   ingest_deep
     source_path="<vault-path>"
     mode="dialog"
     output_mode="source-only"
     cluster="<from triage>"
     block_anchors=["<verbatim phrase 1>", "<verbatim phrase 2>"]
   ```
3. **Capture Block Map**:
   - Retrieve the resulting map `anchor-text -> block-id` (`^block-N`). Never fabricate block IDs.

---

## Step 4: Authoring Derived Notes

1. **Naming**: Autonomous concept titles without source prefixes (e.g. `Jagged Intelligence.md`, not `Karpathy - Zettel 2 - Jagged Intelligence.md`).
2. **Collision Check**: If the file exists, ask the user whether to supplement it or to append an author suffix (`<Title> (<Author>).md`). Supplement with the host's file tools; never run `note create` on an existing file, because it replaces it.
3. **Auto-Loop Execution**:
   - Write all $N$ notes continuously in one loop without mid-run pauses.
   - For **Sense-Making**:
     ```markdown
     # <Title>
     ## Kernaussage
     <1-3 sentences>
     ## Take-Aways
     - <Takeaway 1> [[<Source>#^block-N|↗]]
     ```
   - For **Multi-Zettel**:
     ```markdown
     # <Concept Title>
     <1-3 focused paragraphs in own words>
     ## Quelle
     [[<Source>]] -- siehe [[<Source>#^block-N|↗]]
     ```
   - Append dynamic base query to the Source-Mirror note:
     ```markdown
     ## Abgeleitete Zettel
     ```base
     from ""
     where resource = link(this.file)
     sort created asc
     ```
     ```

---

## Step 5: Bidirectional Backlink Synchronization

1. Read source frontmatter via `vault_cli.py note read "<Source-Path>" --json` (or the host's file tools).
2. Compose complete `related:` list merging existing entries with all newly created note wikilinks (`"[[New-Note]]"`).
3. Update `related` via `vault_cli.py note set` (always include old + new entries to prevent data loss):
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note set "<Source-Path>" \
     --key "related" --val '["[[existing]]", "[[new-zettel-1]]", "[[new-zettel-2]]"]' \
     --vault "<vault_path>" --json
   ```

---

## Emergency Fallback Path

If `vault_cli.py ingest` fails due to environment or parser errors:
1. Extract text and page headings from the attachment using the host's file tools.
2. Write a single fallback note using the host's file tools (since `vault_cli.py note create` only sets `title`, `tags`, and `aliases`) containing OKF frontmatter, `## Overview`, `## Kernaussagen` with page references (`[[<Source>#page=N|↗]]`), and `## Originaltext`.
3. Complete in a single pass without endless retry loops.

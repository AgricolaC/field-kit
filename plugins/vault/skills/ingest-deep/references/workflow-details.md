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
   - Create Markdown mirror using `ingest_document`:
     ```
     ingest_document
       source_path="<attachmentFolderPath>/<Author>-<Year>_<Title>.pdf"
       output_path="<newFileFolderPath>/<Author>-<Year>_<Title>.md"
       header_content="<OKF Frontmatter Verbatim>"
     ```

---

## Step 1: Ingest Triage & User Decision

1. **Call `ingest_triage`**:
   - Pass `source_uri="vault://<path>"` and `query="<2-5 key topics>"`.
   - Receive Triage card: Cluster-Match, Domain Diversity, Semantic Related Notes, Memory Facts, History Chats.
2. **Present Recommendation in Chat**:
   - State explicit verdict: `Empfehlung: <Ingest | Spaeter | Verwerfen>`.
   - Detail direct touchpoints (`[[Wikilinks]]`), knowledge gaps, and potential echo-chamber risks.
3. **Ask Confirmation (`ask_followup_question`)**:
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
2. **Select Topics (`ask_followup_question`)**:
   - Prompt user for topics (supports "Alle", comma list `1,3,5`, or range `2-6`).
3. **Select Output Mode (`ask_followup_question`)**:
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
2. **Collision Check**: If file exists, ask via `ask_followup_question` whether to supplement or append author suffix (`<Title> (<Author>).md`).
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

1. Read source frontmatter: `get_frontmatter path="<Source-Path>"`.
2. Compose complete `related:` list merging existing entries with all newly created note wikilinks (`"[[New-Note]]"`).
3. Execute REPLACE via `update_frontmatter` (always include old + new to prevent data loss):
   ```
   update_frontmatter
     path="<Source-Path>"
     updates={"related": ["[[existing]]", "[[new-zettel-1]]", "[[new-zettel-2]]"]}
   ```

---

## Emergency Fallback Path

If `ingest_document` and `ingest_deep` both fail due to environment/provider errors:
1. Extract text and page headings from `<attached_document>`.
2. Write a single fallback note via `write_file` containing OKF frontmatter, `## Overview`, `## Kernaussagen` with page references (`[[<Source>#page=N|↗]]`), and `## Originaltext`.
3. Complete in a single tool call without endless retry loops.

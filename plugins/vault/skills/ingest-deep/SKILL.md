---
name: ingest-deep
description: Deep multi-turn ingest of PDFs, URLs, and docs into notes with block refs.
disable-model-invocation: true
---


# Multi-Modal Deep Ingest Protocol

Execute deep sense-making for research PDFs, webclips, transcripts, and long-form documents with block-level provenance. Operates 100% offline via `vault_cli.py ingest` and `vault_cli.py note`.

**Reads:** PDF, markdown, transcript, or text files.
**Produces:** Staged extraction in `00_Inbox/staging/<stem>.staged.md` and derived atomic notes.

## 5-Step Workflow

```
1. Stage Source via CLI (vault_cli.py ingest)
2. Triage & User Topic Confirmation
3. Select Output Mode (Sense-Making Note vs. Atomic Zettels)
4. Author Derived Notes (new notes only; never overwrite)
5. Sync Bidirectional Backlinks
```

### 1. Stage Source
Extract text, structure, and visual attachments using zero-token local extraction:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" ingest "<path_to_source>" --json
```
This produces `00_Inbox/staging/<stem>.staged.md` with:
- Dual-pass classification (digital pages vs. rasterized visual pages).
- Standard frontmatter (`type: staged-ingest`, `status: staged`).
- Immediate indexing into `.understory/vectors.sqlite`.

### 2. Triage & Confirmation
Read the staged markdown note:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note read "00_Inbox/staging/<stem>.staged.md" --json
```
Present a concise summary to the user with key topic themes. **Halt for user confirmation** before drafting notes.

### 3. Select Output Mode
Ask the user to confirm the derivation target:
- **Sense-Making Note:** 1 comprehensive synthesis note.
- **Multi-Zettel:** N atomic mechanism notes (1 idea per card).

### 4. Author Derived Notes
Check first whether the target note exists. `vault_cli.py note create` writes a new file with only `title`, `tags` and `aliases` in its frontmatter and replaces any file already at that path, so use it only for a note that does not exist yet. To supplement an existing note, or to write full OKF frontmatter, edit the file with the host's file tools.

For a new note:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note create "<vault_path>/Concept.md" \
  --title "Concept Title" \
  --tags "concept,research" \
  --body "Core mechanism synthesis..." \
  --summary "Derived from [[<source_stem>.staged]]" \
  --json
```
Every key claim must cite the staged source page or block ref: `[[<source_stem>.staged#Page 2|↗]]`.

## Two-Pass Structured Extraction Architecture

When extracting dense knowledge graph entities and relations from staged sources, enforce a strict two-pass process:

### Pass 1: Salience Entity Taxonomy
Extract only entities fitting strict conceptual categories:
- **Concepts**: Core theories, philosophies, mental models, mathematical objects.
- **Methods**: Specific algorithms, derivations, proofs, empirical techniques.
- **Tools**: Frameworks, systems, libraries, software artifacts.
- **Events / Benchmarks**: Datasets, competitions, empirical baselines.

*Rules*:
1. Exclude generic nouns (`system`, `accuracy`, `function`) unless explicitly redefined as a foundational concept.
2. Exclude isolated mentions that appear without contextual relation to the main narrative.
3. Normalize to canonical, singular forms (`Neural Network`, not `neural networks`).

### Pass 2: Closed-Vocabulary Relation Mapping with `<analysis>`
Map relations *strictly between entities identified in Pass 1*. Before outputting final notes or triples, reason systematically inside `<analysis>` tags:
1. **Passage Mapping**: Quote the exact sentence or passage supporting each entity.
2. **Predicate Directionality**: Ensure (Subject | predicate | Object) accurately reflects truth (e.g. `Transformer | introduces | Self-Attention`, not reversed). Use precise predicates (`implements`, `extends`, `evaluates_on`, `subsumes`, `proves`).
3. **Connectivity Audit**: Audit unlinked entities from Pass 1 to find indirect or subtle relations, eliminating orphan nodes.
4. **Wikilink Generation**: Convert verified relations into explicit `[[wikilinks]]` in the note body.

### 5. Close Graph Loop
Update the staged note's frontmatter to link to all generated notes:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" note set "00_Inbox/staging/<stem>.staged.md" \
  --key "status" --val "processed" --json
```

## Operational Invariants

1. **Deterministic Staging**: Always stage sources via `vault_cli.py ingest` before reading or extracting quotes.
2. **Autonomous Naming**: Derived notes must have standalone concept titles (e.g. `Lagrangian Duality.md`), never source prefixes.
3. **Instant Searchability**: Staged notes and derived cards are automatically indexed on save.

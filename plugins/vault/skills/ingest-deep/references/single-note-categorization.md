# Single-Note Categorization & Stub-Note Protocol

> Reference seam for categorizing standalone Markdown notes, mapping them to topic hubs and concept nodes, and generating structured stub notes without dangling Wikilinks.

---

## 1. Single-Note Categorization Workflow

When an existing Markdown note needs systematic integration into the Obsidian knowledge graph, follow these steps:

### Step 1: Content & Entity Analysis
1. Read the target note using `vault_cli.py note read "<path>" --json` or the host's file tools.
2. Extract key semantic entities:
   - **Topics (Themen)**: Broad knowledge domains and navigational hubs (e.g. `[[Philosophy]]`, `[[Agentic AI]]`, `[[Project Management]]`).
   - **Concepts (Konzepte)**: Specific theories, mechanisms, or principles (e.g. `[[Categorical Imperative]]`, `[[Prompt Injection]]`, `[[Zettelkasten Method]]`).
   - **Entities**: Persons, Projects, Organizations mentioned in the text.
3. Inspect existing YAML frontmatter: detect empty, missing, or pre-existing property values.

### Step 2: Semantic Graph Search & Bilingual Property Alignment
For each identified topic, concept, or person:
1. Search the vault via the `vault_search` MCP tool (or `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py" search "<query>" --vault "<vault_path>" --json`).
2. **Prioritize Existing Nodes**: Always reuse existing notes and established topic hubs rather than spawning fragmented duplicates.
3. **Bilingual Frontmatter Mapping**: Detect whether the vault or target note uses German or English frontmatter keys:

| Canonical Role | English YAML Key | German YAML Key | Value Format |
|---|---|---|---|
| Topic Hubs | `moc` / `topics` | `Themen` / `Thema` | `["[[Topic Note]]"]` |
| Specific Concepts | `concepts` / `related` | `Konzepte` / `Konzept` | `["[[Concept Note]]"]` |
| Primary Source | `resource` | `Quelle` | `"[Title](path/or/url)"` |
| Tags | `tags` | `Schlagwörter` / `tags` | `[lowercase-tag]` |
| Summary | `description` | `Zusammenfassung` | `"Under 25 words."` |
| Note Type | `type` | `Kategorie` | `[concept \| topic \| person]` |

4. Distinguish **Topics vs Concepts**:
   - `Themen:` contains *only* Wikilinks to hub notes with `type: [topic]` or `Kategorie: Thema`.
   - `Konzepte:` contains *only* Wikilinks to specific concept notes with `type: [concept]` or `Kategorie: Konzept`.


### Step 3: Present Proposal to User
Display the structured proposal and **HALT** for user confirmation:

```markdown
Categorization proposal for "[Note Title]":

**Properties:**
- Topics: ["[[Topic A]]", "[[Topic B]]"]
- Concepts: ["[[Concept X]]"]
- Related: ["[[Person Y]]"]
- Description / Summary: "Single sentence summary under 25 words."
- Tags: [tag-one, tag-two, tag-three]

**New Entities to Stub** (no existing note in vault):
- Concept "Z" -> Create stub note? [YES/NO]
- Person "W" -> Create stub note? [YES/NO]

Shall I apply these properties and generate the confirmed stub notes?
```

### Step 4: Apply Updates & Create Stub Notes
Upon confirmation:
1. Update the target note's frontmatter via `vault_cli.py note set "<path>" --key "<key>" --val '<json_list>' --vault "<vault_path>"` (or the host's file tools):
   - Never overwrite existing populated fields.
   - Format Wikilink lists as YAML arrays: `["[[Topic A]]", "[[Topic B]]"]`.
2. For each confirmed new entity, generate a stub note in `Inbox/` (see Section 2).

---

## 2. Structured Stub-Note Creation

To prevent dangling Wikilinks in the knowledge graph, every referenced new entity must be backed by a stub note.

### Stub-Note Schema & Layout

Write new stub notes to `Inbox/<Entity-Name>.md`:

```yaml
---
title: "Entity Name"
description: "Single sentence definition or core principle under 25 words."
tags:
  - relevant-tag
type:
  - concept # or topic, person, project
moc:
  - "[[Parent-Topic-Hub]]"
related:
  - "[[Originating-Note]]"
Permanent: false
---

[2-3 concise paragraphs defining what this entity is, why it matters, and its core mechanism.]

## Key Facets & Dimensions

- **Aspect 1**: Brief explanation of key component.
- **Aspect 2**: Practical context or theoretical grounding.

## Graph Connections

- Referenced by: [[Originating-Note]]
- Related Concepts: [[Related Concept A]], [[Related Concept B]]
```

---

## 3. Critical Graph Integrity Rules

1. **No Dangling Wikilinks**: Every `[[Wikilink]]` written into frontmatter or body text must either point to an existing note or have a stub note created in the same run.
2. **Safe Inbox Placement**: All new notes and stub notes must be created in `Inbox/` so the user retains ultimate organizational control.
3. **Immutability of Core Content**: When linking an existing note, only update frontmatter properties and backlink callouts—never mutate or delete user body text.
4. **List Syntax Invariant**: Wikilink properties must always be written as YAML arrays (`["[[Link]]"]`), never as unquoted or comma-separated plain strings.

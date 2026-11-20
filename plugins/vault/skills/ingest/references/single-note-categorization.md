# Single-Note Categorization & Stub-Note Protocol

Categorize standalone Markdown notes, map them to existing topic hubs and concept nodes, and create structured stub notes without dangling wikilinks.

---

## 1. Single-Note Categorization Workflow

### Step 1: Content & Entity Analysis
1. Read the target note via `vault_cli.py note read "<note_path>" --vault "<vault_path>" --json` (or read the file directly).
2. Extract key semantic entities:
   - **Topics (`moc` / `Themen`):** Broad knowledge domains and navigational hubs (e.g. `[[Philosophy]]`, `[[Agentic AI]]`, `[[Project Management]]`).
   - **Concepts (`concepts` / `Konzepte`):** Specific theories, mechanisms, or principles (e.g. `[[Categorical Imperative]]`, `[[Prompt Injection]]`).
   - **Entities (`related`):** Persons, projects, or organizations mentioned in the text.
3. Inspect existing YAML frontmatter and preserve already populated keys.

### Step 2: Semantic Lookup & Bilingual Property Alignment
For each identified topic, concept, or person:
1. Search existing vault notes using the `vault_search` MCP tool (or `vault_cli.py search "<entity>" --vault "<vault_path>" --top-k 5 --json`).
2. **Reuse Existing Nodes First:** Always link established notes and topic hubs rather than spawning duplicate stubs.
3. **Bilingual Frontmatter Mapping:** Match the vault's existing key language (English or German):

| Canonical Role | English YAML Key | German YAML Key | Value Format |
|---|---|---|---|
| Topic Hubs | `moc` / `topics` | `Themen` / `Thema` | `["[[Topic Note]]"]` |
| Specific Concepts | `concepts` / `related` | `Konzepte` / `Konzept` | `["[[Concept Note]]"]` |
| Primary Source | `resource` | `Quelle` | `"https://..."` or `"[[Source Note]]"` |
| Tags | `tags` | `Schlagwörter` / `tags` | `[lowercase-tag]` |
| Summary | `description` | `Zusammenfassung` | `"Under 25 words."` |
| Note Type | `type` | `Kategorie` | `[concept \| topic \| person]` |

### Step 3: Present Proposal and Halt
Display the proposed frontmatter updates and any genuinely new stub notes, then **halt for operator confirmation**:

```markdown
Categorization proposal for "<Note Title>":

Properties:
- Topics: ["[[Topic A]]", "[[Topic B]]"]
- Concepts: ["[[Concept X]]"]
- Related: ["[[Person Y]]"]
- Description: "Single sentence summary under 25 words."
- Tags: [tag-one, tag-two, tag-three]

New Entities to Stub (no existing note found):
- Concept "Z" -> Create stub note? [yes/no]

Apply these updates and create the confirmed stub notes?
```

### Step 4: Apply Updates & Create Stubs
Upon confirmation:
1. Update missing frontmatter keys on the target note using `vault_cli.py note set` (or an approved diff) without overwriting existing populated values or mutating body prose.
2. Create confirmed stub notes in the vault's inbox folder (`00_Inbox/` or configured `newFileFolderPath`) using `vault_cli.py note create`.
3. Re-index with `vault_cli.py index --vault "<vault_path>" --json`.

---

## 2. Structured Stub-Note Schema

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
---

2-3 concise paragraphs defining what this entity is, why it matters, and its core mechanism.

## Key Facets

- **Aspect 1:** Brief explanation of key component.
- **Aspect 2:** Practical context or theoretical grounding.

## Graph Connections

- Referenced by: [[Originating-Note]]
- Related Concepts: [[Related Concept A]], [[Related Concept B]]
```

---

## 3. Graph Integrity Invariants

1. **No Dangling Wikilinks:** Every `[[Wikilink]]` written into frontmatter or body text must point to an existing note or a stub note created in the same run.
2. **Inbox Placement:** Place new stub notes in the vault's inbox folder (`00_Inbox/` or `newFileFolderPath`) so the operator controls long-term filing.
3. **Preserve Body Prose:** Categorization updates frontmatter and optional backlink sections only; never alter user body text without approval.
4. **Quoted YAML Lists:** Format wikilink properties as quoted YAML arrays (`["[[Link]]"]` or multi-line `- "[[Link]]"`).

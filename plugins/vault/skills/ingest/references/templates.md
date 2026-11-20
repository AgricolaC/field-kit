# Ingest Templates & Frontmatter Hygiene

Master frontmatter schema, hygiene rules, concrete examples, and legacy property migration table for notes authored by `vault:ingest`.

---

## 1. Standard Frontmatter Schema

Use the vault's configured template under `90_Meta/templates/` if present (`literature.md`, `concept.md`), or this canonical OKF frontmatter schema:

```yaml
---
title: ""
description: ""
resource: ""
tags: []
type: []
moc: []
related: []
timestamp: ""
uid:
---
```

---

## 2. Frontmatter Hygiene Rules

1. **`type` — YAML list (1–2 entries):**
   - First entry (mandatory category): one of `- source`, `- note`, `- zettel`, `- moc`, `- person`, `- project`, `- meeting`.
   - Second entry (optional subtype): e.g. `- Paper`, `- Report`, `- Transcript`, `- Interview`, `- Webclip`, `- Slide Deck`.
   - Avoid inline arrays like `[source, Paper]` when writing multi-line YAML frontmatter.
2. **Double-Quotes on All Strings:**
   - Enclose string values in double quotes (`"`), escaping inner quotes with `\"`.
3. **`moc` — YAML list of Quoted Wikilinks:**
   - 2–5 entries linking strictly to topic or concept hub notes (`- "[[Topic Hub]]"`).
   - Never put people, projects, or derived notes in `moc:`; those belong in `related:`.
4. **`related` — YAML list of Quoted Wikilinks:**
   - Connected authors, projects, sibling sources, or derived Zettel notes.
   - For Sense-Making and Zettel notes, keep the primary source in `resource:` rather than duplicating it in `related:`.
5. **`resource` — Source Provenance:**
   - **Binary source (PDF/DOCX/PPTX/XLSX):** Quoted relative path or markdown reference inside the vault attachment folder, e.g. `resource: "attachments/Author-2026_Short-Title.pdf"`.
   - **Web / URL source:** Quoted HTTPS URL: `resource: "https://example.org/paper"`.
   - **Derived note (Sense-Making / Zettel):** Quoted wikilink to the source-mirror note: `resource: "[[Author-2026_Short-Title]]"`.
6. **`tags` — Lowercase Hyphenated Keywords:**
   - 3–5 lowercase entries (`- distributed-systems`, `- consensus`).
7. **`description`:**
   - One concise sentence in the source language, max 25 words.
8. **`timestamp`:**
   - Quoted ISO-8601 datetime (`"2026-04-15T00:00:00"`): publication date for sources, creation date for derived notes.
9. **`uid`:**
   - Left empty (`uid:`) if an automated UID plugin populates it on save.

---

## 3. Concrete Frontmatter Examples

### 3.A Source-Mirror Note (PDF Source)
```yaml
---
title: "Author-2026_Operating-Model-Shifts"
description: "Analysis of how generative tooling reshapes software delivery and operating models."
resource: "attachments/Author-2026_Operating-Model-Shifts.pdf"
tags:
  - operating-model
  - software-delivery
  - architecture
type:
  - source
  - Report
moc:
  - "[[Operating Models]]"
  - "[[Software Architecture]]"
related:
  - "[[Example Author]]"
timestamp: "2026-04-15T00:00:00"
uid:
---
```

### 3.B Atomic Zettel Note
```yaml
---
title: "Trust as a Measurable Deliverable"
description: "System trust is an engineered, auditable output rather than an informal organizational attribute."
resource: "[[Author-2026_Operating-Model-Shifts]]"
tags:
  - trust
  - governance
  - reliability
type:
  - zettel
moc:
  - "[[Operating Models]]"
  - "[[System Reliability]]"
related:
  - "[[Example Author]]"
timestamp: "2026-06-29T14:30:00"
uid:
---
```

### 3.C Comprehensive Sense-Making Note
```yaml
---
title: "Systematic Verification in Agentic Engineering"
description: "Synthesis of how software construction shifts from manual drafting toward mechanized verification."
resource: "[[Author-2026_Agentic-Engineering]]"
tags:
  - software-engineering
  - verification
  - agentic-workflows
type:
  - note
moc:
  - "[[Software Engineering]]"
  - "[[Verification]]"
related:
  - "[[Example Author]]"
timestamp: "2026-06-29T15:00:00"
uid:
---
```

### 3.D Structured Concept Stub-Note
```yaml
---
title: "Autonomous Concept Title"
description: "Single sentence definition or core mechanism under 25 words."
tags:
  - concept-tag
type:
  - concept
moc:
  - "[[Parent-Topic-Hub]]"
related:
  - "[[Originating-Source-Or-Note]]"
timestamp: "2026-08-24T12:00:00"
uid:
---
```

---

## 4. Legacy Property Migration Map

When upgrading legacy bilingual vault notes to the standard schema:

| Legacy Property | Canonical Field | Format / Transformation |
|---|---|---|
| `Zusammenfassung` | `description` | 1 sentence, max 25 words |
| `Autor` | `related` | Person wikilink `- "[[Author Name]]"` |
| `Jahr` | `timestamp` | Full ISO datetime `"YYYY-MM-DDT00:00:00"` |
| `URL` / `Quellen` | `resource` | Single source binding (URL, relative attachment path, or wikilink) |
| `Themen` / `Konzepte` | `moc` | List of topic/concept wikilinks |
| `Kategorie` | `type` (1st) | `- source`, `- note`, `- zettel`, `- moc` |
| `Typ` | `type` (2nd) | Optional content subtype |
| `Permanent` / `ISBN` | *Removed* | Obsolete |

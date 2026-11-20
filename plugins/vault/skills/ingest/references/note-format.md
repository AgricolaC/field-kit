# Transcript Note Format & Judgment Fields

Frontmatter conventions, `^block-N` grammar, and summary structure for source-mirror notes written by `fetch_transcript.py`.

---

## 1. Script Fields vs. Agent Judgment Fields

| Field | Author | Rule |
|---|---|---|
| `title` | script | `Channel-Year_Title-Slug` |
| `resource` | script | Canonical URL (quoted) or local filename |
| `timestamp` | script | Publication date as quoted ISO-8601 |
| `type` | script | `- source` then `- Transcript` |
| `description` | **agent** | 1 sentence, max 25 words, source language |
| `tags` | **agent** | 3–5 lowercase hyphenated tags; keep `- transcript` |
| `moc` | **agent** | 2–5 quoted wikilinks to topic/concept hubs only |
| `related` | **agent** | Speaker person-note, projects, related sources |
| `uid` | empty | Populated by UID plugin if enabled |

Search existing vault notes via `vault_search` (MCP) before inventing new `moc` or speaker person-notes.

---

## 2. Frontmatter Hygiene

Matches [`templates.md`](templates.md):
1. Double-quote all string values (`\"` for inner quotes).
2. Write `type`, `tags`, `moc`, `related` as multi-line YAML lists with `- ` prefixes.
3. Quote wikilinks inside lists (`- "[[Topic Hub]]"`).
4. Preserve native orthography in non-English sources (e.g., German `ä ö ü ß`, Turkish `ç ğ ı İ ö ş ü`).
5. Avoid em-dashes in generated vault notes; use commas, periods, or standard hyphens.

---

## 3. Block Reference Grammar

The script emits one anchor per paragraph-sized block:
```markdown
**[00:04:12]** the thing about distributed systems is that failure is the default state ^block-7
```
Cite it in the summary or derived notes as:
```markdown
Failure is the default state, not the exception [[Lab-2026_Consensus#^block-7|↗]].
```
Never invent an anchor. Only cite `^block-N` IDs that exist verbatim in the generated note.

---

## 4. Summary Structure

Scale the summary to the length of the source:
```markdown
## Summary

### Core Claim
The single load-bearing argument, in one or two sentences [[...#^block-3|↗]].

### Key Points
- Distinct claim with its own citation [[...#^block-12|↗]]
- Counter-argument or caveat raised by the speaker [[...#^block-31|↗]]

### Open Questions
- Questions the source raises without resolving.
```

Rules:
- Every factual claim carries a `^block-N` citation.
- Correct auto-caption mishearings in the summary and note low confidence when needed; never edit the transcript body.
- Match the source language and attribute speakers when unambiguous.
- If the operator asked only for the raw transcript, fill the judgment frontmatter fields and skip manufacturing an unrequested summary.

---

## 5. Downstream Compatibility

The resulting note feeds directly into:
- Deep synthesis / Zettels: [`workflow-details.md`](workflow-details.md)
- Meeting summary & action items: [`meeting-summary.md`](meeting-summary.md)
- Folder-level batch integration: [`batch-ingest.md`](batch-ingest.md)

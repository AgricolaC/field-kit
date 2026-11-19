---
name: meeting-summary
description: Generate a compact, single-note meeting transcript summary with block-ID quotes.
disable-model-invocation: true
---


# Meeting Summary Protocol

Generate a structured, compact meeting summary from an active transcript note with exact block-reference citations (`^block-N`), readable in under 1 minute. Adhere strictly to the transcribed statements without external interpretations or embellishments.

---

## 1. Core Focus & Structure

Structure the summary by topic/agenda item:

- **Key Objectives & Core Findings**: State central decisions, outcomes, or takeaways in 15 seconds of reading time.
- **Discussion Points & Perspectives**: Capture distinct viewpoints, arguments, and counter-arguments.
- **Action Items / Todos**: Concrete `- [ ]` tasks with designated assignees and deadlines.
- **Contextual Relevance**: Short explanation of why the discussion point matters.

---

## 2. Style & Formatting Standards

- **Tone**: Clear, professional, executive tone for fast recall.
- **Sentences**: Short main clauses, active verbs, zero filler words.
- **Emphasis**: Highlight key statements and decisions in **bold**.
- **Scannability**: Use `##` and `###` headers with empty lines separating paragraphs.
- **Attribution**: Assign statements to speakers whenever unambiguous from transcript.

---

## 3. Frontmatter Template Handling

1. **If the vault includes a meeting summary template note** (check `.obsidian/templates.json` or search the vault's templates folder with the host's file tools):
   - Read it with the host's file tools or `vault_cli.py note read` to extract the YAML frontmatter block.
   - Populate: `description`, `timestamp`, `related`, `moc`, `concepts`, `project`, `tags`.

2. **Otherwise**, use the default schema:

```yaml
---
title: "Meeting Title"
description: "Single sentence executive summary under 25 words."
timestamp: "YYYY-MM-DD"
related:
  - "[[Person One]]"
  - "[[Person Two]]"
moc:
  - "[[Project Hub]]"
type:
  - meeting
tags:
  - meeting-note
Permanent: false
---
```

If the active note already has frontmatter properties, retain existing populated fields and only fill in missing keys.

---

## 4. Block-Reference Anchor Convention

Every claim or takeaway in the summary must link directly to its citation anchor in the transcript:

### Step 1: Code-Block Preparation
If the transcript is wrapped in backtick code blocks (` ``` `), block references will not resolve. Request user confirmation to unwrap into raw markdown.

### Step 2: Anchor Placement
Append a system-generated `^block-N` anchor at the end of key transcript paragraphs (with a preceding space). **One ID per takeaway block**, not per sentence. Maintain idempotent numbering across re-runs.

### Step 3: Inline Citation Format
Directly after each summary sentence (before the trailing period or with a single space), place the citation link:

- **Same-Note Citation** (summary and transcript in the same note): `[[#^block-N|↗]]`
- **Cross-Note Citation** (summary in separate note): `[[Transcript-Note#^block-N|↗]]`
- **Display Label**: Strictly `↗` (never `[1]` or "Source").

---

## 5. Execution Sequence

1. Read transcript and identify key topics, speakers, and action items.
2. Inject `^block-N` anchors into key transcript paragraphs.
3. Insert the `## Summary` section at the top of the file before the transcript body.

4. Append action items in a `- [ ]` task list at the end of the summary.

---

## 6. Prohibitions

- **No Content Deletion**: Never delete or truncate raw transcript text.
- **No Perplexity Markers**: Never use bracketed numerical markers (`[1]`, `[2]`). Use `[[#^block-N|↗]]`.
- **No Kebab Block IDs**: Never invent semantic `^kebab-id` anchors; use system-generated `^block-N`.
- **No Dangling Summaries**: Never omit block-ref citations from summary takeaways.
- **No Hallucinated Facts**: Never extrapolate beyond verbatim transcript statements.

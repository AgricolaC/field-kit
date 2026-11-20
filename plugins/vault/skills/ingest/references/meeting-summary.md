# Meeting Summary Protocol

Generate a compact, structured meeting summary from a target transcript note with exact block-reference citations (`^block-N`), readable in under 1 minute. Adhere strictly to transcribed statements without external speculation.

---

## 1. Core Structure

Organize the summary by agenda item or topic:
- **Key Objectives & Decisions:** Central decisions, outcomes, or takeaways readable in ~15 seconds.
- **Discussion Points & Perspectives:** Distinct viewpoints, arguments, and counter-arguments.
- **Action Items:** Concrete `- [ ]` tasks with assignees and deadlines when stated.
- **Contextual Relevance:** Brief note on why the decision matters.

---

## 2. Style Standards

- **Tone:** Clear, direct, executive tone for fast recall.
- **Sentences:** Short main clauses, active verbs, zero filler.
- **Emphasis:** Highlight key decisions in **bold**.
- **Scannability:** Use `##` and `###` headings separated by blank lines.
- **Attribution:** Name speakers whenever unambiguous in the transcript.

---

## 3. Frontmatter Handling

If the vault has a meeting note template under `90_Meta/templates/` (e.g. `meeting.md`), follow its frontmatter fields; otherwise use this schema:

```yaml
---
title: "Meeting Title"
description: "Single sentence executive summary under 25 words."
timestamp: "YYYY-MM-DD"
people:
  - "[[Person One]]"
  - "[[Person Two]]"
moc:
  - "[[Project Hub]]"
type:
  - meeting
tags:
  - meeting-note
---
```

Retain any existing populated frontmatter fields on the target transcript note and only fill missing keys.

---

## 4. Block-Reference Anchors

Every claim or decision in the summary must cite its source block in the transcript:

1. **Unwrap Code Fences:** If the raw transcript is wrapped inside fenced code blocks (` ``` `), block references will not resolve in Obsidian. Ask for confirmation before unwrapping to raw markdown.
2. **Place `^block-N` Anchors:** Append a space + `^block-N` at the end of key transcript paragraphs (**one ID per takeaway block**, not per sentence). Preserve existing `^block-N` IDs across re-runs.
3. **Inline Citation Format:** Place the citation immediately after the summary claim:
   - **Same-note citation:** `[[#^block-N|↗]]`
   - **Cross-note citation:** `[[Transcript-Note#^block-N|↗]]`
   - Always use `↗` as the display label (never `[1]` or `"Source"`).

---

## 5. Execution Sequence

1. Read the target transcript note (via `vault_cli.py note read "<path>" --vault "<vault_path>" --json` or direct file read).
2. Identify key topics, speakers, decisions, and action items.
3. Add or verify `^block-N` anchors on the cited transcript paragraphs.
4. Insert `## Summary` above the transcript body (or write a linked summary note if requested) and append `- [ ]` action items.
5. Re-index the vault via `vault_cli.py index --vault "<vault_path>" --json`.

---

## 6. Prohibitions

- **No Transcript Deletion:** Never delete, rewrite, or truncate raw transcript text.
- **No Numeric Footnote Markers:** Use `[[#^block-N|↗]]`, never `[1]` or `[2]`.
- **No Invented Block IDs:** Only cite `^block-N` anchors present in the transcript.
- **No Hallucinated Decisions:** Never extrapolate commitments not stated in the transcript.

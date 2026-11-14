# Note Format & Judgment Fields

> Vendored reference for `media-transcript`. OKF frontmatter rules for transcript sources, block-ref grammar, summary structure, and handoff contracts.

---

## 1. What the Script Writes vs What You Write

The split is deliberate and follows the two-plane rule: mechanical extraction is
deterministic, judgment is yours.

| Field | Author | Rule |
|---|---|---|
| `title` | script | `Channel-Year_Title-Slug`, matching existing source-mirror convention |
| `resource` | script | Canonical URL, quoted. Local files get the filename |
| `timestamp` | script | Publication date as quoted ISO-8601, not extraction date |
| `type` | script | Always `- source` then `- Transcript` |
| `description` | **you** | 1 sentence, max 25 words, source language |
| `tags` | **you** | 3-5 lowercase hyphenated; keep `- transcript`, replace the TODO |
| `moc` | **you** | 2-5 quoted wikilinks to topic/concept hubs only |
| `related` | **you** | Speaker person-note, projects, related sources |
| `uid` | neither | Left empty for the UID plugin to populate |

`moc` accepts only notes of `type: - topic` or `type: - concept`. The speaker belongs in
`related`, never in `moc`. Search the vault for an existing person-note before creating one.

---

## 2. Frontmatter Hygiene

Identical to `vault:ingest-deep`, restated for autonomy:

1. **Every string value is double-quoted.** Escape inner quotes as `\"`.
2. **`type`, `tags`, `moc`, `related` are YAML lists** with `- ` prefixes. Never inline
   arrays like `[source, Transcript]`.
3. **Wikilinks inside lists are quoted**: `- "[[Agentic AI]]"`.
4. **German sources get real umlauts** — `ä ö ü ß`, never `ae/oe/ue/ss`.
5. **Zero em-dashes** anywhere in the note. Use periods, commas, or standard hyphens.

---

## 3. Block Reference Grammar

The script emits one anchor per paragraph-sized block:

```markdown
**[00:04:12]** the thing about distributed systems is that failure is the default state ^block-7
```

Cite it from the summary, or from any derived note, as:

```markdown
Failure is the default state, not the exception [[Lab-2026_Consensus#^block-7|↗]].
```

**Never invent an anchor.** Only cite `^block-N` values that exist in the note the script
wrote. A dangling block ref is worse than an uncited claim: it looks verified.

Block granularity is tunable via `--max-chars` and `--max-seconds`. Defaults (500 chars /
45 s) give paragraph-shaped, individually quotable blocks. Raise them for dense lectures
where a single idea spans minutes; lower them for rapid interview crosstalk.

---

## 4. Summary Structure

Replace the `## Summary` TODO with sections proportional to the source. A 5-minute clip
needs three bullets; a 3-hour lecture needs the full shape:

```markdown
## Summary

### Core Claim
The single load-bearing argument, in one or two sentences [[...#^block-3|↗]].

### Key Points
- Distinct claim with its own citation [[...#^block-12|↗]]
- Counter-argument or caveat the speaker raises [[...#^block-31|↗]]

### Open Questions
- What the source raises but does not resolve.
```

**Rules:**

- Every factual claim carries a block ref. No exceptions.
- Adhere to what was said. No outside interpretation smuggled in as summary.
- Auto-captions mangle proper nouns, acronyms, and numbers. Correct them in the summary
  and flag low confidence explicitly — never edit the transcript body to match.
- Match the source language.
- Attribute statements to speakers wherever the transcript makes it unambiguous.

---

## 5. Handoff Contracts

The note is a valid source-mirror input to the vault's downstream protocols:

| Downstream | What it expects | Already satisfied |
|---|---|---|
| `vault:ingest-deep` | Source-mirror with OKF frontmatter and block anchors | Yes, once judgment fields are filled |
| `vault:meeting-summary` | Transcript note with `^block-N` anchors | Yes, directly |
| `vault:knowledge-batch-ingest` | A folder of notes with consistent frontmatter | Yes, whole `Sources/` folder |

Do not re-implement their protocols here. Extract, fill, summarise, then hand off.

**Transcript-only extraction is a legitimate stop.** If the operator wanted the raw record
and not an interpretation, filling the judgment fields and skipping the summary is a
complete result. Do not manufacture analysis nobody asked for.

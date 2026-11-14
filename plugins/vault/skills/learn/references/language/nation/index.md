---
kind: reference
description: "Empirical vocabulary acquisition, text coverage thresholds, and curriculum design via Paul Nation ('Learning Vocabulary in Another Language'). Explicit-only; invoke with /nation-vocabulary-acquisition <topic>."
provenance:
  mode: research-synthesis
  source: "Learning Vocabulary in Another Language (Nation, 3rd ed. 2022)"
  grounded: false
---

<!--
Mode A (Grounded Ingestion) for five open-access Nation sources -- staged via extract_media.py;
the 8,000-9,000 word-family figure and the four-strands proportions verified verbatim. See sources.md.
Mode B (Research Synthesis) for the remainder: "Learning Vocabulary in Another Language"
(CUP, 2022) is commercial, NOT ingested. The 98%-vs-95% contrast rests on Hu & Nation (2000),
held locally only as an unreadable image scan.
Promoted to plugins/vault/skills/learn/references/language/nation.
-->

# Learning Vocabulary in Another Language

**Author**: I.S.P. Nation (Paul Nation) | **Mode**: Research Synthesis | **Status**: Reference in `vault:learn` (formerly plugins/polyglow)

An empirical, corpus-linguistic reference for vocabulary acquisition, text coverage profiling, learning strategy design, and four-strand curriculum balancing.

---

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Selecting books/articles for unassisted reading | [cheatsheet.md](cheatsheet.md) | The 98% Lexical Threshold: Unassisted reading requires $\ge 98\%$ running word coverage ($\le 1$ unknown in 50 words). |
| Designing a weekly study or acquisition plan | [references/ch02-the-four-strands.md](references/ch02-the-four-strands.md) | The Four Strands: Allocate equal time (25% each) across Input, Output, Deliberate Study, and Fluency. |
| Encountering an unknown word in reading | [patterns.md](patterns.md) | The 5-Step Guessing Protocol: part of speech $	o$ immediate clause $	o$ discourse $	o$ guess $	o$ check. |
| Auditing depth of word mastery beyond translation | [references/ch03-knowing-a-word.md](references/ch03-knowing-a-word.md) | The 9 Dimensions of Word Knowledge: Form (phonology, orthography, parts), Meaning, and Use (collocations, grammar). |
| Deciding which vocabulary tiers to target | [cheatsheet.md](cheatsheet.md) | Zipfian Hierarchy: Top 2,000 words = 80–85% coverage; mid-frequency (3k–9k) = bridge to unadapted native prose. |
| Reading speed stagnation or hesitations | [patterns.md](patterns.md) | The Fluency Development Invariant: Spend 25% of time processing 100% known material at speed (speed reading, 4/3/2). |

---

## Core Mental Models

- **The 98% Lexical Coverage Threshold**: For enjoyable, unassisted reading and incidental vocabulary learning from context, the reader must know at least 98% of the running words (tokens) in the text. At 95% coverage, reading is slow and tiring; below 90%, comprehension collapses into laborious decipherment.
- **The Four Strands Balance**: A well-designed language curriculum must maintain roughly equal balance (25% each) across:
  1. *Meaning-Focused Input* (receptive reading and listening at 98% comprehension).
  2. *Meaning-Focused Output* (productive speaking and writing).
  3. *Language-Focused Learning* (deliberate study of words, flashcards, morphology, phonology).
  4. *Fluency Development* (rapid processing of completely known material).
- **The Three Frequency Tiers**:
  - *High-Frequency (1–2,000 lemmas)*: Core survival vocabulary; provides ~80–85% coverage; warrants intensive deliberate study.
  - *Mid-Frequency (3,000–9,000 lemmas)*: Essential for reading unadapted novels, newspapers, and non-fiction; acquired via extensive reading paired with sentence mining.
  - *Low-Frequency (9,000+ lemmas)*: Domain-specific jargon; learned opportunistically in context.
- **The Dimension Multiplier (Form, Meaning, Use)**: Knowing a word is not a binary toggle. It encompasses 9 distinct facets across receptive and productive dimensions, including phonological recognition, collocations, grammatical constraints, and register.
- **Fluency is a Separate Strand**: Fluency is not merely "knowing more words"; it is the speed and ease with which an acquirer accesses already-known words. It requires dedicated practice with zero new linguistic items.

---

## Supporting Documents

- [cheatsheet.md](cheatsheet.md) — Coverage threshold formulas, Four Strands audit checklist, and 9 Dimensions matrix.
- [patterns.md](patterns.md) — Concrete procedures: 98% Readability Profiling, 5-Step Context Guessing, and Fluency Speed Runs.
- [glossary.md](glossary.md) — Authoritative vocabulary acquisition terminology (Lemma, Token, Word Family, Receptive vs. Productive).
- [references/](references/) — Deep-dives into lexical coverage statistics, the Four Strands, word knowledge taxonomy, and learning strategies.

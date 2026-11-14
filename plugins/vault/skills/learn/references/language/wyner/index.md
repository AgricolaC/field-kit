---
kind: reference
description: "Sentence-mining, Spaced Repetition (SRS), and computer-assisted digital immersion via Gabriel Wyner's Fluent Forever & the Refold Framework. Explicit-only; invoke with /wyner-sentence-mining <topic>."
provenance:
  mode: research-synthesis
  source: "Fluent Forever (Wyner, 2014) / Refold Immersion Framework"
  grounded: false
---

<!--
Synthesized via Mode B (Research Synthesis) from canonical literature: "Fluent Forever: How to Learn Any Language Fast and Never Forget It" by Gabriel Wyner (Harmony Books, 2014) and the Refold Immersion Framework.
No local raw text was staged; claims are verified against canonical formulations but not page-indexed.
Promoted to plugins/vault/skills/learn/references/language/wyner.
-->

# Fluent Forever & Sentence Mining: Digital Immersion

**Authors**: Gabriel Wyner, Refold Framework | **Mode**: Research Synthesis | **Status**: Reference in `vault:learn` (formerly plugins/polyglow)

An operational reference for autodidactic, computer-based language acquisition leveraging spaced repetition systems (SRS), the 1T sentence-mining protocol, phonemic ear training, and digital immersion.

> [!NOTE]
> **Mechanical Flashcard Syntax & Seam Delegation:**
> This skill governs language acquisition strategy and pedagogical selection (1T sentence mining, audio discrimination, monolingual transitions, immersion ratios). All mechanical flashcard syntax, cloze formatting, note embedding, and Obsidian SRS scheduling synchronization are strictly delegated to [`vault:learn formulate`](../../../playbooks/formulate.md). Do not invent alternate card syntax here.

---

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Card creation & sentence selection from digital text | [cheatsheet.md](cheatsheet.md) | The 1T Invariant: Mine ONLY sentences with exactly 1 unknown item in 100% understood context. |
| Formatting Anki / SRS cards without English translation | [references/ch02-sentence-mining-srs.md](references/ch02-sentence-mining-srs.md) | No English on the card: use target-language cloze, pictures, or monolingual definitions. |
| Balancing passive reading flow vs. card mining | [patterns.md](patterns.md) | The 70/30 Immersion Ratio: 70% free-flow immersion, 30% intensive sentence-mining. |
| Transitioning from bilingual to monolingual dictionaries | [patterns.md](patterns.md) | The Monolingual Gate: switch when target vocabulary reaches ~2,500–3,000 lemma families. |
| Setting up PC e-reader, browser extensions, and SRS stack | [references/ch04-digital-reading-stack.md](references/ch04-digital-reading-stack.md) | Digital Mining Stack: Configure instant pop-up parsers, audio capture, and single-click SRS exports. |
| Structuring roadmap from total beginner to fluency | [references/ch03-immersion-stages.md](references/ch03-immersion-stages.md) | The 4-Stage Immersion Framework (Orientation, Foundation, Comprehension, Activation). |

---

## Core Mental Models

- **The 1T Invariant (One-Target Rule)**: An SRS card must never test multiple ambiguities simultaneously ($2T, 3T$). Mine only sentences where every word and grammatical construct is transparent *except* for the single target word/phrase ($1T = i+1$).
- **The Non-Translation Invariant**: Never store native-language translations on flashcard fronts. Connecting foreign words to native translations entrenches a translation latency bottleneck. Wire target words directly to sensory concepts, images, and authentic context.
- **Ear Training Before Literacy**: Train phonemic discrimination (minimal pairs) before heavy reading to prevent native phonology from distorting your inner monologue during silent reading.
- **Dual Immersion Engine**:
  - *Free-Flow Immersion*: Reading/listening without pausing or looking up words; maximizes narrative momentum and implicit pattern absorption.
  - *Intensive Immersion*: Deep analytical parsing and selective 1T sentence mining; builds lexical precision.
- **The Spaced Repetition Multiplier**: Expanding interval schedules (1d, 3d, 7d, 16d, 35d...) mathematically optimize review load, achieving 90%+ long-term retention with minimal daily review time (< 20 mins).

---

## Supporting Documents

- [cheatsheet.md](cheatsheet.md) — Card format matrices, 1T audit checklist, frequency milestones, and immersion stage thresholds.
- [patterns.md](patterns.md) — Concrete protocols: 1T Harvesting Loop, Monolingual Dictionary Transition, and SRS Deck Hygiene.
- [glossary.md](glossary.md) — Operational definitions of sentence mining, cloze deletion, minimal pairs, and immersion mechanics.
- [references/](references/) — Deep-dives into phonology, SRS card architecture, the 4 Refold stages, and digital reading toolstacks.

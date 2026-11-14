---
kind: reference
description: "Axiomatic rules, scoring physics, and structural distractor invariants from official ETS GRE Verbal Reasoning specifications and 2026–2027 Information Bulletin. Decodes Text Completion, Sentence Equivalence, and Reading Comprehension under zero-partial-credit constraints. Explicit-only; invoke with /ets-verbal-invariants <measure-or-topic>."
provenance:
  mode: grounded-extraction
  source: "/Users/berkcalisir/Documents/Obsidian Vault/30_Academic Operations/GRE/resources/ets-official-gre-verbal-practice-questions-2014.pdf, gre-info-bulletin.pdf"
  grounded: true
---

<!--
Derived from official ETS GRE Verbal Reasoning Practice Questions (Vol 1, 254 pp) and GRE Information Bulletin 2026–2027 (19 pp).
Active in field-kit under plugins/vault/skills/learn/references/gre/ets-verbal/, explicit-only; backs the GRE Verbal pursuit in 00_Life_Atlas.md.
-->

# Official ETS GRE Verbal Invariants (2026–2027)
**Author**: Educational Testing Service (ETS) | **Mode**: Grounded Extraction | **Status**: Active (explicit-only)

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Text Completion (1-, 2-, or 3-blank) | [cheatsheet.md](cheatsheet.md) | Anchor blank prioritization; zero partial credit across all blanks |
| Sentence Equivalence (6 choices, pick 2) | [cheatsheet.md](cheatsheet.md) | Must produce identical sentence meaning; isolated synonym pair distractor trap |
| Reading Comprehension (Single, Multi, Select) | [cheatsheet.md](cheatsheet.md) | Multi-select allows 1, 2, or 3 correct; zero partial credit; no outside assumptions |
| TC solving algorithm & structural signposts | [patterns.md](patterns.md) | Structural pivot decoding (Contrast vs. Continuation); blank independence |
| SE paired elimination & distractor avoidance | [patterns.md](patterns.md) | 3-step pairing algorithm; context-first candidate screening |
| RC active reading & select-in-passage search | [patterns.md](patterns.md) | Paragraph headline scanning; line-bounded evidence verification |
| 2026–2027 test timing & section adaptivity | [ch01-test-structure-scoring.md](references/ch01-test-structure-scoring.md) | 27 questions in 41 min (S1: 12Q/18m, S2: 15Q/23m); Section-level adaptivity |
| Analytical Writing (Analyze an Issue) | [ch05-analytical-writing.md](references/ch05-analytical-writing.md) | 30-minute Issue task; 6-point holistic rubric; cogent counter-argumentation |

## Core Mental Models

1. **Zero-Partial-Credit Evaluation Physics**:
   In Text Completion (multi-blank), Sentence Equivalence (pick two), and Reading Comprehension (multi-select), ETS awards credit if and only if **100% of the correct options are selected**. Selecting 2 out of 3 correct blanks yields identically **0 points**. Accuracy on high-certainty anchor items takes strict precedence over speed-guessing.
2. **Structural Signposts Over Intuitive "Vibes"**:
   ETS Verbal questions are deterministic logical proofs disguised as literature. Sentences pivot on explicit structural signposts:
   - *Contrast Indicators* (`although`, `however`, `despite`, `nevertheless`, `whereas`) $\to$ Inverts the semantic charge of adjacent clauses.
   - *Continuation Indicators* (`moreover`, `furthermore`, `consequently`, `because`, `thus`) $\to$ Preserves the semantic charge.
3. **Contextual Synonymy vs. Lexical Synonymy**:
   In Sentence Equivalence, ETS intentionally provides distractor options consisting of perfect dictionary synonyms that produce a nonsensical or unsupported sentence in context. Two words are correct only if substituting either word creates sentences that are **logically equivalent in the specific passage context**.

## Supporting Documents

- [cheatsheet.md](cheatsheet.md) — Pacing benchmarks, zero-partial-credit rules, and signpost lookup tables.
- [patterns.md](patterns.md) — Step-by-step algorithms for TC anchor blanks, SE pairing, and RC multi-select.
- [glossary.md](glossary.md) — Formal ETS terminology, distractor classifications, and scoring thresholds.
- [references/](references/) — Chapter-by-chapter deep-dives into ETS official question rationales and rubrics.

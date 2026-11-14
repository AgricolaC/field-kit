---
kind: reference
description: "Direct inductive Italian language acquisition via the Nature Method ('L'Italiano Secondo il Metodo Natura' by Arthur M. Jensen). Explicit-only; invoke with /jensen-italiano-natura <topic>."
provenance:
  mode: grounded-extraction
  source: .scratch/ingest/sources/litaliano-metodo-natura.txt
  staged: .scratch/ingest/litaliano-metodo-natura/staged.md
  grounded: true
---

<!--
Mode A (Grounded Ingestion). Derived from "L'Italiano Secondo il Metodo Natura" by Arthur M. Jensen (The Nature Method Institutes, 1962).
Source text ingested via bin/extract-media -> .scratch/ingest/litaliano-metodo-natura/staged.md
Promoted to plugins/vault/skills/learn/references/language/jensen.
-->

# L'Italiano Secondo il Metodo Natura
**Author**: Arthur M. Jensen | **Mode**: Grounded Extraction | **Status**: Reference in `vault:learn` (formerly plugins/polyglow)

A complete pedagogical and linguistic decision engine for acquiring Italian exclusively through direct textual immersion, context disambiguation, and inductive morphosyntax progression.

---

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Unfamiliar words while reading | [cheatsheet.md](cheatsheet.md) | The 1:25–30 ratio: guess from context; never look up until a word recurs 3+ times. |
| Extracting study cards on PC | [patterns.md](patterns.md) | The 1T Invariant: save sentences with exactly one unknown; zero English translations. |
| Grammatical confusion (aspect, clitics, subjunctive) | [cheatsheet.md](cheatsheet.md) | Grammar as confirmation: observe the pattern first; verify the rule second. |
| Structural terms and milestone mapping | [glossary.md](glossary.md) | Check morphological milestone against the 50-chapter curriculum. |
| Chapter progression & text slices | [references/](references/) | Consult specific 10-chapter module index for vocabulary and syntactic targets. |

---

## Core Mental Models

- **The 1:25–30 Input Invariant**: Exactly one new word is introduced per 25–30 known words (97–98% coverage), ensuring subconscious lexical acquisition without translation.
- **Pure Monolingual Induction**: Zero native-language translation. Grammatical categories (gender, number, tense, mood) are established via minimal structural contrasts (e.g. *bambino* $\to$ *bambini*; *ha dormito* $\to$ *dormiva*).
- **The 5,000-Lemma Horizon**: Systematic progression across 50 chapters covering 90–95% of all vocabulary encountered in standard Italian literature and journalism.
- **The Two-Pass Read**: First pass for forward narrative momentum and hypothesis formation; second pass for targeted phrase harvesting and syntax verification.

---

## Curriculum Map (50 Chapters across 5 Modules)

| Module | Chapters | Scope & Morphosyntactic Milestones | Reference Doc |
|---|---|---|---|
| **01** | Ch 01–10 | Foundational morphosyntax, locatives, gender/number, present indicative, *essere/avere* | [module-01-ch01-10.md](references/module-01-ch01-10.md) |
| **02** | Ch 11–20 | Past aspect emergence (*passato prossimo*), direct clitics (*lo, la, li, le*), reflexives | [module-02-ch11-20.md](references/module-02-ch11-20.md) |
| **03** | Ch 21–30 | Aspectual contrast (*imperfetto* vs. *passato prossimo*), *passato remoto*, double clitics (*glielo*) | [module-03-ch21-30.md](references/module-03-ch21-30.md) |
| **04** | Ch 31–40 | Future (*futuro semplice*), conditional (*presente/passato*), imperative, cultural registers | [module-04-ch31-40.md](references/module-04-ch31-40.md) |
| **05** | Ch 41–50 | Subjunctive moods (*congiuntivo*), hypothetical periods (*se avessi saputo*), literary idioms | [module-05-ch41-50.md](references/module-05-ch41-50.md) |

---

## Supporting Documents
- [cheatsheet.md](cheatsheet.md) — Fast judgment rules, 1:25 ratio thresholds, ambiguity-tolerance rules, and card creation constraints.
- [patterns.md](patterns.md) — Step-by-step procedures: The Inductive Reading Loop, Two-Pass Novel Analysis, and 1T Sentence Mining on PC.
- [glossary.md](glossary.md) — Canonical terminology, verbal paradigms, and grammatical milestone indexes.
- [references/](references/) — 10-chapter module breakdowns detailing lexical milestones and syntactic structures.

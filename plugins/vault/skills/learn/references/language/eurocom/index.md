---
kind: reference
description: "Receptive Romance intercomprehension and instant Italian reading decoding via Horst G. Klein & Tilbert D. Stegmann's Seven Sieves ('EuroComRom'). Explicit-only; invoke with /eurocom-seven-sieves <topic>."
provenance:
  mode: research-synthesis
  source: "EuroComRom – The Seven Sieves (Klein, Stegmann, McCann, 2002)"
  grounded: false
---

<!--
Synthesized via Mode B (Research Synthesis) from canonical literature: "EuroComRom – The Seven Sieves" by Horst G. Klein, Tilbert D. Stegmann, and William J. McCann (Shaker Verlag, 2002).
No local raw text was staged; claims are verified against canonical formulations but not page-indexed.
Promoted to plugins/vault/skills/learn/references/language/eurocom.
-->

# EuroComRom: The Seven Sieves

**Authors**: Horst G. Klein, Tilbert D. Stegmann, William J. McCann | **Mode**: Research Synthesis | **Status**: Reference in `vault:learn` (formerly plugins/polyglow)

An operational intercomprehension engine for instantly decoding written Romance languages (with deep focus on Italian) by leveraging international vocabulary, sound shift regularities, pan-Romance roots, and transparent morphosyntax.

---

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Unfamiliar Italian word blocking sentence meaning | [cheatsheet.md](cheatsheet.md) | Sieve Pipeline: Check Internationalism $	o$ Pan-Romance root $	o$ Sound shift. |
| Consonant clusters like `-tt-`, `pi-`, `chi-`, `gn`, `gl` | [references/sieve03-04-phonology.md](references/sieve03-04-phonology.md) | Sound Correspondences: Reverse Italian assimilation (e.g., `-tt-` $	o$ Latin `-ct-`). |
| Dissecting complex words with prefixes / suffixes | [references/sieve07-eurofixes.md](references/sieve07-eurofixes.md) | Strip Eurofixes: isolate root by peeling *-zione*, *-mente*, *dis-*, *in-*. |
| Parsing clitic clusters (*glielo*, *sene*, *vederlo*) | [references/sieve05-06-morphosyntax.md](references/sieve05-06-morphosyntax.md) | Clitic Invariant: Identify pro-drop subject + verb stem, then resolve clitic referent. |
| Rapidly identifying verb tense without a conjugator | [cheatsheet.md](cheatsheet.md) | Infix Invariants: *-va-* = Imperfect; *-r-* = Future/Conditional; *-to* = Participle. |
| Decoding a full Italian page or newspaper article | [patterns.md](patterns.md) | The 7-Sieve Linear Filtering Loop: achieves 75–85% immediate reading comprehension. |

---

## Core Mental Models

- **The Intercomprehension Principle**: Reading comprehension does not require productive speaking or writing skills. A learner possessing English (rich in Norman-French and Latinate vocabulary) or any Romance language already owns 70–80% of written Italian before formal study.
- **The Seven Sieves Architecture**:
  1. *Sieve 1: International Vocabulary (IV)* — Words common across European languages (*informazione, sistema, democrazia*).
  2. *Sieve 2: Pan-Romance Vocabulary (PV)* — The ~500 common roots shared across the Romance continuum (*mano, fare, tempo, terra*).
  3. *Sieve 3: Sound Correspondences (SC)* — Predictable historical phonological shifts (Latin `pl-` $	o$ Italian `pi-`; Latin `-ct-` $	o$ Italian `-tt-`).
  4. *Sieve 4: Spelling & Pronunciation (SP)* — Orthographic systems across sister languages (Italian `c/ch`, `g/gh`, `gl` [ʎ], `gn` [ɲ]).
  5. *Sieve 5: Pan-Romance Syntactic Structures (PS)* — SVO base, pro-drop, clitic placement, auxiliary selection (*essere/avere*).
  6. *Sieve 6: Morphosyntactic Elements (ME)* — Person/number verb endings, tense infixes (*-va-, -r-*), gender/number agreements.
  7. *Sieve 7: Eurofixes (FX)* — Standard prefixes and suffixes that form nouns, adjectives, and adverbs (*-bile, -zione, -mente*).
- **The Reverse-Phonology Heuristic**: An unfamiliar Italian word can frequently be recognized by converting Italian assimilated clusters back to their ancestral Latin/Anglo-Latin forms (*notte* $	o$ *nocte* $	o$ nocturnal/night; *fatto* $	o$ *facto* $	o$ fact).
- **Affix Stripping**: Strip known Eurofixes to reveal an easily recognizable international root (*in-com-prensi-bile* $	o$ *comprehend*).

---

## Supporting Documents

- [cheatsheet.md](cheatsheet.md) — Fast reference tables for the 7 Sieves, Sound Shift decoders, tense markers, and affixes.
- [patterns.md](patterns.md) — Operational step-by-step procedures: The 7-Sieve Reading Loop, Reverse Cluster Reconstruction, and Clitic Untangling.
- [glossary.md](glossary.md) — Intercomprehension terminology, linguistic sound laws, and philological definitions.
- [references/](references/) — Exhaustive deep-dives into Sieves 1–2 (Vocab), 3–4 (Phonology/Orthography), 5–6 (Morphosyntax), and 7 (Eurofixes).

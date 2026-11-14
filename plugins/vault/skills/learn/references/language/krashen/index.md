---
kind: reference
description: "Second language acquisition via Stephen Krashen's Comprehensible Input Hypothesis & Monitor Model ('Principles and Practice in SLA'). Explicit-only; invoke with /krashen-comprehensible-input <topic>."
provenance:
  mode: grounded-extraction
  source: .scratch/ingest/sources/krashen-principles-and-practice.pdf
  staged: .scratch/ingest/krashen-principles-and-practice/staged.md
  grounded: true
---

<!--
Mode A (Grounded Ingestion). Derived from "Principles and Practice in Second Language Acquisition" by Stephen D. Krashen (Pergamon Press, 1982).
Source text ingested via bin/extract-media -> .scratch/ingest/krashen-principles-and-practice/staged.md
Promoted to plugins/vault/skills/learn/references/language/krashen.
-->

# Principles and Practice in Second Language Acquisition

**Author**: Stephen D. Krashen | **Mode**: Grounded Extraction | **Status**: Reference in `vault:learn` (formerly plugins/polyglow)

An operational reference and architectural framework for adult second language acquisition grounded in comprehensible input, affective filter management, and restricted, optimal monitor use.

---

## Fast Decision Router

| When facing... | Consult | Key Rule / Invariant |
|---|---|---|
| Evaluating text or audio difficulty ($i+1$ vs noise) | [cheatsheet.md](cheatsheet.md) | Comprehension is mandatory: input without understanding is mere acoustic or visual noise. |
| Designing syllabus or curriculum sequence | [references/ch02-optimal-input.md](references/ch02-optimal-input.md) | Reject grammatical sequencing: unsequenced communicative input provides $i+1$ automatically. |
| Deciding when and how to correct learner errors | [references/ch03-role-of-grammar.md](references/ch03-role-of-grammar.md) | The Non-Interface Invariant: error correction only affects learned grammar, never acquired fluency. |
| Calibrating conscious grammar usage (Over/Under/Optimal) | [patterns.md](patterns.md) | The Monitor Triad: use rules only when Time, Focus on Form, and Rule Knowledge coexist. |
| Stalled progress or anxiety in speech/reading | [patterns.md](patterns.md) | Lower the Affective Filter: eliminate forced early output and high-stakes error scrutiny. |
| Auditing pedagogy (TPR, Immersion, Grammar-Translation) | [references/ch04-methods-evaluation.md](references/ch04-methods-evaluation.md) | The Forgetting Principle: input succeeds when learners forget it is in another language. |

---

## Core Mental Models

- **The Non-Interface Invariant**: Conscious learning *does not turn into* subconscious acquisition. Drill and rule memorization do not convert into spontaneous fluency. Fluency originates solely from the acquired system via the Language Acquisition Device (LAD).
- **The Input Hypothesis ($i+1$)**: We acquire language only by understanding messages containing structures slightly beyond our current competence ($i+1$). Comprehension precedes acquisition; speaking is a *result* of acquisition, never its cause.
- **The Monitor Hypothesis**: Explicit grammatical knowledge acts solely as an editor/monitor, altering output before or after utterance. It cannot initiate fluent speech and operates only under 3 strict prerequisites: (1) Time, (2) Focus on form, and (3) Knowing the rule.
- **The Natural Order Hypothesis**: Grammatical structures are acquired in a predictable, developmental sequence regardless of first language or instructional order. Deviations appear only during artificial, heavily monitored discrete-point grammar tests.
- **The Affective Filter**: Attitudinal variables (motivation, self-confidence, anxiety) act as an adjustable mental gate outside the LAD. High anxiety or defensiveness prevents comprehensible input from striking deep into the acquisition device.
- **The Forgetting Principle**: The most potent input is so compelling and personally relevant that the acquirer ceases conscious analysis and forgets the message is encoded in a foreign language.

---

## Supporting Documents

- [cheatsheet.md](cheatsheet.md) — 5 Hypotheses matrix, Monitor activation gates, optimal input requirements, and error correction triage.
- [patterns.md](patterns.md) — Concrete protocols: Comprehensible Input Harvesting, Affective Filter Depression, and Optimal Monitor Calibration.
- [glossary.md](glossary.md) — Canonical SLA terminology and operational definitions.
- [references/](references/) — Deep-dives into hypotheses, input design, grammar role, and comparative methodology audits.

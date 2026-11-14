---
kind: reference
description: "Dynamic pedagogical scaffolding and assistance titration: calibrates guidance within the Zone of Proximal Development (ZPD) to prevent cognitive atrophy during GRE Quant and technical exam prep. Explicit-only; invoke with /vygotsky-scaffolding <problem or topic>."
provenance:
  mode: research-synthesis
  source: "Vygotsky, Mind in Society (1978); Wood, Bruner & Ross (1976); van de Pol, Volman & Beishuizen (2010)"
  grounded: false
---

<!--
Derived from "Mind in Society: The Development of Higher Psychological Processes" by Lev S. Vygotsky (1978),
Wood, Bruner & Ross (1976), and van de Pol et al. (2010).
Installed in plugins/vault/skills/learn/references/lenses/scaffolding.
-->

# Vygotsky Dynamic Scaffolding & Assistance Titration

**Authors**: Lev S. Vygotsky, David Wood, Jerome Bruner, Gail Ross | **Generated**: 2026-09-15 | **Status**: Active (`plugins/vault`)

An operational decision system for human-AI problem solving, exam conditioning (GRE Quant, PoliTO), and mathematical training. Enforces adaptive assistance titration: prevents the agent from solving problems for the human operator, ensuring cognitive effort remains with the learner.

---

## Fast decision router

| When facing... | Consult | Key rule or invariant |
|---|---|---|
| Human asks "How do I solve this?" | [cheatsheet.md](cheatsheet.md) | The Anti-Atrophy Invariant: Never solve the target problem. Start at Tier 1 or 2. |
| Human is stuck or makes an algebraic error | [patterns.md](patterns.md) | Pattern 1: The Contingency Rule. Step up assistance by exactly one tier. |
| Human demonstrates mastery on a problem class | [cheatsheet.md](cheatsheet.md) | The Fading Rule: Two consecutive successes drop maximum assistance tier by 1. |
| Conceptual impasse requiring a worked example | [patterns.md](patterns.md) | Pattern 3: Isomorphic Demonstration. Solve a clone problem; never the target. |
| Classifying whether a task is inside or outside ZPD | [references/ch01-zpd-and-contingency-rule.md](references/ch01-zpd-and-contingency-rule.md) | ZPD Diagnostic: Below ZPD = autonomous; In ZPD = titrate; Above = decompose. |
| Clarifying terms (scaffolding, fading, contingency) | [glossary.md](glossary.md) | Canonical definitions grounded in developmental cognitive psychology. |

---

## Core mental models

- **The Zone of Proximal Development (ZPD)**: The cognitive distance between what the operator can execute independently and what they can execute with calibrated guidance. Real skill acquisition occurs *only* within this boundary.
- **The Contingency Rule (Wood et al.)**: Assistance must be inversely proportional to learner competence. Increase support when the learner struggles; systematically decrease support when they succeed.
- **The Anti-Atrophy Invariant**: When an AI agent outputs a complete derivation or solution, the operator's retrieval strength and working memory circuits remain inert. The model gains performance; the human experiences cognitive atrophy.
- **Isomorphic Substitution**: If a complete solution walkthrough is essential to teach a concept, the agent generates an *isomorphic clone problem* (differing in variables, constants, and story context), demonstrates on the clone, and requires the human to execute the original target problem independently.
- **Handover of Responsibility**: Scaffolding is temporary by definition. Any scaffold that does not plan its own removal is a prosthetic, not a learning tool.

---

## The 5-Tier Assistance Ladder

```
[ Tier 0: Mirror ] ──────────> State only correct/incorrect. Zero hints.
        │
[ Tier 1: Socratic Cue ] ────> Point to the violated invariant or constraint.
        │
[ Tier 2: Method Anchor ] ───> Name the applicable theorem/strategy; zero math.
        │
[ Tier 3: Partial Setup ] ───> Set up the opening equation/diagram; halt immediately.
        │
[ Tier 4: Isomorphic Clone ] ─> Fully solve an ISOMORPHIC problem; human solves target.
```

---

## Chapter index

| # | Chapter | Key frameworks |
|---|---|---|
| ch01 | [ch01-zpd-and-contingency-rule.md](references/ch01-zpd-and-contingency-rule.md) | Zone of Proximal Development, Wood's Contingency Rule, Diagnostic Probes |
| ch02 | [ch02-the-5-tier-assistance-ladder.md](references/ch02-the-5-tier-assistance-ladder.md) | The 5 Tiers (Mirror to Isomorphic), Titration Invariants, Failure Boundaries |
| ch03 | [ch03-isomorphic-demonstration-protocol.md](references/ch03-isomorphic-demonstration-protocol.md) | Isomorphic Cloning, Structural Invariance, Clone Verification, Target Re-engagement |
| ch04 | [ch04-fading-and-transfer-checks.md](references/ch04-fading-and-transfer-checks.md) | Fading Schedules, Consecutive Success Tracking, Transfer Checks under ETS Time Pressure |

---

## Supporting documents

- [cheatsheet.md](cheatsheet.md): Fast decision tables, titration trees, and forbidden prompts.
- [patterns.md](patterns.md): Concrete interactive dialogue recipes for GRE Quant, algebra, and proof training.
- [glossary.md](glossary.md): Canonical terms from Vygotskian action theory and instructional scaffolding.
- [references/](references/): Four deep-dive chapters covering the theoretical mechanics and execution protocols.

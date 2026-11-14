# Atomic Mechanism Card Template

Read this template when emitting cards in Phase 4 of `../../playbooks/decompose.md`.

```markdown
---
type: exam-topic
item: "<ID>"
pursuit: "[[PURSUIT]]"
course: "<Course Name>"
code: "<Course Code>"
topic: "<Mechanism Name>"
module: "<Module Name or Index>"
exam-pillar: "<Pillar 1/2/3/4>"
high-yield-anchor: true | false
permanent-concept: "[[<Concept Name>]]"
status: ready-for-drill
date-created: "YYYY-MM-DD"
---

# [Mechanism Name]

> [!abstract] **Core Mechanism & Exam Profile**
> Concise summary of the mechanism, historical exam frequency, and common pitfalls.

---

## 1. Formal Mathematical Definition & Notation
- State input space $\mathcal{X}$, output space $\mathcal{Y}$, hypothesis class $\mathcal{H}$, and parameters.
- Provide exact indexing and mathematical symbols.

## 2. Conceptual Intuition & Physical Analogy
- Plain-English mechanical explanation of *why* the method works.
- Physical, geometric, or informational analogy.

## 3. Rigorous Backbone (Closed Proof / Derivation / Algorithm)
- Complete step-by-step mathematical proof or derivation.
- **Zero skipped algebra.** Show all cancellations, expectation identities, and limit transitions explicitly.
- If algorithmic, provide structured pseudocode with initialization, update rules, and termination criteria.

## 4. Visual Evidence (Diagrams & Boundary Schemas)
- Spatial intuition figures generated via `visual.md` (`render_3b1b.py` or `theme.py`), embedded via `![[attachments/<image_name>.png]]`.
- Crisp architectural flowcharts or computational graphs using Mermaid.
- Geometric boundary schemas or ASCII coordinate projections.

## 5. Past Exam Drills & Self-Test Interrogation
- Excerpt past exam questions testing this exact mechanism.
- 2–3 unassisted retrieval prompts for blank-sheet reconstruction.
- Each past-exam problem as an engine item:
  <!-- srs-problem-begin: <Course>::<Slot> -->
  **Q:** <the problem as set, with a [[concept]] link>
  **A:** <the worked solution>
  <!-- srs-problem-end -->

---

## Knowledge Graph Connections
- **Permanent Concept:** [[<Concept Name>]]
- **Parent Pursuit:** [[PURSUIT]]
- **Spaced Repetition Telemetry:** `.understory/srs.sqlite`
```

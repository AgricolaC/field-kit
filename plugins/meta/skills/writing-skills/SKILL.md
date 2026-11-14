---
name: writing-skills
description: "Author, ingest, edit, benchmark, or merge agent skills across all 6 source modalities."
---

# Writing Skills (Universal Source-to-Skill Router)

Authoring and maintaining agent skills is Test-Driven Development applied to cognitive and procedural documentation.

Every skill compiles an external source artifact (idea, book, repo, spec, trace, or existing skill) into an invariant-bounded executable module. If you did not observe an agent fail without the skill, you do not know if the skill teaches the right thing.

Folder anatomy, frontmatter, and Topologies A/B/C live in [`references/skill-anatomy.md`](references/skill-anatomy.md).  
Context budgets, progressive disclosure, and routing economics live in [`references/context-economics.md`](references/context-economics.md).  
Scaffolding templates live in [`references/topology-c-templates.md`](references/topology-c-templates.md).

---

## Baseline Failure Gate

Creating or editing a skill requires an observed baseline failure or explicit capability gap first. Test the unassisted model on a pressure scenario: if the base model already succeeds without the skill, do not add the skill. A skill that does not alter agent behavior is dead token weight.

---

## The 5 Universal Invariants

1. **Anti-Excuse:** Zero `| Excuse | Reality |` lecturing tables. Failures are bounded by mechanical scripts (`bin/`), 1–3 line negative invariants, or positive template schemas.
2. **Progressive Disclosure (Topology C Ceiling):** Root `SKILL.md` must be $\le 150$ lines. Sibling references, patterns, cheatsheets, and glossaries carry detailed depths.
3. **Differentiated Eval (Eugene Yan):** Technical skills require automated test fixtures or CLI contracts; process skills require an adversarial trade-off prompt. See [`references/eval-and-benchmarking.md`](references/eval-and-benchmarking.md).
4. **Quarantine by Default:** Newly synthesized literature or experimental skills land in `plugins/shelf/skills/<slug>/` with `disable-model-invocation: true`.
5. **Deterministic Structural Gates:** Validated mechanically by `bin/check-provenance` (YAML provenance, $\le 150$ lines, zero broken links).

---

## Source Modality Router

Match inbound source material to its dedicated reference playbook:

| Modality | Source Material | Target Topology | Reference Playbook |
|---|---|---|---|
| **1. Pure Intent (Void)** | Recurring failure, unhandled bug, or new discipline | Topology B / C | [`references/pipeline-intent.md`](references/pipeline-intent.md) |
| **2. Long-Form Literature** | Book, PDF, EPUB, paper, or monograph | Topology C (Shelf) | [`references/pipeline-literature.md`](references/pipeline-literature.md) |
| **3. External Codebase** | Foreign GitHub repo or standalone tool | Topology A / C | [`references/pipeline-codebase.md`](references/pipeline-codebase.md) |
| **4. Technical Specs & RFCs** | OpenAPI schema, RFC, or W3C standard | Topology C | [`references/pipeline-specs.md`](references/pipeline-specs.md) |
| **5. Session Traces** | Incident post-mortem or divergent transcript | Invariant / Gate | [`references/pipeline-trace.md`](references/pipeline-trace.md) |
| **6. Multi-Skill Merge** | Overlapping skills on shared domain | Consolidated Top C | [`references/pipeline-merge.md`](references/pipeline-merge.md) |

---

## SOTA Lifecycle: RED-GREEN-REFACTOR

### 1. RED (Baseline Failure)
- Author a pressure scenario exposing the defect or trade-off challenge.
- Spawn a fresh subagent with zero skill context. Document choices and failure mode.
- *Gate:* If baseline agent passes natively without guidance, stop. The skill does not earn its context cost.

### 2. GREEN (Minimal Operational Guidance)
- Formulate minimal instructions matching the failure class:
  - Shape error $\to$ Positive schema template.
  - Boundary violation $\to$ 1–3 line negative invariant.
  - Mechanical slip $\to$ Executable CLI validator or script in `bin/` or `scripts/`.
- Re-run scenario with skill active. Confirm compliance.

### 3. REFACTOR (Harness Gating & Tightening)
- Prune conversational fluff, AI tells, and nuance clauses. See [`references/editing-and-refactoring.md`](references/editing-and-refactoring.md).
- Sanitize untrusted data inputs (bidi character stripping, injection defense). See [`references/source-hygiene.md`](references/source-hygiene.md).
- Run repo verification gates:
  ```bash
  bin/check-manifests && bin/check-provenance && bin/check-agent-rules
  ```

---

## Fast Decision Router

| Task / Problem | Action | Reference |
|---|---|---|
| Modifying / compressing an existing skill | Apply baseline test $\to$ unslop $\to$ deepen | [`references/editing-and-refactoring.md`](references/editing-and-refactoring.md) |
| Ingesting a PDF / EPUB with local tools | Run `bin/extract-media` $\to$ REPL slice | [`references/pipeline-literature.md`](references/pipeline-literature.md) |
| Cannibalizing a GitHub repo | Sandbox clone $\to$ de-framework $\to$ test | [`references/pipeline-codebase.md`](references/pipeline-codebase.md) |
| Consolidating overlapping skills | Inventory $\to$ merge Top C $\to$ update links | [`references/pipeline-merge.md`](references/pipeline-merge.md) |
| Running parallel A/B subagent benchmarks | Spawn baseline vs candidate subagents | [`references/eval-and-benchmarking.md`](references/eval-and-benchmarking.md) |
| Sanitizing untrusted inputs / stripping bidi | Apply regex sanitization and delimiters | [`references/source-hygiene.md`](references/source-hygiene.md) |

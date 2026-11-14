---
name: scientific-critical-thinking
description: "Evaluate scientific claims and evidence quality. Use for assessing experimental design validity, identifying biases and confounders, applying evidence grading frameworks (GRADE, Cochrane Risk of Bias), or teaching critical analysis. Best for understanding evidence quality, identifying flaws. For formal peer review writing use peer-review."
disable-model-invocation: true
---

# Scientific Critical Thinking

A systematic protocol for evaluating methodological rigor, inferential validity, and evidence quality in scientific claims.

---

## Field-kit invariants

**1. Retrieval contract before action.** Establish explicit bounds, schemas, and requirements before executing or querying. If a parameter or specification is underspecified, resolve it explicitly rather than assuming plausible defaults.

**2. Provenance output always.** Record complete execution trace, input sources, parameters, version stamps, and dependencies. Output results with auditable provenance metadata.

**3. Fail visible, not plausible.** Never mask errors, empty results, or partial failures with fabricated or plausible approximations. Surface exact failure modes immediately.

**4. No premature numerical certainty.** Never lock in scalar cutoffs, thresholds, window sizes, or decision boundaries in models or hypotheses before inspecting and profiling empirical distributions.

---

## Core Evaluation Protocol

1. **Deconstruct the Claim**: Separate what was observed (empirical data) from what is asserted (interpretation). Distinguish functional relations from uncalibrated scalar thresholds.
2. **Classify Inferential Target**: Identify whether the study is descriptive, associational, predictive, or causal. Verify if identification assumptions hold before accepting causal claims (see [`research:hypothesis-generation`](../hypothesis-generation/SKILL.md) causal linting).
3. **Audit Methodology & Design**:
   - Check control groups, blinding, and randomization.
   - Screen for confounding, selection bias, and immortal time bias.
   - Assess measurement validity and construct operationalization.
4. **Evaluate Statistical Substance**:
   - Verify sample size, power planning, and minimum detectable effects.
   - Screen for multiplicity (p-hacking, uncorrected multiple comparisons).
   - Distinguish statistical significance ($p < 0.05$) from practical effect size.
5. **Grade Evidence Quality**:
   - Apply GRADE criteria (risk of bias, inconsistency, indirectness, imprecision, publication bias).
   - For RCTs, apply Cochrane RoB 2 signalling questions per specific outcome rather than one blanket score.

---

## Reference Frameworks

Consult references when detailed taxonomies or criteria checklists are required:

- [`references/core_capabilities.md`](references/core_capabilities.md) — Core capability areas, questions to ask, and inferential implications.
- [`references/scientific_method.md`](references/scientific_method.md) — Scientific methodology principles, red flags, and open science standards.
- [`references/common_biases.md`](references/common_biases.md) — Taxonomy of experimental, sampling, measurement, and cognitive biases.
- [`references/statistical_pitfalls.md`](references/statistical_pitfalls.md) — Common errors in p-values, multiplicity, sample sizes, and regression.
- [`references/evidence_hierarchy.md`](references/evidence_hierarchy.md) — Traditional study design hierarchy, GRADE system, and synthesis frameworks.
- [`references/logical_fallacies.md`](references/logical_fallacies.md) — Recurrent fallacies in scientific discourse (causation, generalization, authority).
- [`references/experimental_design.md`](references/experimental_design.md) — Experimental design checklist and validity threats.

---

## Vault Integration

Downstream findings, models, literature summaries, and derived principles feed directly into the Obsidian Vault:
- Distill structured findings and methodological insights using [`vault:ingest-deep`](../../../vault/skills/ingest-deep/SKILL.md) into `10_Literature/` or `20_Concepts/`.
- Synthesize permanent conceptual notes and atomic models via [`vault:learn`](../../../vault/skills/learn/SKILL.md) (smart-notes lens).

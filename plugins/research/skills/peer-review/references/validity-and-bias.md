# Validity, Bias, and Evidence Grading

Systematic protocol for evaluating methodological rigor, inferential validity, bias, confounders, and evidence quality in scientific claims (folded from `scientific-critical-thinking`).

## Invariants

1. **No premature numerical certainty.** Never lock in scalar cutoffs, thresholds, window sizes, or decision boundaries in models or hypotheses before inspecting and profiling empirical distributions.
2. **Evidence-bounded verdicts.** Separate observed empirical data from author interpretation and grade claims against explicit criteria rather than impressionistic summaries.

## Core Evaluation Protocol

1. **Deconstruct the Claim**: Separate what was observed (empirical data) from what is asserted (interpretation). Distinguish functional relations from uncalibrated scalar thresholds.
2. **Classify Inferential Target**: Identify whether the study is descriptive, associational, predictive, or causal. Verify identification assumptions (exchangeability, positivity, consistency, no unmeasured confounding) before accepting causal claims.
3. **Audit Methodology & Design**:
   - Check control groups, blinding, allocation concealment, and randomization at the true unit of assignment.
   - Screen for confounding, selection bias, attrition bias, measurement bias, and immortal time bias.
   - Assess measurement validity and construct operationalization.
4. **Evaluate Statistical Substance**:
   - Verify sample size, prospective power planning, and minimum detectable effect sizes.
   - Screen for multiplicity (p-hacking, HARKing, uncorrected multiple comparisons, subgroup dredging).
   - Distinguish statistical significance ($p < 0.05$) from practical effect size and confidence interval width.
5. **Grade Evidence Quality**:
   - Apply GRADE criteria (risk of bias, inconsistency, indirectness, imprecision, publication bias).
   - For randomized controlled trials, apply Cochrane RoB 2 signalling questions per outcome rather than a single blanket score.

## Sub-References

- [`critical-thinking/core_capabilities.md`](critical-thinking/core_capabilities.md) — Core evaluation areas, diagnostic questions, and inferential implications.
- [`critical-thinking/scientific_method.md`](critical-thinking/scientific_method.md) — Scientific methodology principles, red flags, and open science standards.
- [`critical-thinking/common_biases.md`](critical-thinking/common_biases.md) — Taxonomy of experimental, sampling, measurement, and cognitive biases.
- [`critical-thinking/statistical_pitfalls.md`](critical-thinking/statistical_pitfalls.md) — Recurrent errors in p-values, multiplicity, sample sizes, and regression.
- [`critical-thinking/evidence_hierarchy.md`](critical-thinking/evidence_hierarchy.md) — Study design hierarchy, GRADE system, and synthesis frameworks.
- [`critical-thinking/logical_fallacies.md`](critical-thinking/logical_fallacies.md) — Recurrent fallacies in scientific discourse (causation, generalization, authority).
- [`critical-thinking/experimental_design.md`](critical-thinking/experimental_design.md) — Experimental design checklist and internal/external validity threats.

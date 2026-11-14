---
name: referee
description: Rigorously critique research papers, proofs, or ML drafts against soundness and baselines.
---

# referee

Adversarially evaluate research papers, proofs, and experimental designs for mathematical soundness, baseline fairness, and reproducibility.

<HARD-GATE name="adversarial-review">
### Earned Verdict Mandate
Never issue a positive review verdict ("proof looks correct", "experiments are solid") without walking derivations and checking baseline configurations. If a claim cannot be verified, state it as **Unverified**, not valid.
</HARD-GATE>

---

## The Three Epistemic Categories

Keep findings strictly partitioned across these three states:

1. **Refuted**: Demonstrably broken step, counterexample, or arithmetic contradiction.
2. **Unverified**: Step not fully worked out or verified due to missing lemmas/intermediate steps.
3. **Underspecified**: Paper lacks necessary definitions, hyperparameters, or data split details.

---

## Review Protocol

### 1. Extract Claims Agenda
Decompose the text into atomic, checkable assertions:
- **Theoretical**: Theorems, lemmas, invariance claims, asymptotic bounds.
- **Empirical**: SOTA gains, ablation necessity, runtime efficiency.
- **Methodological**: Novelty, assumption mildness, data pipeline validity.

### 2. Adversarial Verification Pass
- **Theory**: Re-derive steps; check whether all hypotheses are used; test edge cases with symbolic helpers.
- **Baselines**: Check if standard baselines are tuned with equal compute budget; check for cherry-picked datasets.
- **Ablations**: Ensure every component claimed necessary is tested in isolation with identical seeds.
- **Reproducibility**: Inventory missing hyperparameters, seeds, and hardware specs.

### 3. Steelman Before Critique
Charitably interpret ambiguous formulations as the authors most likely intended. If an objection only holds under an uncharitable reading, classify it as a **Clarity Issue**, not a **Defect**.

---

## Positive Output Contract: Structured Review

```markdown
## Summary of Contributions
[2–3 dense sentences summarizing core claims in your own words]

## Verified Strengths
- [Specific technical strengths with exact section references]

## Adversarial Findings (Ordered by Severity)
- **[FATAL / MAJOR / MINOR]** `[§X.Y / Eq. (Z)]`: **[Refuted | Unverified | Underspecified]**
  - *Evidence*: [Concrete counterexample, missing baseline, or broken proof step]

## Questions for Authors
1. [Sharp, falsifiable question whose answer directly impacts the verdict]

## Reproducibility Audit
- [Missing seeds, splits, hyperparameters, or compute requirements]

## Final Assessment
- **Recommendation**: `[Accept | Weak Accept | Borderline | Weak Reject | Reject]`
- **Confidence**: `[1–5]` (with one-line justification of confidence limits)
```

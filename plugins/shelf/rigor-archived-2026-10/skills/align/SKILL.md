---
name: align
description: Verify or implement code matching a paper, equation, theorem, or pseudocode spec.
---

# align

Make the correspondence between primary source specifications (papers, theorems, pseudocode) and source code fully traceable. Every mathematical operation must either cite its source equation or document a deliberate, justified computational adaptation.

## Directions of Alignment
- **Audit (Code $\rightarrow$ Source)**: Existing code is cross-referenced against equations to detect divergences.
- **Generation (Source $\rightarrow$ Code)**: New code is synthesized step-by-step with explicit citations.

---

## Alignment Protocol

### 1. Extract Citable Source Units
Identify numbered equations, algorithm lines, theorem hypotheses, and dimensional definitions. Capture stated boundary conditions.

### 2. Classify Correspondence Categories

| Category | Definition | Action Required |
|---|---|---|
| **Aligned** | Code faithfully implements the source unit | Cite section and equation |
| **Engineering Adaptation** | Deliberate computational adaptation (log-space, epsilon numerical guard) | Document mathematical justification |
| **Divergence** | Code differs and alters mathematical output without justification | Flag as high-severity defect |
| **Missing** | A source unit has no corresponding implementation | Flag gap in matrix |
| **Unsourced** | Significant code logic mapping to no source unit | Flag unexplained logic |
| **Ambiguous** | Source text is contradictory or underspecified | Present candidate interpretations |

<HARD-GATE name="reconciliation-integrity">
### Fabricated Fidelity Prohibition
Never mark a correspondence as **Aligned** without verifying the exact algebraic transformation. If an equation cannot be reconciled, mark it **Ambiguous** or **Divergence**.
</HARD-GATE>

---

## In-Code Annotation Schema

```python
# Ref: [Paper Name] §3, Eq. (4) — Clipped surrogate policy objective
# Engineering adaptation: ratio clamped to [1-eps, 1+eps] for numerical stability
surrogate = torch.min(ratios * advantages, clamped_ratios * advantages)
```

---

## Positive Output Contract: Reconciliation Matrix

Lead audit responses or close code generation with the Reconciliation Matrix:

| Source Unit | Code Location | Status | Technical Notes |
|---|---|---|---|
| §2, Eq. (1) (Input Embedding) | `models/encoder.py:L34` | **Aligned** | Exact linear projection with layer norm |
| §3, Eq. (4) (Objective Loss) | `losses/surrogate.py:L52` | **Engineering Adaptation** | Log-space stabilization added |
| §4, Alg. 1 Line 7 (Sampling) | `data/sampler.py:L12` | **Divergence** | Sampling without replacement; source specifies with |

---

## Pillar Alignment
- **`formalize`** derives the mathematical specification *before* code is written.
- **`align`** verifies referential fidelity between source equations and implementation.
- **`core:verification-before-completion`** provides empirical terminal proof that the aligned implementation runs and passes tests.


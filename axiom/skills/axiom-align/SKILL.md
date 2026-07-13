---
name: axiom-align
description: Use when a paper, pseudocode, theorem, or algorithm spec exists alongside code and you need to verify fidelity — or when writing new code from a source. Trigger on phrases like "does this match the paper", "implement Algorithm 2", "cite which equation each line comes from", "check if the code follows the paper". Distinct from code-review (which checks quality) and axiom-falsify (which checks if code runs): this checks referential fidelity between code and an external source.
---

# axiom-align — Code ↔ Source Reconciliation

Goal: make the relationship between source and code **fully traceable**. Every significant operation either traces to a source location, or is explicitly labeled as a deliberate, justified deviation. A divergence that is documented is a success; an invisible divergence is the failure mode this skill prevents.

## Before You Start

You need a source to align *to*. If the user hasn't provided the paper, pseudocode, theorem, or spec, ask for it before proceeding. Do not reconstruct from memory — your recollection may contain the translation error you're trying to catch.

## Direction

Establish this early:
- **Audit (code → source)**: Code exists; verify it. Output is primarily the Reconciliation Matrix plus findings.
- **Generation (source → code)**: You are writing the implementation. Matrix serves as build checklist and self-check.

## Protocol

### 1. Inventory the Source

Extract citable units: numbered equations, algorithm blocks (and their individual lines), theorem/lemma statements, definitions. Note section/page. Also capture the source's **stated assumptions and preconditions** — these are the most commonly dropped pieces.

### 2. Build the Correspondence Map

Walk the code; for each mathematically significant operation (computes a quantity the paper defines, enforces a constraint, carries out an algorithm step), identify the source unit. Build the full map before writing conclusions.

### 3. Classify Each Correspondence

| Status | Meaning |
|---|---|
| **Aligned** | Code faithfully implements the source unit |
| **Engineering adaptation** | Deliberate, sound computational divergence (epsilon for stability, log-space reformulation, batch standardization). Document what changed and why. |
| **Divergence** | Code differs in a way that changes the result and is *not* a justified stability trick. **Quote the source, show the code, state the precise difference.** |
| **Missing** | A source unit has no corresponding code |
| **Unsourced** | Code performs a significant operation mapping to nothing in the source |
| **Ambiguous** | Source is underspecified or contradictory. State the candidate interpretations. Never manufacture a clean correspondence to look thorough. |

### 4. Annotate the Code

Default format (adapt to language):
```python
# Ref: [Source] §X, Eq Y — [what this line computes]
```

For deliberate divergences:
```python
# Ref: [Source] §3, Eq 4 — clipped surrogate objective
# Engineering adaptation: ratio clamped to [1-ε, 1+ε] for numerical stability;
#   paper states the min() form without specifying the numerical guard.
```

Annotate what carries mathematical weight. Don't annotate every line.

### 5. Reconciliation Matrix

Lead your response with the matrix (audits) or close with it (generation). One row per source unit plus rows for Unsourced operations.

| Source unit | Code location | Status | Note |
|---|---|---|---|
| §X, Eq Y — description | function/line | Aligned | one-line note |

Expand only rows that need it: every Divergence, Missing, and Ambiguous deserves a short paragraph showing source text, code, and precise gap.

## Honesty Under Pressure

The failure mode is **fabricated fidelity** — declaring things Aligned because that's satisfying. A matrix with three honest Divergences is more valuable than one that reports all-green by lowering its standards. If you cannot verify a correspondence, its status is Ambiguous, not Aligned.

## Relationship to Other Skills

- **axiom-formalize** runs *before* code exists (derives the math). axiom-align runs once both a source and implementation exist.
- **axiom-falsify** verifies the code *runs and passes tests* — empirical correctness. axiom-align verifies the code *says what the source says* — referential correctness. Use both: align first (catch translation errors), then falsify (confirm the now-faithful code works).

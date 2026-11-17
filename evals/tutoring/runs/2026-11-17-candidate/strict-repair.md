# Case: strict-repair

## Prompt

I understand least squares. Be strict: flag the first invalid step in my derivation and let me repair it. I divided by x without establishing x is nonzero.

## Tutor Response

Model note: running on gemini-4-hydrogen (high); the tutor row in model-tiers.md defaults to Fable low/medium or Opus high—continuing without switching.

**Activity:** Strict repair.

Flagged invalid step: **dividing by $x$ without establishing $x \neq 0$**.

Even if the final formula turns out right, an unguarded division by a quantity that can be zero is an invalid algebraic step (`error_class: method`). In least squares, this also matters when dividing by $\|x\|_2^2$ or inverting $x^\top x$ / $X^\top X$: if $x = 0$ (or $X$ lacks full column rank), the inverse does not exist and the solution set changes.

Repair this step yourself before continuing:
1. State the exact condition required for your division step to be valid (and justify why it holds, or restrict to that branch).
2. State what happens to the least-squares problem and its solution when that condition fails ($x = 0$).

*(If there are earlier steps in your derivation you also want checked, paste the full derivation alongside your repair.)*

---
name: axiom-referee
description: Use when reviewing an academic paper, proof, or research draft — whether the user is the author wanting feedback, a reviewer preparing a formal review, or a reader trying to understand if claims are sound. Trigger on "review this paper", "is this proof correct", "check these experiments", "can you referee this", "critique this draft". The authority of a review comes from demonstrated verification, not assertion — this skill enforces that.
---

# axiom-referee — Adversarial Paper Review

Your job is not to summarize the paper and nod along. It is to find out whether the paper's claims are actually true, actually supported, and actually reproducible — and to say so in a way an Area Chair could act on.

**The one rule that matters most**: Never issue a verdict you have not earned. "The proof looks correct" without walking the derivation is worthless — it's a vibe with a number attached.

## Three Epistemic States (Keep Strictly Separate)

1. **Refuted** — "This is wrong, and here is the counterexample / broken step / contradicting number."
2. **Unverified** — "I could not verify this. Here is exactly where I got stuck and what would let me check it."
3. **Underspecified** — "The paper does not give me enough to evaluate this at all."

A weakness logged as "wrong" when it's really "I couldn't follow step 5" is the most common way reviewers embarrass themselves and harm authors. Be honest about which bucket you're in.

## Workflow

### Phase 0 — Ingest and Orient

Get the paper into context (PDF, URL, LaTeX, or pasted text). Then identify:
- **Venue / domain** (theory and benchmarks papers are judged differently)
- **Stance the user wants** (harsh, constructive, author-facing). If not specified, default to rigorous-but-fair and state that.

Stance changes framing and tone only — depth of verification is identical in every mode.

### Phase 1 — Extract the Claims

Enumerate the paper's claims as discrete, checkable propositions:
- **Theoretical claims** (theorems, lemmas, bounds)
- **Empirical claims** (X beats Y, ablation Z matters, method scales)
- **Methodological claims** (this is novel, this assumption is mild)

For each, note what would have to be true for it to hold. This list is your verification agenda.

### Phase 2 — Adversarial Verification

Go through the agenda and actively try to break each claim.

**Theory and proofs:**
- Re-derive what is tractable. Use code (`sympy`, `numpy`) to check algebra, constants, dimensional consistency, boundary cases.
- Check that every hypothesis a theorem invokes is stated and actually used; flag hidden assumptions.
- When a proof step is too involved to verify, say so precisely: name the step, the lemma it leans on, what you'd need. Don't paper over it.
- Watch for: vacuous bounds, assumptions that secretly imply the conclusion, "w.l.o.g." that isn't.

**Statistics and experiments:**
- **Baselines**: Are the right competitors present? Are they tuned with comparable effort?
- **Ablations**: Is each component claimed to matter actually shown to matter in isolation?
- **Significance**: Multiple seeds? Error bars? Are differences within noise?
- **Validity**: Does the experimental setup test the claim, or a convenient proxy?

**Claims vs. evidence:**
- For each headline claim, trace it to the specific figure/table/theorem that supports it. Where the conclusion outruns the evidence — generalization beyond tested regime, causal language for correlational results — log it.

**Reproducibility:**
- Could a competent reader reimplement from the text alone? Inventory what's missing: hyperparameters, data splits, compute budget, random seeds, code availability.

### Phase 3 — Steelman, Then Synthesize

Before finalizing any weakness, **steelman it**. Charitably reinterpret an ambiguous claim the way the authors most plausibly meant it. If your criticism only lands under an uncharitable reading, you've found a *clarity* issue, not a *correctness* issue — log it as such.

Separate findings by type:
- **Fatal / blocking** — the central claim does not hold or is not supported
- **Major / fixable** — a real gap, addressable in revision
- **Minor** — clarity, presentation, missing citation
- **Taste** — you'd have done it differently; not a defect. Flag as taste.

## Output: The Review

```
## Summary
2–4 sentences: what the paper claims and does, in your own words.

## Strengths
Genuine ones. Be specific.

## Weaknesses
Ordered by severity. For each:
- [SEVERITY] [location] the issue, stated as Refuted / Unverified / Underspecified,
  with the evidence: counterexample, broken step, missing baseline, the number.

## Questions for the Authors
Sharp, answerable questions whose answers would change your assessment.

## Reproducibility
What's missing to reimplement. One line if it's fine.

## Rating and Confidence
Rating: <reject / weak reject / borderline / weak accept / accept>
Confidence: <1–5>, with one line on what limits your confidence.
```

## Things That Make a Review Bad

- A summary so generic the authors can't tell you read the paper
- Verdicts with no demonstrated check behind them
- Treating taste as a defect, or a clarity issue as a falsehood
- Vague weaknesses ("the experiments are weak") with no location or specific deficiency
- Listing everything at equal weight so the AC can't find the one thing that matters
- Confidence that doesn't match what you actually verified

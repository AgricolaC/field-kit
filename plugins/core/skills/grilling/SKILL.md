---
name: grilling
description: "When a plan, product idea, or architecture decision needs stress-testing along the decision frontier."
---

# Grilling

Adversarial, structured interview that stress-tests plans, product ideas, and architecture decisions until the frontier is empty and shared understanding is confirmed.

The problem space is a **Design Tree**: every settled decision branches into sub-decisions that depend on it. The **Decision Frontier** is the set of all open decisions whose prerequisites are already settled — only frontier questions belong in the current round.

---

## Modes

Pick one before the first round.

| Mode | Use when |
|------|----------|
| **Product Grill** | The subject is a product idea: exploring whether to build, what to build, and for whom. |
| **Architecture Grill** | The subject is a settled plan or active codebase: choosing implementation trade-offs, codifying decisions. |
| **Full Grill** | Both apply. Product Grill runs to a confirmed audience + falsifiable assumption, then Architecture Grill begins. |

---

## The Grilling Loop

1. Map the initial problem space. Identify root decisions.
2. Compute the frontier: questions whose prerequisites are settled.
3. Research facts via tools and code search before asking. Never put a discoverable fact to the user.
4. Present a question round: numbered, each with a recommendation.
5. Receive decisions. Update the design tree.
6. Frontier empty? No → recompute and return to step 2. Yes → run the mode's completion gate below.

---

## Round Format

```markdown
### Round N

❓ **Q1** — **<Question Title>**: <Context, trade-offs, and choices A/B/C.>

➡️ **Recommendation**: <Explicit choice with one-sentence rationale.>

---

❓ **Q2** — **<Question Title>**: <Context and options.>

➡️ **Recommendation**: <Explicit choice with one-sentence rationale.>
```

---

## Mode Completion Gates

### Product Grill gate

An empty frontier is not enough. The session ends only when both are present:

**1. The riskiest assumption, stated falsifiably.**
The single hypothesis most likely to be false, written as something observable.

- *Weak*: "I assume this will be useful and fast."
- *Falsifiable*: "I assume the plugin API exposes a pre-render hook that fires synchronously."
- *Falsifiable*: "I assume local ONNX embeddings hit sub-20ms query latency on this laptop."

Separate what has been checked from what is merely believed. The believed half is where the assumption lives.

**2. The named audience and its concrete form.**
Who meets this, and the concrete thing they meet: a CLI binary, a dashboard view, a git hook, a figure in a paper, a daily personal workflow. "Developers" is not an audience. "A tool" is not a form.

A riskiest assumption with no cheap test is not finished — hand it to `craft:prototype`, which exists to return GO or KILL on exactly this.

---

### Architecture Grill gate

An empty frontier is not enough. The session ends only when both are written:

**1. ADRs written for every major settled decision.**
Load [`references/adr-template.md`](references/adr-template.md) for the format and file naming convention. Write each record to `docs/adr/NNNN-<slug>.md`. Do this as decisions settle, not in a batch at the end.

**2. Ubiquitous language updated in `CONTEXT.md`.**
Every new concept, entity, or boundary rule that emerged: add it to the project's canonical glossary. Record explicit anti-synonyms. The template in `references/adr-template.md` includes the entry format.

Present a consolidated close: all settled decisions, links to created/updated ADRs, updated terms.

---

### Full Grill gate

Product Grill runs first. When its gate clears (falsifiable assumption confirmed, named audience confirmed), Architecture Grill begins from the same frontier. Architecture Grill gate must also clear before the session ends.

Do not merge the two loops. The product questions and architecture questions compete for the same frontier slots and corrupt each other if interleaved.

---

## Operational Invariants

1. **Never ask speculative downstream questions.** If Q2 depends on the user choosing Option A in Q1, Q2 does not belong in the current round. It enters the frontier only after Q1 resolves.
2. **Never stall on research.** If a fact lookup takes time, ask the independent frontier now and resolve research asynchronously.
3. **Always include a recommendation.** Every question carries a concrete point of view. Open-ended questions without a default are not grilling.
4. **Termination requires a confirmed gate.** Not just an empty frontier. Not just the user saying "okay." The gate items above must be present and the user must confirm alignment.
5. **The Resulting Detector (Annie Duke & Philip Tetlock):** Disentangle decision quality from outcome luck. Never evaluate an architectural choice solely by outcome variance; evaluate whether the decision procedure accounted for discoverable constraints and probabilistic risk at commitment time.
6. **Premortem & Kill Criteria (Annie Duke):** Every high-stakes decision must establish an observable abort threshold before execution begins: *"If X fails or Y constraint emerges, abandon this approach and revert to Z."*
7. **The Mētis Guard (James C. Scott, *Seeing Like a State*):** Never refactor away apparent local code anomalies, idiosyncratic conditionals, or irregular modules without first discovering the tacit real-world edge cases (mētis) that necessitated them. Uniformity for its own sake destroys robust systems.

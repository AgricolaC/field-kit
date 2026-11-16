---
name: grilling
description: "When a plan, product idea, or architecture decision needs stress-testing along the decision frontier."
---

# Grilling

Adversarial, structured interview that stress-tests plans, product ideas, and architecture decisions until the frontier is empty and shared understanding is confirmed.

The problem space is a **Design Tree**: every settled decision branches into sub-decisions that depend on it. The **Decision Frontier** is the set of all open decisions whose prerequisites are already settled. Only frontier questions belong in the current round.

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
4. Present a question round: at most four questions, numbered, each with a recommendation. If the frontier holds more, ask the four that unblock the most.
5. Receive decisions. Update the design tree.
6. Frontier empty? No: recompute and return to step 2. Yes: run the mode's completion gate below.

---

## Round Format

```markdown
### Round N

**Q1. <Question title>.** <Context, trade-offs, and choices A/B/C.>
Recommendation: <explicit choice with a one-sentence reason>.

**Q2. <Question title>.** <Context and options.>
Recommendation: <explicit choice with a one-sentence reason>.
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

A riskiest assumption with no cheap test is not finished. Hand it to `craft:prototype`, which returns GO or KILL on exactly this.

---

### Architecture Grill gate

An empty frontier is not enough. The session ends only when the decisions are written down, using `core:domain-modeling`, which owns both formats:

1. **An ADR for each settled decision that is hard to reverse, surprising, or a real trade-off**, in its `ADR-FORMAT.md`, written as decisions settle, not in a batch at the end.
2. **New terms in `CONTEXT.md`**, in its `CONTEXT-FORMAT.md`, with the words to avoid.

When a plan is delegated, a `scribe` worker can draft these from the user's quoted words (`core:delegate`). Present a consolidated close: settled decisions, links to the ADRs, updated terms.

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
5. **Every high-stakes decision gets a kill criterion before work starts:** "If X fails or Y appears, abandon this and revert to Z." Ask for it in the round that settles the decision.

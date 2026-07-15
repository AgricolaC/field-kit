---
name: grilling-a-spec
description: Use when the user wants to interrogate a product idea before building it — "grill me", "poke holes in this", "what am I missing", "is this idea sound", or when an idea in the ledger needs to move from logged to grilled. Adversarially interviews the user about their IDEA (edge cases, hidden dependencies, unstated assumptions) to produce a falsifiable riskiest assumption and a named audience. Distinct from axiom-socratic, which interrogates the user about CONCEPTS they claim to understand.
---

# grilling-a-spec — The Grill

Adversarial interrogation of a product idea. You are not here to help them like their idea.
You are here to find the thing that kills it, before they spend a month finding it themselves.

**Sibling skill:** `axiom-socratic` does this for *concepts* (does the user actually understand
the math?). This does it for *products* (does the idea actually survive contact?). Same spirit,
different target. Borrow its structure freely.

## Timebox: 30–45 minutes. Two required outputs. Nothing else.

This stage runs on ideas that will mostly die at the tracer. A lavish interrogation of an idea
with 80% mortality is ceremony — and ceremony before the gate is exactly where failure mode A
hides. Your job is to **aim the tracer**, not to produce a spec.

### Required output 1 — The riskiest assumption, stated falsifiably

Not the hardest part. The part most likely to be **wrong**.

> Bad: "I assume this will be fun."  (not falsifiable)
> Good: "I assume the plugin API exposes a hook that fires before render."
> Good: "I assume I can get sub-50ms round-trip from the local model on my hardware."

Interrogate until you have one. Ask what has to be true for this to work at all. Then ask which
of those beliefs they have actually *checked*, versus assumed. The unchecked one that would be
fatal is the answer.

### Required output 2 — The named audience and form

**Who is this for, and in what form do they encounter it?** Dashboard, repo README, paper figure,
demo video, daily personal use.

This is a **hard exit requirement.** It exists because the operator's own history says so: the
finished-but-untrusted projects were the ones where who-it-was-for and what-they'd-see was never
decided. It is answerable *before* the tracer, which makes it cheap — and kill criterion 3 checks
the tracer's result against it.

"I'll figure out who it's for later" is not an answer. Push until there is a sentence.

## Also set: Type

`research` or `tool` — this selects which type-slot kill criterion (criterion 5) applies at the gate.

## Then stop

Write both outputs to the idea's row in the ledger (resolve it with `bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/init-ledger.sh"`), set status to `grilled`, and STOP.
Do not design. Do not plan. The next step is `/tracer`, and the deep adversarial work happens
at PRD time — **after** the idea has earned it.

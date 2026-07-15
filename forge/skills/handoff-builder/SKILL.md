---
name: handoff-builder
description: Use when the user wants to hand an idea's bulk stages to the cheap harness — "send this to Antigravity", "let's hand this off", "split this off to Gemini", or "run /handoff for <idea>". Refuses unless the idea's tracer said GO and Scope was set; states plainly when an idea is solo and needs no handoff.
---

# handoff-builder

`<IDEA-ID>` below is the idea ID the user gave you (or the one you resolved from context).
Substitute the real ID literally everywhere `<IDEA-ID>` appears — in the script invocation
below and in every file path later in this skill. There is no automatic substitution here;
unlike a slash command, a skill body has no positional-argument templating.

## Gate check — run this FIRST

Execute the following script, with the real idea ID substituted for `<IDEA-ID>`:
```bash
bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/handoff.sh" <IDEA-ID>
```

Read the exit status:

- **REFUSE** → stop. Report the reason verbatim. Do not write a brief, do not "just sketch one".
- **SOLO** → stop. Say so plainly: this project is small enough that the handoff costs more than
  it saves. Do the research in this session and go to `/prd`. **Do not talk the user into a
  split.** `solo` is the default and the correct answer for most things.
- **SPLIT** → continue below.

## If SPLIT: write the brief

Write a self-contained brief to `docs/handoffs/<IDEA-ID>-research-brief.md` **in the target project**
(not in forge).

**The brief is the entire interface.** Antigravity starts cold — it has none of this
conversation, no ledger, no skills, no `axiom-*`, no gates. Anything you do not put in the brief
does not exist. Write it for a competent stranger, because that is exactly what is reading it.

It must contain, in this order:

1. **The one question this research must answer.** Specific and falsifiable. "Understand the
   codebase" is not a question. "Does the trainer expose a per-step callback we can hook without
   forking it?" is. If you cannot state it in one sentence, the research is not aimed yet and you
   are about to spend a large token budget on a wander.
2. **Where to look** — repo paths, files, docs, URLs. Narrow it. The point of the cheap harness is
   volume, not divination.
3. **What is already known** — the riskiest assumption from the grill, and what the tracer proved.
   This stops it re-deriving what you already paid for.
4. **The exact output path**: `docs/research/<IDEA-ID>-research.md`.
5. **The `forge/templates/research.md` structure, inlined verbatim** — headings and all. Do not
   link to it; Antigravity cannot read this repo.
6. **The acceptance bar, stated as a rule it must follow:**
   > Every finding must cite a `file:line`, a URL, or a symbol. Uncited findings will be
   > rejected. If you could not verify something, put it under Open questions — **do not guess.**
   > Do not leave any `<placeholder>` in the output.

## Then tell the user exactly what to do

1. Open the project in Antigravity.
2. Point Gemini at `docs/handoffs/<IDEA-ID>-research-brief.md` and say: *"Execute this brief."*
3. When it returns, run:

```bash
bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/check-artifact.sh" docs/research/<IDEA-ID>-research.md
```

**That check is not a formality.** The failure you will not notice is not bad research — it is
research-shaped emptiness: the template returned with its placeholders intact, or four lines of
confident nothing. It looks complete when you skim it, and then the PRD gets built on it.
A pleasant-looking artifact is the dangerous one.

If the check REFUSES, send it back to Antigravity with the reason. Do not fix it yourself —
that silently converts a cheap-harness stage into an expensive-harness stage, and you will never
learn that the handoff isn't working.

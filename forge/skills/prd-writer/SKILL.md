---
name: prd-writer
description: Use when the user wants to write the PRD for an idea that has passed its tracer — "write the PRD", "let's spec this out", "run /prd for <idea>". Refuses unless the idea survived a tracer bullet (GO row), has a logged verification plan for an unclosable loop, and — if scoped split — a real research artifact.
---

# prd-writer

`<IDEA-ID>` below is the idea ID the user gave you (or the one you resolved from context).
Substitute the real ID literally where `<IDEA-ID>` appears. There is no automatic
substitution here; unlike a slash command, a skill body has no positional-argument templating.

## Gate check — run this FIRST, before anything else

Execute the following script, with the real idea ID substituted for `<IDEA-ID>`:
```bash
bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/prd-gate.sh" <IDEA-ID> "$PWD"
```

This enforces three things, in order:
1. **The Prime Rule** — no PRD for an idea that hasn't survived a tracer (`go` row).
2. **Criterion 6** — an unclosable loop must have a logged verification plan.
3. **The artifact check** — if the idea is scoped `split`, the cheap harness's research must
   exist and be real, not research-shaped emptiness.

**If the gate printed REFUSE: stop immediately.** Report the reason verbatim and do nothing else.
Do not write a PRD. Do not offer to "just sketch something." Do not suggest a workaround. Do not
patch up a thin research artifact yourself — that converts a cheap-harness stage into an
expensive one and hides that the handoff isn't working.
The gate is the design, not an obstacle to it.

## If the gate passed

Use `superpowers:brainstorming` to produce the PRD for the idea.

This is the first stage where free spending is licensed — the idea has earned it by surviving
the tracer. Run the deep adversarial interrogation here that `/grill` deliberately deferred.

Write the result to the target project's `docs/superpowers/specs/`, not into forge.

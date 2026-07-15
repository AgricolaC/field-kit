---
description: Write the PRD for an idea. REFUSES unless the idea survived a tracer bullet.
allowed-tools: Bash(bash:*), Read, Write, Edit
---

## Gate check — run this FIRST, before anything else

!`bash "${CLAUDE_PLUGIN_ROOT:?forge: set CLAUDE_PLUGIN_ROOT to the plugin dir (Antigravity: export it, see README)}/scripts/prd-gate.sh" "$ARGUMENTS" "$PWD"`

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

Use `superpowers:brainstorming` to produce the PRD for: $ARGUMENTS

This is the first stage where free spending is licensed — the idea has earned it by surviving
the tracer. Run the deep adversarial interrogation here that `/grill` deliberately deferred.

Write the result to the target project's `docs/superpowers/specs/`, not into forge.

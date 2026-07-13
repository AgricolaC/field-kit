---
description: Write the PRD for an idea. REFUSES unless the idea survived a tracer bullet.
allowed-tools: Bash(bash:*), Read, Write, Edit
---

## Gate check — run this FIRST, before anything else

!`bash ~/dev/claude-kit/forge/scripts/gate.sh ~/dev/claude-kit/forge/IDEAS.md "$1"`

**If the gate printed REFUSE: stop immediately.** Report the reason verbatim and do nothing else.
Do not write a PRD. Do not offer to "just sketch something." Do not suggest a workaround.
The gate is the design, not an obstacle to it.

## If the gate passed

Use `superpowers:brainstorming` to produce the PRD for: $ARGUMENTS

This is the first stage where free spending is licensed — the idea has earned it by surviving
the tracer. Run the deep adversarial interrogation here that `/grill` deliberately deferred.

Write the result to the target project's `docs/superpowers/specs/`, not into forge.

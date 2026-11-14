---
name: flow
description: "When starting unshaped work, choosing or changing an approach, or routing a task."
---

# flow

In Codex's source-linked installation, `~/.codex/field-kit.json` records the
absolute field-kit `root`. Resolve field-kit commands beginning with `plugins/`
or `bin/` against that root, while keeping the current project's working
directory. Resolve skill-local paths against the loaded `SKILL.md` folder,
following its symlink. Source-linked skills do not set `CLAUDE_PLUGIN_ROOT`.

Flow chooses the next useful action and resources for the user's current task.
It can use field-kit skills, host capabilities, both, or direct work. Read
[`references/harness-invariants.md`](references/harness-invariants.md) when a
tool or instruction boundary affects the route. Domain routes are in the
optional [`references/routing-guide.md`](references/routing-guide.md).

## Discover available capabilities

Use the host's exposed catalog and field-kit's inventory as complementary
sources. Inventory reports field-kit's installed set; it does not prove that a
capability is available at runtime. Do not claim an unverified capability is
usable. Refresh discovery when configuration changes, coverage appears
incomplete, or a needed capability is missing. Reuse discovery already done in
this session when it is still current.

For Claude, run the plugin-relative commands below. In Codex source-linked
sessions, resolve `scripts/inventory` relative to this `SKILL.md` and run its
absolute path with the project as the working directory.

```bash
plugins/core/skills/flow/scripts/inventory                 # plugins, enabled state, skill names
plugins/core/skills/flow/scripts/inventory --full          # every skill with its description
plugins/core/skills/flow/scripts/inventory --plugin NAME   # one plugin in full
plugins/core/skills/flow/scripts/inventory --cost          # source-text estimates
plugins/core/skills/flow/scripts/inventory --harness codex # Codex's linked, enabled skills
```

Read a full description when discovery metadata is truncated or ambiguous.
Treat `off` as installed but unavailable through field-kit's enabled plugin
set. Treat `[explicit-only]` as reachable by name, not as an automatic route.
The inventory and host catalog can each be incomplete; state that limit when it
matters.

## Choose and revisit a route

Start from the requested outcome, current uncertainty, relevant local context,
and capabilities that can make a concrete contribution. Select overlapping
host and field-kit capabilities by fit, without an origin preference. A
vocabulary match by itself is not a contribution. Direct reasoning or tools
are appropriate when they can complete the task well. Keep producing,
investigating, learning, and deciding distinguishable; follow the user's
current mode and adapt when it changes.

Combine complementary contributions when the task needs them. Load selected
skill instructions before applying them. Resolve duplicated ordinary steps
into a coherent sequence while preserving a skill's substantive requirements
and all applicable tool prerequisites. Do not load every potentially relevant
reference in advance.

Start personal-context retrieval with the current task and project. Follow a
specific clue to a relevant note, decision, source, or pursuit; do not sweep
unrelated history. Scoped retrieval is not authorization to disclose personal
context to an external service. Apply a preference within its original scope
and reconsider it when it may be stale. A missing context source does not
block work that can proceed honestly without it. Preserve the actual evidence
and method requirements behind labels such as “systematic review.”

Revisit the route when the objective changes, assumptions fail, evidence
conflicts, or consequences increase. Clarify when a consequential choice cannot
be inferred. Routine implementation choices remain with the agent.

Use [phase-boundaries.md](phase-boundaries.md) when work changes phase or
requires a portable handoff. It is guidance for choosing a useful transition,
not a required ceremony.

For more domain routes, see the optional
[`references/routing-guide.md`](references/routing-guide.md). Keep its guidance
scoped to tasks where it contributes.

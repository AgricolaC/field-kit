# 0004 — Action-First Cognitive Ergonomics and Output Formatting

**Status:** Accepted

## Context

LLM coding assistants frequently bury executable actions under conversational preamble ("Great question! Let's think about this..."), narrating recaps, and vague time estimates. For operators managing high cognitive load and working-memory constraints, conversational filler creates initiation friction and obscures the concrete next step.

## Decision Drivers

- Zero cognitive initiation friction: commands, snippets, and paths must precede prose.
- Explicit working-memory anchors across multi-turn tasks.
- Eliminating conversational slop and pleasantries without reducing technical depth.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Embed in `unslop` only)** | Universal prose filter; no new skills added. | Misses session-level persistence and turn-by-turn state restatement. |
| **Option B (Embed in `poteto-mode` only)** | Governs reply formatting during execution. | Only fires during `poteto-mode` playbooks; inactive in discovery/flow. |
| **Option C (Dedicated `core:action-first` only)** | Explicit session-wide toggle. | Fails to benefit general prose and replies by default. |
| **Option D (Hybrid: universal rules in `unslop` + explicit toggle in `core`)** | Universal reduction of conversational padding; dedicated mode for strict cognitive structure. | Two touchpoints to maintain. |

## Decision

**Chosen: Option D** — Cannibalize `ayghri/i-have-adhd` using a hybrid architecture:
1. **Universal Rules in `pstack:unslop`**: Add cognitive formatting rules (action-first layout, list capping to 5 items, matter-of-fact error reporting, and banning conversational pleasantries/recaps).
2. **Dedicated Skill in `plugins/core/skills/action-first/SKILL.md`**: Standalone, explicit-only (`disable-model-invocation: true`) mode that persists across all turns until stopped.
3. **Integration in `core:flow`**: Referenced as a utility on-ramp in Section 4 and as the state-restatement standard during phase boundaries in Section 5.

## Consequences

**Positive:**
- Zero router token overhead (explicit-only skill).
- Faster human execution: immediate copy-pasteable actions on the first line.
- Seamless multi-turn working memory preservation.

**Negative:**
- Users must explicitly invoke `/action-first` for full persistent mode.

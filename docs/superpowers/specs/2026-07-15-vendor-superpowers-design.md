# Design: Vendoring superpowers skills into forge

**Date:** 2026-07-15
**Status:** Review (design)
**Related:** IDEAS.md #18

## 1. Goal

`claude-kit/forge` currently references 5 specific skills from the `superpowers` repository in its workflow (specifically in `/prd-writer` and subsequent handoffs):
- `brainstorming`
- `writing-plans`
- `executing-plans`
- `subagent-driven-development`
- `using-git-worktrees`

Currently, if the user lacks the `superpowers` plugin, the tools degrade gracefully to the base LLM prompt. However, as proven by Tracer #18, the upstream skills provide rigorous TDD checklists, subagent handoff prompts, and hard user-approval gates that are load-bearing for the forge workflow.

The goal is to make `forge` self-contained and portable out-of-the-box by vendoring a thin copy of these 5 skills.

## 2. Approach

### Location & Naming
The 5 skills will be copied directly into `claude-kit/forge/skills/` using their original names (e.g. `claude-kit/forge/skills/brainstorming/SKILL.md`). 

By retaining their original names:
1. They act as a safe, built-in fallback.
2. If the user later installs the full `superpowers` plugin globally, the names will match and the agent will load them normally without any namespace collision or behavioral regression.

### Scope of Vendoring
This is a **thin vendoring**, not an "improved clone". We will copy the files exactly as they are from the upstream MIT repository. We will not modify the internal instructions, add custom forge logic, or alter the `superpowers:` namespace prefixes in their triggers.

## 3. Verification

- Ensure the 5 skills are correctly placed in `claude-kit/forge/skills/`.
- Ensure they are parsed correctly by the agent upon startup (or when requested).
- Verify that `IDEAS.md` #18 is updated to shipped upon completion.

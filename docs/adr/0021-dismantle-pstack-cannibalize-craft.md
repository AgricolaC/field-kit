# 0021: Dismantle pstack and Cannibalize Core Execution Primitives into craft

**Status:** Accepted  
**Date:** 2026-09-29  
**Decision Drivers:** Attention budget optimization, elimination of host runtime mismatches, enforcement of the `AGENTS.md` anti-lifecycle invariant.

---

## Context

On 2026-09-02, Lauren Tan's (`@poteto`) `pstack` repository was ported from Cursor to Claude Code/field-kit (commit `7a47931`, `PROVENANCE.md`). The import added 43 skill definitions, two subagents (`poteto-agent`, `comment-sicko`), a 600-line orchestration daemon (`scripts/orch/orch.ts`), and 22 task playbooks in `plugins/pstack/skills/poteto-mode/playbooks/`.

A forensic comparative analysis across the five primary operational interfaces between `pstack` and native `field-kit` skills revealed widespread structural failure, runtime crashes, and cognitive drag:

1. **`pstack:interrogate` vs. `craft:code-review`**: `interrogate` relies on a 4-family cross-model panel (`fable`, `sonnet`, `haiku`, `opus`). In single-harness CLI environments (Claude Code or Antigravity), all four reviewers collapse into the same provider family, eliminating the cross-vendor adversarial tension the tool was designed around. Meanwhile, `craft:code-review` provides far greater domain rigor with its 12 Martin Fowler refactoring code smells and strict Two-Axis (Standards + Spec) evaluation.
2. **`pstack:prototype` vs. `craft:prototype`**: `pstack:prototype` is an informal 15-line operational guide. `craft:prototype` is a battle-tested Kent Beck throwaway spike protocol with worktree isolation, a 30–60 minute timebox, dedicated logic (`LOGIC.md`) and UI (`UI.md`) sub-specs, and strict 3-state termination (`GO`, `KILL`, `PARK`).
3. **`pstack:why` vs. `craft:research`**: `craft:research` governs forward-looking primary-source empirical research with strict evidence grading (A–U). `pstack:why` is backward-looking code archaeology that attempts to fan out across seven enterprise MCPs (Datadog, Snowflake, Jira, Confluence, Slack, Sentry, Git). For local personal and open-source repos, 6 of the 7 MCPs return null or throw unconfigured errors, though its Git anchor protocol (`git blame -L`, `git log --follow -p`, `gh pr view`) is high-leverage.
4. **`pstack:architect` vs. `craft:codebase-design`**: `craft:codebase-design` is grounded in John Ousterhout's *A Philosophy of Software Design* and Michael Feathers' *Working Effectively with Legacy Code*, complete with a `DESIGN-IT-TWICE.md` multi-agent interface protocol. `pstack:architect` relies on generic `arena` wrappers, but contains one valuable asset: explicit heuristics for when to scrap a failing design (Phase E).
5. **`pstack:poteto-mode` vs. `core:flow`**: `poteto-mode` is neither invoked autonomously nor executed effectively. Its 22 playbooks are invisible to the top-level router. `core:flow` explicitly tells agents that `poteto-mode` is manual ("invoked by name, not by the router"). Furthermore, five playbooks depend on `scripts/watch-pr` and `scripts/orch`, which use shebang `#!/usr/bin/env bun` and `Bun.spawnSync` when `bun` is not installed on this machine. Three playbooks mandate the Graphite CLI (`gt`), which is also not installed. Finally, `poteto-mode` accretes stateful ledgers (`units.tsv`, locks, wave boundaries) in direct violation of `AGENTS.md` ("Do not build a lifecycle").

---

## Decision

We will completely dismantle `plugins/pstack/`, cannibalize its high-signal primitives into `plugins/craft/`, and rewire `core:flow` to route directly to native execution skills.

### 1. Cannibalize Gems into `plugins/craft/`
- **`unslop`**: Relocate `plugins/pstack/skills/unslop/` to `plugins/craft/skills/unslop/` intact as the canonical text quality filter.
- **`code-review`**: Update `plugins/craft/skills/code-review/SKILL.md` to incorporate an explicit Intent Specification requirement in Phase 1, and add `interrogate`'s Lead Judgment triage taxonomy (`[ACT ON]`, `[CONSIDER]`, `[NOTED]`, `[DISMISSED]` with mandatory dismissal rationales) to **Phase 3 (Implementer/Lead Reception Protocol)**. Phase 2 reviewer subagents retain objective `[BLOCK]` vs `[ADVISE]` evaluation.
- **`codebase-design`**: Update `plugins/craft/skills/codebase-design/SKILL.md` to incorporate `architect`'s Phase E scrap heuristics, translated strictly into Ousterhout/Feathers vocabulary (interface shallowness, seam leakage, repeated workaround shapes).
- **`code-archaeology`**: Extract `pstack:why`'s Step 2 Git anchor protocol (`git blame -L`, `git log --follow -p`, `gh pr view`) and epistemic reporting structure into a lightweight, self-contained `plugins/craft/skills/code-archaeology/SKILL.md` (`disable-model-invocation: true`).
- **`how`**: Retain codebase exploration, call-chain tracing, and architectural placement capability by porting `pstack:how` to `plugins/craft/skills/how/SKILL.md` (`disable-model-invocation: true`).
- **`refactor`**: Author `plugins/craft/skills/refactor/SKILL.md` (`disable-model-invocation: true`) capturing the behavior-preserving refactoring protocol (characterization tests, atomic steps, equivalence proofs) from `poteto-mode/playbooks/refactoring.md`.
- **Native Task Playbooks (Always-On)**:
  - `craft:bug-fix` (always-on): Reproduce on the same surface, trace root cause via why-ladder, write failing test, fix, verify.
  - `craft:feature-work` (always-on): Name data shape, establish contracts, test-first TDD, verify.
- **Engineering Principles Reference**: Distill `poteto-mode`'s top five enduring principles (`fix-root-causes`, `test-behavior-not-implementation`, `model-the-domain`, `boundary-discipline`, `laziness-protocol`) into `plugins/craft/references/principles.md`.
- **PR Authoring Standards**: Author `plugins/craft/references/opening-a-pr.md` containing Conventional Commit standards and the mandatory PR description structure (`## Why`, `## Scope`, `## Tradeoffs`, `## Blast Radius`, `## Verification`).

### 2. Rewire `core:flow` Execution
- In `plugins/core/skills/flow/SKILL.md`, delete the suppression clause in Section 2 ("It is invoked by name (`/pstack:poteto-mode`), not by the router").
- Update Section 2 and Stage 5 (Execution) to route shaped work directly to `craft:bug-fix`, `craft:feature-work`, `craft:refactor`, `craft:tdd`, and `craft:code-review`, providing $\ge 6$ context words per skill to satisfy `bin/check-routable`.
- Update On-ramp #4 to reference `craft:code-archaeology` and `craft:how`.

### 3. Purge `plugins/pstack/` and Deregister
- Deregister `pstack` from `.claude-plugin/marketplace.json`.
- Remove `/Users/berkcalisir/dev/field-kit/plugins/pstack/skills` from `/Users/berkcalisir/.gemini/config/skills.json`.
- Remove `"pstack@field-kit": true` from `/Users/berkcalisir/dev/field-kit/.claude/settings.local.json`.
- Remove `"pstack@field-kit": true` from `/Users/berkcalisir/.claude/settings.json`.
- Delete `plugins/pstack/` entirely (43 skills, `scripts/orch/`, `scripts/watch-pr/`, `agents/poteto-agent.md`, and `pstack-models.md`).
- Clean all stale references to `pstack` in `plugins/core/skills/finishing-a-development-branch/SKILL.md`, `plugins/craft/skills/tdd/SKILL.md`, `plugins/meta/skills/onboard/SKILL.md`, and living project specifications.

---

## Consequences

### Positive
- **Attention Budget Reclaimed:** Removes 996 characters of always-on router descriptions from `pstack` (`how`, `why`, `poteto-mode`, `typescript-best-practices`, `unslop`), while adding only ~145 characters for `craft:bug-fix` and `craft:feature-work`. Net prompt attention reduction: **-851 characters**.
- **Zero Runtime Crashes:** Eliminates broken dependencies on uninstalled binaries (`bun`, `gt`).
- **Autonomous Routing Restored:** Direct, un-prefixed prompts ("fix this bug", "implement this feature") immediately trigger `craft:bug-fix` and `craft:feature-work` without requiring explicit `/flow`.
- **Capability Retained:** Codebase comprehension (`how`), behavior-preserving refactoring (`refactor`), Git archaeology (`code-archaeology`), and PR authoring templates (`opening-a-pr.md`) are preserved without architectural bloat.
- **Invariant Restored:** Conforms strictly to `AGENTS.md` ("Do not build a lifecycle. State is allowed. Drag is not.").

### Negative / Trade-Offs
- The specialized multi-model review panel (`pstack:interrogate`) and automated PR polling daemon (`watch-pr`) are permanently removed. PR management and code reviews rely on standard GitHub CLI (`gh`) and single-harness isolated reviewer subagents.

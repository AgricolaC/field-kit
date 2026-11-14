# 0027 — Backbone Consolidation, Ondrej Retirement, and Universal Harness Gates

**Status:** Accepted

## Context

An adversarial audit across `plugins/core/`, `plugins/craft/`, `plugins/meta/`, `plugins/factory/`, `plugins/ondrej/`, and the repository's verification gates (`bin/check-*`) exposed five structural defects following the initial ADR-0022 and ADR-0025 passes:

1. **Foreign Personal Sediment in `plugins/ondrej/`:** Out of 12 skills in `ondrej`, 9 are trivial prompt wrappers or contain upstream author paths and paid vendor dependencies (`~/Documents/code/workspace/` in `folder-specific-claude-and-agents-md`, `youtube-alpha.com` in `google-safe-browsing`, and paid `$0.70/query` `DeepAPI` calls in `risky-changes`). Only the 9-harness wiring matrix for `deny-dangerous.sh` in `global-agent-guardrails` documents active `field-kit` infrastructure.
2. **Split-Brain Specification and Planning in `plugins/core/`:** `core:brainstorming` instructs agents to write both `docs/specs/YYYY-MM-DD-<topic>-design.md` and `docs/intent/YYYY-MM-DD-<slug>.md` before handing off to `core:writing-plans`, bypassing `core:to-spec` entirely. `core:writing-plans` (165 lines) exceeds the 150-line ceiling, mandates a conversational announcement ceremony, requires full implementation code blocks inside Markdown plans, and hardcodes `core:swarm-orchestrator` regardless of task size. Additionally, `core:using-git-worktrees` (26 lines) and `core:finishing-a-development-branch` (27 lines, failing `bin/check-reachable`) remain as hollow skill wrappers after their logic moved to `bin/worktree-new` and `bin/finish-branch` under ADR-0025.
3. **Passthroughs and Redundancy in `plugins/craft/`:** `craft:feature-work` (38 lines) contains zero independent mechanisms, acting solely as an indirection layer over five other skills while consuming 89 routed characters. `craft:refactor` (57 lines) duplicates `craft:codebase-design` Mode 2 (`DEEPENING.md`). `craft:resolving-merge-conflicts` (67 lines) wraps routine git commands around a 3-line Dual-Intent Audit rule. `craft:reverse-engineer-anything` wraps an uninstalled external MCP server (`rea`) and fails `bin/check-reachable`. `craft:tdd` retains all-caps persuasion lecturing and 374 lines of redundant reference files across 4 documents.
4. **Legacy Contradictions in `plugins/meta/`:** `meta:writing-skills` retains 717 lines of unlinked or redundant files (`references/testing-skills-with-subagents.md` [382L], `examples/CLAUDE_MD_TESTING.md` [190L], `references/cross-client-frontmatter.md` [31L], `references/persuasion-principles.md` [54L], `playbooks/harvesting.md` [60L]) that prescribe rationalization-counter tables banned by ADR-0025. `meta:teach` (HTML course generator) and `meta:triage` (external issue-tracker label state machine) do not belong to `meta`'s skill-and-harness governance scope. Meanwhile, `meta:cannibalize` is a cross-domain mechanism-harvesting capability that warrants Always-On routing across codebases, with `writing-skills/references/pipeline-codebase.md` delegating sandboxed repo extraction to it under a single `.scratch/vendor/<name>` path convention.
5. **Router Exemptions and Verification Gate Contradictions:** Four skills (`factory:compression-stack`, `craft:tdd`, `craft:code-review`, `craft:unslop`) use an inert `router-exempt:` frontmatter key that suppresses `bin/check-routable` without setting `disable-model-invocation: true`. Setup-only skills (`meta:onboard`, `factory:interview`, `factory:compression-stack`) consume global router budget in every session. Finally, `bin/check-provenance` checks link integrity and the 150-line ceiling only on the 19 skills matching `^\*\*Authors?\*\*:`, while `bin/check-reachable` demands active router links for quarantined skills in `plugins/shelf/` and disabled `off` plugins.

## Decision Drivers

- **Backbone clarity:** `core:flow`, `meta:writing-skills`, `core`, and `craft` define how all other work is routed, designed, verified, and authored.
- **Zero-drag attention economics:** Keep active daily skills (`tdd`, `code-review`, `unslop`, `cannibalize`) Always-On while deferring one-time project setup utilities (`onboard`, `interview`, `compression-stack`).
- **Single authoritative mechanism per capability:** Eliminate split-brain spec generation, hollow passthrough skills, and duplicate reference files.
- **Deterministic gate consistency:** Align `bin/check-reachable` and `bin/check-provenance` with `AGENTS.md` shelf quarantine rules and universal link/frontmatter parity.

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| **A: Full Backbone Consolidation & Gate Hardening** | Eliminates `ondrej` (12 skills), prunes 7 redundant/hollow skills across `core`/`craft`/`meta`, deletes 717 lines of legacy `writing-skills` references, preserves Always-On routing for `cannibalize`/`tdd`/`code-review`/`unslop`, and enforces universal link and harness parity in `bin/`. | Requires coordinated updates across `marketplace.json`, `routing-guide.md`, `setup-codex`, and verification scripts. |
| **B: Conservative Patching** | Fixes the 10 `bin/check-reachable` errors by adding router links and keeps existing plugin/skill counts intact. | Preserves split-brain spec workflows, hollow passthroughs, dead reference files, and `ondrej` maintenance drag. |

## Decision

**Chosen: Option A — Full Backbone Consolidation & Gate Hardening.**

1. **Retire `plugins/ondrej/`:** Graft the 9-harness `deny-dangerous.sh` setup and fail-closed table from `global-agent-guardrails` into `plugins/core/hooks/README.md`, then delete `plugins/ondrej/` and remove it from marketplace, Codex setup, and routing manifests.
2. **Consolidate `plugins/core/` (16 → 13 skills):**
   - Delete `core:using-git-worktrees` and `core:finishing-a-development-branch`; inline `bin/worktree-new` and `bin/finish-branch` usage into `core:swarm-orchestrator` and `craft/references/opening-a-pr.md`.
   - Merge `core:to-spec`'s Product PRD and Technical Spec schemas into `core:brainstorming/references/spec-templates.md`, delete standalone `core:to-spec`, remove the duplicate `docs/intent/` artifact block from `core:brainstorming`, and relocate `visual-companion.md` into `core:brainstorming/references/visual-companion.md`.
   - Slim `core:writing-plans` below 100 lines: strip conversational announcement ceremonies, condescending prose, the orphaned `plan-document-reviewer-prompt.md`, mandatory `swarm-orchestrator` lock-in, and full-code-in-markdown requirements while preserving `Write Scope`, `Test Scope`, `Interfaces: Consumes/Produces`, and verification steps.
   - Clean `core:action-first` (replace forbidden-phrase lists with positive layout rules), `core:wayfinder` (escape the placeholder link on line 45), and `core:to-tickets` (inline `references/tracker-config.md` and unify tracker paths).
3. **Cull and Slim `plugins/craft/` (13 → 9 active skills):**
   - Delete `craft:feature-work`.
   - Merge `craft:refactor` into `craft:codebase-design/DEEPENING.md` and delete standalone `craft:refactor`.
   - Fold `craft:resolving-merge-conflicts`'s Dual-Intent Audit (`git log --merge -p`) into `bin/finish-branch` and `core:swarm-orchestrator`, then delete `craft:resolving-merge-conflicts`.
   - Move `craft:reverse-engineer-anything` to `plugins/shelf/skills/reverse-engineer-anything/`.
   - Slim `craft:tdd` (strip all-caps lecturing and Red Flags table; consolidate its 4 reference files into `references/test-discipline.md`), `craft:code-review` (deduplicate Fowler smells in `code-reviewer.md`, strip tone policing), `craft:bug-fix` (purge third-party Lace narrative case studies from `references/`), and `craft:research` (shorten description and move the report template to `references/template.md`).
4. **Tighten `plugins/meta/` and `plugins/factory/`:**
   - Keep `meta:cannibalize` Always-On (routed) as a cross-domain mechanism-harvesting skill using `.scratch/vendor/<name>`; update `writing-skills/references/pipeline-codebase.md` to delegate repository extraction to `meta:cannibalize`.
   - In `meta:writing-skills`, delete `references/testing-skills-with-subagents.md`, `examples/CLAUDE_MD_TESTING.md`, `references/cross-client-frontmatter.md`, `references/persuasion-principles.md`, and `playbooks/harvesting.md` after folding the 3 Cialdini pressure-test vectors into `references/eval-and-benchmarking.md` and the 5 trace friction signals into `references/pipeline-trace.md`; fix `references/skill-anatomy.md` and strip all-caps lecturing in `SKILL.md`.
   - Delete `meta:teach` and `meta:triage`.
   - Set `disable-model-invocation: true` and `agents/openai.yaml` (`allow_implicit_invocation: false`) on one-time setup skills (`meta:onboard`, `factory:compression-stack`) while `factory:interview` remains auto-invocable to preserve the `evals/routing/new-project.md` contract, and keep `craft:tdd`, `craft:code-review`, `craft:unslop`, and `meta:cannibalize` Always-On.
5. **Upgrade Deterministic Gates in `bin/`:**
   - Update `bin/check-reachable` so quarantined skills in `plugins/shelf/` are exempt, disabled `off` plugins verify internal reachability from their own active entrypoints (fixing `studio:prompt-director` to reference all 5 `studio:*` sub-skills), and `vault:relational-mesh` is linked from `flow/references/routing-guide.md`.
   - Expand `bin/check-provenance` / `bin/check-agent-rules` so relative markdown link integrity and Claude↔Codex `disable-model-invocation` / `agents/openai.yaml` parity are verified across **all** skills in the repository.

## Consequences

**Positive:**
- Retires 19 redundant, hollow, or foreign skills across `ondrej`, `core`, `craft`, and `meta`, plus >1,200 lines of obsolete/contradictory reference prose.
- Cuts global Always-On router overhead by ~600 characters while preserving immediate routing for daily craft and cannibalization workflows.
- Resolves all 10 `bin/check-reachable` failures and enforces universal link and cross-harness frontmatter parity in CI.

**Negative:**
- External habits referencing deleted skill names (`core:to-spec`, `craft:feature-work`, `craft:refactor`, `ondrej:*`) must use their consolidated homes (`core:brainstorming`, `craft:codebase-design`, `core:flow`).

**Neutral:**
- Disabled domain plugins (`web`, `mobile`, `seo`, `studio`, `science-*`) remain separate top-level `off` plugins so `meta:onboard` can toggle them per project without enabling `plugins/shelf`.

**Premortem & Kill Criteria:**
- If any existing test in `bin/check-core` (62 tests), `bin/check-vault` (309 tests), `bin/check-evals` (15 routing cases), or `plugins/core/hooks/test-guard.sh` (377 tests) fails after consolidation and cannot be cleanly resolved by updating stale fixtures, abort the offending skill removal and restore from git before committing.

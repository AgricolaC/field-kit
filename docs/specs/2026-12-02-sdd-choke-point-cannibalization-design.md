# SDD Choke-Point Cannibalization Roadmap

> **Status:** Future project blueprint (parked after Full Grill on 2026-12-02). Decisions codified in [ADR-0041](../adr/0041-sdd-choke-point-cannibalization.md). Do not start implementation until explicitly scheduled; Evals ablation and Pruning/Trimming are tracked in separate grills.

**Goal:** Cannibalize the highest-value deterministic spec, planning, brownfield-cache, rollback, and review primitives from 6 upstream SDD repositories into `field-kit` across 4 waves, running automatically at mechanical choke points with zero mandatory lifecycle and minimal context-budget impact.
**Audience & Concrete Form:** Solo macOS operator across Claude Code and Antigravity/T3 Code, using stdlib Python CLIs via `fk-run`, targeted upgrades to existing skills (`core:flow`, `core:writing-plans`, `core:delegate`, `core:to-questionnaire`, `craft:code-review`, `meta:writing-skills`), and zero-noise lifecycle hooks. No external/downstream packaging (`stamp.sh`, `distributions/`) constraint applies.
**Tech stack:** Python 3.11+ stdlib (`re`, `json`, `pathlib`, `shutil`, `subprocess`), Markdown skills, native Git commit trailers, existing `field-kit` verification gates (`bin/check-*`, `bin/fk-eval budget`).

---

## Riskiest Assumption & Cheap Validation Gate

- **Riskiest assumption (falsifiable):** Wiring automatic plan linting, `must_haves` wiring checks, Adaptive Depth, `codekb` caching, and opt-in delta validation into `plan-file`, lifecycle hooks, and `core:flow` will trigger reliably across Claude Code and Antigravity without (a) silent non-triggering when `core:flow` is bypassed, or (b) false-positive blocks or stale `codekb` drift forcing manual overrides.
- **Cheap test before scaling past Wave 1:** Run Wave 1 (`plan-file` lint + `--close` verifier) against a synthetic red-team fixture set (cyclic DAG, overlapping wave scopes, unresolved `[NEEDS CLARIFICATION]`, stubbed file, unwired `key_link`) plus 3 real plans across `field-kit` and `understory`. Pass bar: 100% synthetic defect catch rate, <= 1 false-positive block on real plans, zero silent skips across both harnesses.

---

## Upstream Landscape (7 Repositories Evaluated)

All 7 repositories live purely in the SDD / workflow layer; none carry `field-kit`'s compiled Rust `fk-guard`, kernel Seatbelt `overwrite`, Tier B `fk-box` microVM, or verified zero-bleed Harbor eval engine.

| Repository | Core Lane | Long-Term Durability | What We Take | What We Reject |
|---|---|---|---|---|
| [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) | Brownfield delta specs (`specs/` truth + `changes/` diffs + CLI archive) | **High** (best living-spec artifact model) | `ADDED`/`MODIFIED`/`REMOVED`/`RENAMED` deltas, scenario loss-prevention validator, atomic archive reducer | Node CLI, mandatory `openspec/` folders in non-opted-in repos |
| [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) | Adaptive-depth enterprise SDLC (`codekb`, Bolts, audit trail) | **High** (best lifecycle primitives) | `Minimal`/`Standard`/`Comprehensive` depth rubric, fingerprint-cached `codekb`, `[Answer]:` tag persistence | 33-stage ceremony, `aidlc-state.md`, 9-file LLM dumps, enterprise compliance paperwork |
| [open-gsd/gsd-core](https://github.com/open-gsd/gsd-core) | Anti-context-rot wave execution (`gsd-tools`, `must_haves`, Nyquist) | **Medium** (verifier endures; prose fades) | Goal-backward `must_haves` (`exists -> substantive -> wired`), DAG wave/collision/placeholder lint, warn-only static `Done`-runner pre-flight, targeted `--gaps` closure | `.planning/` 8-file sprawl, XML `<task>` prompts, prompt-heavy verifier/auditor personas, inline auto-fix deviation rules (conflicts with `implementer.md`) |
| [github/spec-kit](https://github.com/github/spec-kit) | Formal greenfield pipeline (`constitution`, `clarify`, `checklist`, `analyze`) | **Medium** (strong gates; weak brownfield) | Bounded `[NEEDS CLARIFICATION]` zero-marker gate, cross-artifact `analyze` consistency check | `.specify/` templates, `.sh`/`.ps1` duplication, `constitution.md` (already covered by `AGENTS.md`/`CONTEXT.md`/ADRs) |
| [obra/superpowers](https://github.com/obra/superpowers) | High-discipline engineering skills ("Iron Laws", rationalization guards) | **Medium** (heavy overlap with `field-kit`) | Two-stage review split (Spec Compliance -> Code Quality), adversarial skill pressure-testing + rationalization tables | Prompt-only TDD/debugging skills already present in `craft:tdd` and `craft:bug-fix` |
| [gemini-cli-extensions/conductor](https://github.com/gemini-cli-extensions/conductor) | Git-anchored feature tracks (`tracks.md`, `conductor-implement`, `revert`) | **Low-Medium** (clean solo plugin) | Logical-unit git revert (by task/phase/plan), tri-state `[ ] -> [~] -> [x]` checkpoint markers | Sequential single-agent runner, `conductor/` directory ceremony |
| [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | Agile roleplay personas, sharded epics, step-file workflows, `TEA` | **Low** (org-chart theater ages poorly) | None in Waves 1-4 (parked: `step-file` progressive loading and `TEA` risk-tiering as optional future ideas) | Named personas, single-model `party-mode` (beaten by `delegate` council), Scrum ceremony |

---

## Global Constraints (When Executing Any Wave)

- Follow `meta:cannibalize` strictly: isolate upstream repos in `.scratch/vendor/<name>` (`git clone --depth 1`), run `meta:plugin-review` where applicable, extract minimal stdlib cores, add `VENDORED` provenance headers, update `NOTICE`, and purge `.scratch/vendor/<name>`.
- Preserve `CONTEXT.md` invariants: no cold-path Python ported into `guards/fk-guard`; no mandatory lifecycle; always-on metadata stays within `evals/context-budget.json` (new auto-invocable skills only if proven high daily value).
- Preserve `rules/global.md`: the agent writes, a human approves; fail visible; workers return evidence and escalate outside write scope.
- Every wave adds offline unit tests (and red-team fixtures for Wave 1 and Wave 3) and passes `bin/check-manifests`, `bin/check-provenance`, `bin/check-notice`, `bin/check-skill-cli`, `bin/check-prose`, and `bin/fk-eval budget`.

---

## Wave 1 (Vector B): Plan Graph Linting & Goal-Backward Wiring Verification

**Upstream sources:** `open-gsd/gsd-core` (`bin/gsd-tools.cjs` verify/graph routines, `must_haves`), `github/spec-kit` (`clarify` `[NEEDS CLARIFICATION]` marker, `analyze` cross-artifact consistency).

**Seam:** Extend `plugins/core/skills/delegate/scripts/plan-file` (plus a sibling Python module `plugins/core/skills/delegate/scripts/plan_verify.py` so `plan-file` stays readable) and update `plugins/core/skills/writing-plans/SKILL.md` + `plugins/core/skills/delegate/SKILL.md`.

### Planned Capabilities
1. **Static plan-graph lint (runs automatically on `plan-file PLAN.md`):**
   - Parse task headings (`### Task N:`), `- **Write scope**:`, `- **Done**:`, and optional `- **Blocked by**:` from Markdown.
   - Compute topological execution waves; fail closed on dependency cycles or same-wave write-scope collisions across roles/tasks.
   - Cross-artifact `analyze` checks: every task belongs to a planned role whose write scope covers the task's write scope; zero placeholder tokens (`TBD`, `TODO`, `FIXME`, `implement later`) in task steps; zero remaining `[NEEDS CLARIFICATION` markers anywhere in the plan or referenced spec.
   - **Warn-only static `Done`-runner pre-flight:** Inspect the leading executable of each task's `Done` command (after stripping env assignments or `cd <dir> &&`) with `shutil.which` / local path check; emit a clear warning if the runner is missing on host (never execute commands during lint; skip file arguments that may not exist pre-TDD).
2. **Goal-backward `must_haves` closeout verifier (runs automatically on `plan-file PLAN.md --close`):**
   - Optional `must_haves` block inside ```` ```json plan ```` (100% backward-compatible with plans omitting it):
     ```json
     "must_haves": {
       "artifacts": ["path/to/new_module.py"],
       "key_links": [
         {"from": "path/to/entrypoint.py", "to": "path/to/new_module.py", "pattern": "from new_module import|new_module\\."}
       ]
     }
     ```
   - Checks three levels deterministically:
     1. **Exists:** Every artifact path exists and is non-empty.
     2. **Substantive:** Newly created artifacts contain no stub markers (`NotImplementedError`, `todo!()`, `unimplemented!()`, bare `pass` / `...` function bodies, `TODO:` placeholders).
     3. **Wired:** Every `key_links` regex/literal matches in the `from` file and the `to` target exists.
   - **Enforcement posture:** Fail closed (exit 1) and print a structured gap list suitable for a targeted fix pass (`--gaps` style). Support `--force-close --reason "<why>"` which logs the bypass + reason to `.sdd/<slug>/board.md` before closing.

### Kill Criterion (Wave 1)
- If automatic stub regexes trigger > 1 false-positive block per 3 real plans (forcing `--force-close` workarounds), strip automatic stub guessing and keep only `exists` + explicit `key_links` + DAG/clarification lint.

---

## Wave 2 (Vector C): Adaptive Depth & Fingerprint-Cached Brownfield `codekb`

**Upstream sources:** `awslabs/aidlc-workflows` (Adaptive Depth rubric, fingerprint-cached brownfield `codekb`).

**Seams:** `plugins/core/skills/flow/SKILL.md` (and `phase-boundaries.md`), `plugins/craft/skills/how/SKILL.md`, and new stdlib script `plugins/craft/skills/how/scripts/codekb` (invoked via `fk-run`).

### Planned Capabilities
1. **Adaptive Depth routing table (in `core:flow`, zero always-on tokens):**
   - Classify work along risk x blast-radius without creating any `aidlc-state.md` file:
     - **Minimal** (local, reversible, single-file or docs): direct execution, no plan, no subagents.
     - **Standard** (multi-file feature or behavior change): `writing-plans` + Wave 1 checks + `delegate` pair.
     - **Comprehensive** (high-risk paths such as `guards/`, auth, payments, migrations, cross-harness contracts, or irreversible ops): `grilling` + `writing-plans` + `delegate` `council` (and `fk-box` if untrusted).
2. **Two-tier out-of-repo `codekb` (`$XDG_CACHE_HOME/field-kit/codekb/<repo_sha16>/`):**
   - **Tier 1 (Build first -- deterministic, zero LLM tokens):** Fast stdlib scanner (< 100 ms) computing a git fingerprint (`HEAD` SHA + top-level tree/manifest hash) and writing `snapshot.json` + compact `tree-map.md` (~50 lines: repo root, languages, manifests like `Cargo.toml`/`pyproject.toml`/`package.json`, entrypoints, test/verify commands). Refreshes automatically when the fingerprint changes; never touches target repo `git status`.
   - **Tier 2 (Optional, only if `craft:how` feels repetitive):** `arch-notes.md` (<= 150 lines) written only when `craft:how` synthesizes architecture, stamped with the `HEAD` SHA at generation time. Reading `codekb` mechanically prepends `[stale: N commits behind HEAD]` whenever `HEAD` has moved.

### Kill Criteria (Wave 2)
- If Tier 2 cached LLM `arch-notes.md` causes even one bad edit from stale claims, delete Tier 2 permanently and keep only Tier 1 (deterministic zero-LLM snapshot).
- If Adaptive Depth over-escalates routine refactors to `Comprehensive` > 20% of the time, downgrade it to explicit user escalation only.

---

## Wave 3 (Vector A): Opt-In Brownfield Delta Specs

**Upstream sources:** `Fission-AI/OpenSpec` (`ADDED`/`MODIFIED`/`REMOVED`/`RENAMED` delta spec schema, loss-prevention validator, archive reducer).

**Seams:** New stdlib script `plugins/core/skills/writing-plans/scripts/delta-spec` (invoked via `fk-run`), auto-triggered inside `plan-file` and `plan-file --close` **only** when `<repo>/docs/specs/` exists (zero footprint in all other repos). Optional deferred skill hub only if the delta workflow outgrows `writing-plans`.

### Planned Capabilities
1. **Canonical & delta layout (opt-in repos only):**
   - Canonical living behavioral specs: `docs/specs/domains/<domain>.md` using exact `### Requirement: <Title>` headings and Gherkin `#### Scenario: <Title>` (`Given`/`When`/`Then`) blocks (leaving `docs/specs/YYYY-MM-DD-*.md` design RFCs untouched).
   - Proposed behavioral edits: `docs/specs/changes/<slug>/<domain>.md` using `## ADDED Requirements`, `## MODIFIED Requirements`, `## REMOVED Requirements` (with `Reason:`/`Migration:`), and `## RENAMED Requirements` (`FROM:` / `TO:`).
2. **Deterministic validator (`delta-spec validate <slug>`):**
   - Enforces requirement/scenario heading schema and exact header matching (whitespace-normalized) against canonical `docs/specs/domains/<domain>.md`.
   - **Loss-prevention guard:** Fails closed if a `MODIFIED` requirement block silently drops any existing `#### Scenario:` heading from canonical truth without an explicit removal note.
3. **Atomic archive reducer (`delta-spec archive <slug>`):**
   - Runs validation first, applies `RENAMED` -> `REMOVED` -> `MODIFIED` -> `ADDED` deterministically into `docs/specs/domains/<domain>.md`, and moves `docs/specs/changes/<slug>/` to `docs/specs/archive/<YYYY-MM-DD>-<slug>/`.
   - Wired automatically into `plan-file PLAN.md --close` whenever `docs/specs/changes/<slug>/` is present.

### Kill Criterion (Wave 3)
- If maintaining `docs/specs/changes/` across 3 real features in `field-kit` or `understory` adds > 10 min/feature of boilerplate or recurring merge conflicts, retire the `changes/` + `archive` reducer and fall back to a lightweight git-diff guard that fails when a `#### Scenario:` heading disappears from `docs/specs/` without an explicit `REMOVED:` note.

---

## Wave 4 (Vector D): Logical-Unit Git Revert & Craft Upgrades

**Upstream sources:** `gemini-cli-extensions/conductor` (`conductor-revert`, tri-state task markers), `obra/superpowers` (two-stage review split, `writing-skills/references/bulletproofing.md`), `awslabs/aidlc-workflows` (`[Answer]:` tag persistence).

**Seams:** New `bin/fk-revert` (stdlib Python) + updates to `plugins/core/skills/writing-plans/SKILL.md`, `plugins/core/agents/implementer.md`, `plugins/craft/skills/code-review/SKILL.md`, `plugins/meta/skills/writing-skills/SKILL.md`, and `plugins/core/skills/to-questionnaire/SKILL.md`.

### Planned Capabilities
1. **Logical-unit git revert (`bin/fk-revert`):**
   - `writing-plans` and `implementer.md` attach native Git trailers (`--trailer "Plan: <slug>"`, `--trailer "Task: <N>"`, optional `--trailer "Phase: <P>"`) to task commits; the coordinator updates tri-state checkboxes (`[ ]` pending, `[~]` in progress, `[x]` done).
   - `bin/fk-revert --plan <slug> [--task N | --phase P] [--base REF] [--dry-run]` queries `git log` trailers (`%(trailers:only=true,unfold=true)`), prints the exact reverse-chronological commit set, runs `git revert --no-commit` (never destructive `reset --hard` by default), and resets only the matching task checkboxes back to `[ ]`.
2. **Two-stage review split (`craft:code-review`):**
   - Stage 1 (*Spec Compliance*): verify every requirement/scenario/plan deliverable is implemented and nothing unrequested was added.
   - Stage 2 (*Code Quality*): evaluated after Stage 1 passes, reviewing architecture, naming, diff bloat, and maintainability.
3. **Adversarial skill pressure-testing (`meta:writing-skills`):**
   - Stress-test behavioral skills against realistic pressure scenarios using frozen Harbor fixtures via `bin/fk-eval ablation` (consistent with ADR-0032/ADR-0036), record observed failure modes, and add concise counter-rules strictly for observed gaps.
4. **Tri-mode `[Answer]:` tag persistence (`core:to-questionnaire`):**
   - Standardize answer stubs with `[Answer]:` markers and CRLF-safe preservation rules so recipients/users can answer interactively, in chat, or by direct Markdown editing without losing filled answers if the file is updated.

### Kill Criterion (Wave 4)
- If agents omit commit trailers > 25% of the time or interleaved commits make task-level `fk-revert` conflict routinely, drop task-level revert and rely on branch/worktree rollback (`bin/finish-branch`).

---

## Staged `CONTEXT.md` Terms (Add Only As Each Wave Ships)

Do not copy these into `CONTEXT.md` until the corresponding wave is implemented and verified:

- **Wave 1 -- `Must-haves contract`**: Optional `must_haves` JSON block (`artifacts`, `key_links`) inside a plan document verified mechanically by `plan-file --close` across three levels (`exists`, `substantive`, `wired`). *Avoid:* Relying on isolated unit tests alone to prove an entrypoint is wired.
- **Wave 2 -- `Adaptive depth`**: Risk x blast-radius routing in `core:flow` (`Minimal`, `Standard`, `Comprehensive`) that scales planning and review rigor without imposing a mandatory lifecycle or state file. *Avoid:* Running full plan/council ceremony on small reversible edits.
- **Wave 2 -- `CodeKB cache`**: Out-of-repo structural snapshot in `$XDG_CACHE_HOME/field-kit/codekb/<repo_sha16>/` keyed to a git tree fingerprint, optionally paired with commit-SHA-stamped `craft:how` notes that flag staleness mechanically. *Avoid:* Checking derived reverse-engineering dumps into target repos or trusting unstamped architecture summaries.
- **Wave 3 -- `Delta spec`**: Opt-in behavioral patch under `docs/specs/changes/<slug>/` (`ADDED`/`MODIFIED`/`REMOVED`/`RENAMED`) validated against canonical `docs/specs/` for scenario loss-prevention before atomic archiving. *Avoid:* Creating `docs/specs/` scaffolding in repos that have not opted in, or silently dropping existing scenarios during edits.
- **Wave 4 -- `Logical revert`**: Rolling back a task, phase, or plan via `bin/fk-revert` using native Git commit trailers (`Plan:`, `Task:`, `Phase:`) instead of hunting raw commit SHAs. *Avoid:* Storing rollback state in `git notes` that disappear on rebase.

---

## Related Separate Tracks (Not In This Roadmap)

1. **Evals Ablation Grill:** Run and record the 6-task vanilla-vs-field-kit Harbor ablation in `evals/tasks/` via `bin/fk-eval` to measure skill ROI.
2. **Pruning & Trimming Grill:** Delete frozen Codex scripts (`bin/setup-codex`, `codex_install.py`, 30-day idle check), evaluate deferring `meta:*` and `factory:interview`, consolidate `bin/check-*` scripts, and decide the fate of `bin/stamp.sh`, `distributions/`, `plugins/shelf`, and `evals/model-trials/`.

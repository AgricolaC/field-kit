# Future Implementation Spec: Plan C (Empirical Pruning Loops)

Status: Deferred future implementation (follows Plan A1 at `0627909` and Plan B at `0af8e2b`).
Prerequisite branch state: `feat/plan-b-sandbox-guards` (or `main` after Plans A1 and B merge).

## Goal

Keep the skill surface lean over time using measured evidence rather than intuition:

1. A zero-token passive usage tracker (`bin/skill-usage`) that identifies skills unused across a real 60-day window.
2. An offline, deterministic, 2-arm replay ablation runner (`evals/replay/`) that tests whether a skill improves outcomes on frozen historical tasks before keeping or expanding it.
3. Preserve `evals/model-trials/` as the complementary in-session canary harness (already isolated in Plan B via `submit`/`grade`, Seatbelt `denyRead`, and `guard-file-ops.sh`).

## Mandatory Governance Prerequisite

Before implementing the 2-arm ablation runner, resolve the explicit policy conflict found during discovery:

- `docs/adr/0032-global-rules-and-delegation-protocol.md` (Decision 7: "No outcome ledger") and `plugins/meta/skills/writing-skills/SKILL.md` (line 8: "do not spawn baseline sub-agents to prove a need") currently forbid baseline ablation experiments.
- Add a focused ADR (`docs/adr/0035-...`) superseding Decision 7 narrowly to permit offline, frozen-fixture, 2-arm replay ablations (while keeping live-session outcome ledgers forbidden), and update `plugins/meta/skills/writing-skills/SKILL.md` to reference that boundary.

## Scope & Deliverables

### 1. Passive 60-Day Decay CLI (`bin/skill-usage`)

Build a standalone Python CLI (`bin/skill-usage`, executable `0755`) with unit tests under `plugins/core/scripts/lib/` (wired into `bin/check-core`).

- **Flags:** `--days 60` (default), `--json`, `--stale-only`, `--min-span-days 45`.
- **Log sources (read-only):**
  - Claude Code: `~/.claude/projects/**/*.jsonl` (`Skill` tool calls and `<command-name>` slash invocations).
  - Antigravity / T3: `~/.t3/userdata/providers/antigravity/**/transcript.jsonl` and `~/.gemini/antigravity/brain/**/transcript.jsonl` (`view_file`, `client_view_file`, `read_file`, shell reads `cat`/`head`/`tail`/`sed`/`less`/`nl`/`bat` of installed `SKILL.md`, and XML-unwrapped `USER_INPUT` `/skill` commands).
  - Optional Codex: `~/.codex/sessions/**/*.jsonl` (`$skill` prompts and reads of installed `SKILL.md`).
- **Strict exclusion:** Ignore reads of repo-local `plugins/*/skills/*/SKILL.md` so editing skills never counts as invoking them.
- **Observed-span guard:** Compute and print the actual log date span (`earliest..latest`). Refuse to flag skills as stale when observed log retention is below `--min-span-days` unless `--force` is passed. This prevents premature pruning from a short log window.
- **Output:** Two ranked lists against the live marketplace inventory:
  1. Always-on skills with 0 invocations in the window (defer or delete candidates).
  2. Deferred skills with 0 invocations in the window (archive/delete candidates).

### 2. Deterministic 2-Arm Replay Ablation Runner (`evals/replay/`)

Build a minimal, reproducible harness under `evals/replay/` that compares Arm A (with candidate skill mounted read-only) vs. Arm B (without candidate skill) on frozen tasks.

- **Fixture manifest schema (`evals/replay/fixtures/<slug>/manifest.json`):**
  - `id`, `repo_url` or local repo pointer, `base_commit`, `prompt_file`, `oracle_cmd` (list of deterministic CLI checks), `arm_a_skills`, `arm_b_skills`, `timeout_seconds`.
- **Seed with 2 clean, repo-local fixtures (zero personal vault data):**
  1. `2026-11-16-trace-store-ledger`: pinned commits `ab89452..6b2c663` and `6b2c663..54c99a7`, 7 deterministic CLI oracles (`bin/check-core`, `test-subagent-gate.sh`, `bin/check-hooks`, `bin/check-prose`, `test_trace_store.py`, `test_trace_ledger.py`), exercises `core:delegate`. Reconstruct a concise task prompt from the git diff and commit messages when freezing the fixture.
  2. `2026-11-17-pr5-review-and-ci-fix`: pin base commit from git log, reconstruct compact prompt, 12 deterministic CLI oracles (`bin/check-agent-rules`, `bin/check-hooks`, `bin/check-evals`, `test-subagent-gate.sh`, `test_check_agent_rules.py`).
  - Optional third later: `2026-11-17-voice-layer` (`bin/check-prose`, `bin/check-vault`). Keep personal Obsidian Vault fixtures (`2026-09-21-primer`) excluded from the public repo unless fully sanitized.
- **Execution boundary:**
  - Check out `base_commit` into an ephemeral temp directory.
  - Run workspace tool execution and oracle grading inside `docker run --rm --network=none` with read-only skill mounts, a writable workspace mount, and zero `~/.ssh`, `~/.config/gh`, `~/.netrc`, or `~/.git-credentials` mounts.
  - LLM API inference runs on the host (or via a single allowed model endpoint) while shell execution and verification run strictly `--network=none` inside the container.
  - Record binary oracle exit code, diff stats, wall-clock seconds, and token/turn counts to an append-only JSONL report.

### 3. Residual Layer 3 Hardening for `evals/model-trials` (Optional Follow-Up)

Plan B closed direct `keys.json` reads, renames, and parent-directory searches. One pre-existing leak remains documented:

- `trials.jsonl` stores `pick` and `outcome` on scored rows, and `trial next` must read `trials.jsonl` to pick least-seen items. An earlier `hit` row therefore reveals that item's key if inspected.
- In Plan C, optionally split `trials.jsonl` into a model-readable `seen.jsonl` (only `item`, `model`, `day`, `kind` for `trial next`) and an operator-only `results.jsonl` (storing `pick`, `outcome`, `submission_id`), and add `results.jsonl` to Seatbelt `denyRead` and `guard-file-ops.sh`.

## Verification Gates

- Unit tests for `bin/skill-usage` (log parsers, repo-edit exclusion, observed-span guard) wired into `bin/check-core`.
- Unit tests for `evals/replay/` manifest validation, fixture checkout, and dry-run scoring wired into CI (without requiring paid API calls in GitHub Actions).
- `bin/check-manifests`, `bin/check-hooks`, `bin/check-evals`, `bin/check-agent-rules --repo-only`, `bin/check-prose` all exit 0.
- Blind adversarial review (recommend cross-family model, e.g., `claude-opus-5-5` `high` or testing `gemini-4-neon` `high` on fixture isolation and span-guard edge cases).

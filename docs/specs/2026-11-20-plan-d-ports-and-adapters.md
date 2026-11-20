# Future Implementation Spec: Plan D (Ports & Adapters Control Plane)

Status: Deferred future implementation (sequenced last, after Plan A1 at `0627909` and Plan B at `0af8e2b`).
Prerequisite branch state: `feat/plan-b-sandbox-guards` (or `main` after Plans A1 and B merge).

## Goal

Eliminate harness-translation prose bloat, retire dead harness shims, and cleanly separate portable delegation policy from native Claude Code and Antigravity hook adapters while fixing all 5 live hook/trace drifts discovered in Plan 0.

## Open User Decision Before Starting

- **Frozen Codex machinery:** Confirm whether to fully delete `bin/setup-codex`, `plugins/core/scripts/lib/codex_install.py` (479 lines), `docs/codex-integration.md`, `test_codex_discovery.py`, `test_codex_install.py`, Codex branches in `marketplace.py`, `bin/check-provenance` Codex checks, and remaining `agents/openai.yaml` files, or leave Codex frozen in place.

## Scope & Deliverables

### 1. Portable Epistemic Core (`rules/global.md` <= 30 lines) & Delete Shims

- `rules/global.md` is currently 26 lines (zero harness tool names).
- `plugins/core/skills/flow/references/harness-invariants.md` (68 lines) contains 17 duplicate lines, 11 shim-index lines, and 4 non-duplicate epistemic rules (instruction hierarchy, installed-vs-runtime capability check, no unauthorized personal-context disclosure, method fidelity).
- Compact existing wording in `rules/global.md` by roughly 4 lines and fold those 4 epistemic rules directly into `rules/global.md` so the single file stays at or below 30 lines (avoiding a second rules file and avoiding extra wiring in `global_install.py` and `bin/check-agent-rules`).
- Delete `plugins/core/skills/flow/references/harness-invariants.md` and update its callers (`plugins/core/skills/flow/SKILL.md` and `plugins/core/skills/delegate/SKILL.md` to point directly to `model-tiers.md`).
- Delete all 5 unused `*-tools.md` translation shims (190 lines total, zero direct callers outside `harness-invariants.md` and `flow/SKILL.md`):
  - `antigravity-tools.md`
  - `codex-tools.md`
  - `gemini-tools.md`
  - `hermes-tools.md`
  - `pi-tools.md`

### 2. Split `subagent_gate.py` into Shared Core + Thin Native Adapters

Refactor `plugins/core/hooks/subagent_gate.py` (now including Plan B's `PostToolUse` active-scopes recording) into a clean ports-and-adapters layout without regressing any of the 92 `test-subagent-gate.sh` cases or 109 `test-write-scope-guard.sh` cases:

- `plugins/core/hooks/plan_core.py` (~300 to 330 lines): `state_dir`, `validate_plan`, `load_plan`, `models_match`, `over_budget`, counts/approvals, active-scope persistence, and shared plan matching.
- `plugins/core/hooks/adapters/claude_gate.py` (~50 lines): parses Claude `tool_name` / `tool_input`, enforces `subagent_type`, emits `hookSpecificOutput` or silent defer.
- `plugins/core/hooks/adapters/antigravity_gate.py` (~120 to 165 lines): parses `toolCall` / `args`, strict unquoting, `t3-code` / `invoke_subagent` / `swarm` dispatch, emits `decision` / `force_ask` and `{}` on `PostToolUse`.
- Keep `plugins/core/hooks/write_scope_guard.py` aligned with `plan_core.py` (sharing `state_dir`, `commondir` parsing helper, and active-scopes schema so there is one source of truth).
- Remove unused legacy branches in `deny-dangerous.sh` (only after auditing against `test-guard.sh` 662 cases).

### 3. Fix All 6 Verified Hook & Trace Drifts

1. **`thought_level` in `requested_effort()` (`subagent_gate.py`):** Antigravity and T3 pass `options: {"thought_level": "high"}` (or `medium`/`xhigh`) instead of `effort`. Support `thought_level` alongside `effort` and `reasoning_effort`.
2. **Flat `invoke_subagent` schema (`subagent_gate.py`):** Support flat `TypeName`/`Role`/`Prompt`/`Model`/`Workspace` fields in addition to the `Subagents` array.
3. **Antigravity/T3 extraction in `trace_store.py`:** Add Antigravity and T3 transcript parsing so `bin/fk-trace` no longer exits `2` (`null_reason`) on Antigravity spawns.
4. **Symmetric `role["agent"]` enforcement:** Enforce `role["agent"]` on T3 `delegate_task.role` and `invoke_subagent.TypeName`, matching Claude Code `subagent_type` enforcement.
5. **Fast shell short-circuit for `call_mcp_tool`:** Keep `call_mcp_tool` in `harness/antigravity/hooks.json` (required by `bin/check-hooks`), and short-circuit non-spawn `call_mcp_tool` calls immediately in `ask-subagent.sh` before spawning Python.
6. **Eliminate raw `"toolCall"` substring detection in `subagent_gate.py:640`:** Carry over Plan B's B5 fix so harness selection relies strictly on the explicit CLI harness arg (`claude` vs. `antigravity`) or parsed `isinstance(data.get("toolCall"), dict)`, never raw stdin substring matching.

### 4. Retire Frozen Codex Machinery (If Approved)

If the user confirms retirement:

- Remove `bin/setup-codex`, `plugins/core/scripts/lib/codex_install.py`, `docs/codex-integration.md`, `test_codex_discovery.py`, `test_codex_install.py`, and remaining `agents/openai.yaml` files.
- Clean Codex branches out of `marketplace.py`, `bin/check-provenance`, and `CONTEXT.md`.

## Verification Gates

- `plugins/core/hooks/test-guard.sh` (662/662)
- `plugins/core/hooks/test-subagent-gate.sh` (92+ cases, plus new tests for `thought_level`, flat `invoke_subagent`, `role["agent"]`, `call_mcp_tool` fast short-circuit, and B5 structured harness detection)
- `plugins/core/hooks/test-write-scope-guard.sh` (109/109)
- `bin/check-hooks`, `bin/check-core`, `bin/check-manifests`, `bin/check-agent-rules --repo-only`, `bin/check-provenance`, `bin/check-evals`, `bin/check-prose`
- `bin/fk-trace` verified against a real Antigravity transcript fixture in `test_trace_store.py`
- Blind adversarial review checking adapter parity, fail-closed behavior, and `rules/global.md` line count (`<= 30`).

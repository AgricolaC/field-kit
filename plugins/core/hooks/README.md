# Agent Hooks & Compiled `fk-guard` Binary

Catastrophic command, file-ops, sub-agent, syntax, doom-loop, and stop-verification guardrails across AI agent harnesses (ADR-0040).
When `bin/fk-guard` is built (`bin/build-fk-guard` from `guards/fk-guard/`), every hook shim in this directory execs the compiled Rust binary (~2 to 7 ms direct). Without `bin/fk-guard` (for example in stamped repos), `deny-dangerous.sh`, `guard-file-ops.sh`, `ask-subagent.sh`, and `syntax-check.sh` fall back to standalone Bash/Python scripts; `Seatbelt overwrite`, `shell_scan`, `egress`, `tool-monitor` (`REP-001`), `stop-check`, and `session-start` require `bin/fk-guard`.

The single denylist of POSIX ERE patterns lives in `dangerous-patterns.txt`. Run `plugins/core/hooks/test-redteam.sh` alongside the four parity suites after any guard edit.

## Pattern Authoring Rules

1. **POSIX ERE (`grep -E`):** Use `[[:space:]]`, never `\s`. Adapters convert `[:space:]` to `\s` for JS/Python multiline matching.
2. **Deterministic Test Verification:** Run `plugins/core/hooks/test-guard.sh` after any pattern edit; it must pass 100%.
3. **Catastrophic Invariant:** Block only irreversible damage (disk wipe, recursive root deletion, credential exfiltration, raw password manager dumping). Allow recoverable actions (`git clean -fdx`, `rm -rf node_modules`).

## Per-Agent Wiring Matrix

| Agent | Config | Event | Blocks via |
|---|---|---|---|
| Claude Code | `~/.claude/settings.json` | `PreToolUse` matcher `Bash` | `deny-dangerous.sh`, exit 2 |
| Codex | `~/.codex/hooks.json` | `PreToolUse` matcher `Bash` | `deny-dangerous.sh`, exit 2 |
| Cursor | `~/.cursor/hooks.json` | `beforeShellExecution` | `deny-dangerous.sh cursor` (`failClosed: false`) |
| Antigravity | `~/.gemini/config/plugins/field-kit/hooks.json`, a global plugin linked by `bin/setup-global` from `harness/antigravity/`; T3 Code's own Antigravity homes (`~/.t3/userdata/providers/antigravity/<hash>/config/plugins/field-kit/`) get the same links | `PreToolUse` matcher `run_command` | `deny-dangerous.sh antigravity` (`{"decision":"deny",...}`, exit 0; safe commands get `"ask"`) |
| Grok | Claude/Cursor compat or `~/.grok/hooks/*.json` | `PreToolUse` | `deny-dangerous.sh` (`.toolInput.command`) |
| OpenCode | `~/.config/opencode/plugins/command-guard.ts` | `tool.execute.before` | Adapter throws `Error` |
| Pi | `~/.pi/agent/extensions/command-guard.ts` | `pi.on("tool_call")` | Adapter returns `{block:true}` |
| Hermes | `~/.hermes/plugins/command-guard/` | `pre_tool_call` | Plugin returns `{"action":"block"}` |
| Droid | `~/.factory/settings.json` | native `commandBlocklist` | Hard-block without confirmation |
| Devin CLI | `~/.config/devin/config.json` | `PreToolUse` matcher `^exec$` | `deny-dangerous.sh`, exit 2 |

### Hook Config Example (Claude / Codex)

```json
{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/path/to/plugins/core/hooks/deny-dangerous.sh"}]}]}}
```

### Hook Config Example (Antigravity)

```json
{"deny-dangerous": {"PreToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "/path/to/plugins/core/hooks/deny-dangerous.sh antigravity", "timeout": 10}]}]}}
```

### Hook Config Example (Cursor)

```json
{"beforeShellExecution": [{"command": "/path/to/plugins/core/hooks/deny-dangerous.sh cursor", "failClosed": false}]}
```

## Sub-Agent Spawn Gate (`ask-subagent.sh`)

Enforces the global rule *"Sub-agents run from an approved plan"* (`rules/global.md`, ADR-0032). The logic is in `subagent_gate.py`; `ask-subagent.sh` finds it through symlinks and fails closed (asks) without it.

1. The coordinator writes the plan with `core:delegate`'s `scripts/plan-file`, which validates a plan document's `json plan` block and writes `~/.local/state/field-kit/plans/<id>.json`: `{"id", "goal", "budget": {"spawns"}, "status", "roles": [{"name", "agent", "model", "effort", "max", "write_scope", "skills", "deliverable"}]}`. `name`, `model`, `write_scope` and `deliverable` are required; `model` may be `inherit`. `agent` is one of implementer, reviewer, researcher, ingester, scribe. `max` defaults to 1.
2. Each spawn carries `[plan:<id>/<role>]` somewhere in its input.
3. The first spawn under a plan asks, with the whole plan in the reason. Antigravity gets `force_ask`, so a cached Always Allow cannot skip it.
4. The PostToolUse half records the plan's SHA-256 in `~/.local/state/field-kit/approvals/` once that spawn has run, which only happens after the user approved it, and counts the spawn per role in `counts/`.
5. Later spawns proceed for 24 hours when they name a listed role with that role's model, its effort (when planned), and, for Claude's `Agent`/`Task`, its agent type as `subagent_type`. Anything else asks again: no tag, an unknown plan or role, another model, effort or agent type, a role past its `max`, a plan past its `budget`, a plan marked `done`, an edited plan, an expired approval, or roles whose write scopes overlap.

It stops a cooperative agent from delegating without approval. It does not stop an agent that deliberately writes into the approvals directory.

| Agent | Config | Event | Decision |
|---|---|---|---|
| Claude Code | `plugins/core/hooks/hooks.json` | `PreToolUse` and `PostToolUse` (`post`), matcher `Agent\|Task\|mcp__t3-code__delegate_task\|mcp__t3-code__t3_thread_launch\|mcp__t3-code__create_threads` | `permissionDecision: "ask"`, or no output once approved |
| Antigravity | `harness/antigravity/hooks.json` | `PreToolUse` and `PostToolUse`, matcher `swarm\|.*subagent.*\|run_workflow\|call_mcp_tool\|(.*[_:./])?(delegate_task\|t3_thread_launch\|create_threads)` | `force_ask`, or `allow` once approved. `invoke_subagent` and T3 `create_threads` start lists of spawns: every entry needs its own tag, model and effort. Non-spawn `call_mcp_tool` calls return `ask` (never `allow`) so Antigravity's own permissions apply. `swarm` `status`/`models`/`title` are allowed. `define_subagent`, `manage_subagents`, `run_workflow` and other `swarm` actions always ask |

After writing approvals and counts (and printing `{}` for Antigravity), the PostToolUse path records one deduplicated row per matched spawn in `~/.local/state/field-kit/trace.sqlite` (`$FIELD_KIT_STATE` when set) in one transaction through `trace_store.py`. Each row holds plan and role metadata, resolved model, the last API request's token counts and final context tokens, duration, tool calls, and status, or nulls with a reason when the payload lacks them. Because the hook payload carries only the sub-agent's last request, the ledger does not hold a spawn's total token use (`spend_tokens` is always null). It never stores prompts, sub-agent answers, or file content, and any ledger write failure appends a line to `trace-errors.log` in the same state directory without altering the hook's exit code, output, approvals, or counts. `bin/fk-trace PLAN_ID [--json] [--state DIR]` reports a plan per role and exits `0` when every row has its payload fields, `2` when any row has null payload fields, and `1` when the plan has no rows or the store is missing, unreadable, or newer than the reader.

Run `plugins/core/hooks/test-subagent-gate.sh` after any change.

## File-Ops Write-Scope & Sensitive-Read Guard (`guard-file-ops.sh`)

Built-in file and search tools (`Write`, `Edit`, `NotebookEdit`, `Read`, `Grep`, `Glob` in Claude Code; `write_file`, `edit_file`, `write_to_file`, `replace_file_content`, `multi_replace_file_content`, `read_file`, `view_file`, `client_view_file`, `grep_search`, `find_by_name` in Antigravity) run outside OS shell sandboxes. `guard-file-ops.sh` wraps `write_scope_guard.py` on `PreToolUse` in both harnesses and fails closed if Python or hook JSON parsing breaks.

1. **Always-active sensitive-read and protected-write blocks:** Denies reads, searches, and writes on `~/.config/gh/` credential files, `~/.ssh/*`, `~/.git-credentials`, `~/.netrc`, and `*/.understory/experiments/model-trials/keys.json` (using `os.path.realpath()`, case-insensitive checks for macOS APFS, and inode identity checks). Always denies writes to `.git` (pointer/dir), `.git/{hooks,config,commondir,config.worktree,modules}`, linked worktree gitdir metadata, `$STATE/plans/*`, `$STATE/approvals/*`, and `$STATE/active-scopes.json`.
2. **Active role `write_scope` enforcement:** Applies when a session is explicitly bound via `$FIELD_KIT_PLAN_ROLE=<plan_id>/<role>` or an unexpired `$STATE/active-scopes.json` entry (`conversationId`/`session_id` or isolated worktree cwd recorded on `PostToolUse` by `subagent_gate.py`). Unbound interactive sessions and shared-checkout spawns without a worktree or env binding are governed by the always-active blocks above rather than role write scopes.
3. **OS Seatbelt companion (`bin/fk-sandbox` and `harness/claude/sandbox-settings.json`):** `bin/fk-sandbox` compiles macOS `/usr/bin/sandbox-exec` SBPL profiles with `realpath` resolution, last-rule-wins protected denies (including ancestor and allowed-root literal denies against `mv` escapes and write-denies on every read-denied file), `--no-net` network isolation, and pattern-based credential env stripping. Because `fk-sandbox` starts from `(allow default)`, macOS Mach IPC services (such as `launchctl`, `open`, and the macOS Keychain via `security`) remain reachable unless blocked by `deny-dangerous.sh`. `bin/setup-claude-sandbox --dry-run|--apply` deep-merges the native Claude Code Seatbelt template into `~/.claude/settings.json` opt-in (`excludedCommands: []` so `docker` cannot escape the sandbox).

Run `plugins/core/hooks/test-write-scope-guard.sh` and `bin/check-core` after any change.

## Hard-Won Gotchas

- **Antigravity `allow` Auto-Approves:** Antigravity's PreToolUse has no "no opinion" answer. `{"decision":"allow"}` runs the command without the user's review, whatever their permission preset. The guard answers `"ask"` for safe commands, which hands the call back to Antigravity's normal permission flow and its Always Allow grants.
- **Antigravity Non-Zero Return Code Is Fatal:** In Antigravity/ACP harnesses, non-zero exit codes are treated as hook execution crashes (`"External hook 'deny-dangerous' failed to execute"`), blocking all tool use. Antigravity requires exit 0 with JSON `{"decision":"allow"}` or `{"decision":"deny","reason":"..."}`.
- **Codex Trust Hash Pinning:** Hook edits in `~/.codex/hooks.json` invalidate trust hashes pinned in `~/.codex/config.toml` (`[hooks.state]`). Run `/hooks` in Codex to re-trust, or pass `--dangerously-bypass-hook-trust` in CI scripts.
- **Cursor `failClosed: false`:** Cursor background/worker hosts cannot run hook scripts; setting `failClosed: true` bricks all shell commands in those contexts. Keep `failClosed: false`.
- **Hermes `provides_hooks`:** The Hermes plugin manifest key is `provides_hooks` (not `hooks`). Plugins must be enabled in `plugins.enabled` within `~/.hermes/config.yaml` (interactive CLI hangs non-interactive sessions).
- **Payload Detection Hierarchy:** Hook commands pass varied JSON payloads on stdin. `deny-dangerous.sh` resolves `.toolCall.args.CommandLine` (Antigravity), `.tool_input.command` (Claude, Codex, Devin), `.toolInput.command` (Grok), and `.command` (Cursor).
- **Adapter Multiline Regex:** Adapters in JS/TS or Python must compile regexes with the multiline flag (`m` / `re.M`) so `^` matches each shell line like `grep`.

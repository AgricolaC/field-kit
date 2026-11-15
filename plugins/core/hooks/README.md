# Agent Command Guard (`deny-dangerous.sh`)

Catastrophic command guardrail blocking destructive shell commands across AI agent harnesses.
The single denylist of POSIX ERE patterns lives in `dangerous-patterns.txt`.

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
| Antigravity | `~/.gemini/config/plugins/field-kit/hooks.json`, a global plugin linked by `bin/setup-global` from `harness/antigravity/` | `PreToolUse` matcher `run_command` | `deny-dangerous.sh antigravity` (`{"decision":"deny",...}`, exit 0; safe commands get `"ask"`) |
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

Enforces the AGENTS.md invariant: *"Fail-closed sub-agent gate. Sub-agents are never spawned without asking."*
Intercepts sub-agent spawn and task delegation tools, returning Claude Code's PreToolUse `permissionDecision: "ask"` to require human approval of a structured plan before delegated work begins.

| Agent | Config | Event | Blocks via |
|---|---|---|---|
| Claude Code | `plugins/core/hooks/hooks.json` | `PreToolUse` matcher `Agent\|Task\|mcp__t3-code__delegate_task\|mcp__t3-code__t3_thread_launch\|mcp__t3-code__create_threads` | `ask-subagent.sh` (`{"permissionDecision":"ask",...}`, exit 0) |

The sub-agent gate is currently **Claude-Code-only**. Neither Codex nor Antigravity support lifecycle tool-interception hooks for subagent creation tools (`invoke_subagent` or child agent threads) in their documented user hook configurations.

## Hard-Won Gotchas

- **Antigravity `allow` Auto-Approves:** Antigravity's PreToolUse has no "no opinion" answer. `{"decision":"allow"}` runs the command without the user's review, whatever their permission preset. The guard answers `"ask"` for safe commands, which hands the call back to Antigravity's normal permission flow and its Always Allow grants.
- **Antigravity Non-Zero Return Code Is Fatal:** In Antigravity/ACP harnesses, non-zero exit codes are treated as hook execution crashes (`"External hook 'deny-dangerous' failed to execute"`), blocking all tool use. Antigravity requires exit 0 with JSON `{"decision":"allow"}` or `{"decision":"deny","reason":"..."}`.
- **Codex Trust Hash Pinning:** Hook edits in `~/.codex/hooks.json` invalidate trust hashes pinned in `~/.codex/config.toml` (`[hooks.state]`). Run `/hooks` in Codex to re-trust, or pass `--dangerously-bypass-hook-trust` in CI scripts.
- **Cursor `failClosed: false`:** Cursor background/worker hosts cannot run hook scripts; setting `failClosed: true` bricks all shell commands in those contexts. Keep `failClosed: false`.
- **Hermes `provides_hooks`:** The Hermes plugin manifest key is `provides_hooks` (not `hooks`). Plugins must be enabled in `plugins.enabled` within `~/.hermes/config.yaml` (interactive CLI hangs non-interactive sessions).
- **Payload Detection Hierarchy:** Hook commands pass varied JSON payloads on stdin. `deny-dangerous.sh` resolves `.toolCall.args.CommandLine` (Antigravity), `.tool_input.command` (Claude, Codex, Devin), `.toolInput.command` (Grok), and `.command` (Cursor).
- **Adapter Multiline Regex:** Adapters in JS/TS or Python must compile regexes with the multiline flag (`m` / `re.M`) so `^` matches each shell line like `grep`.

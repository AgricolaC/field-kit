# Antigravity CLI (`agy`) Tool Mapping

Skills speak in actions ("dispatch a subagent", "create a todo", "read a file"). On the Antigravity CLI (`agy`) these resolve to the tools below.

| Action skills request | Antigravity CLI equivalent |
|----------------------|----------------------|
| Dispatch a subagent (`Subagent (general-purpose):` template) | `invoke_subagent` with a built-in `TypeName` — `self` for full-capability work, `research` for read-only |
| Task tracking ("create a todo", "mark complete") | a **task artifact** — `write_to_file` with `IsArtifact: true` and `ArtifactType: "task"` (see [Task tracking](#task-tracking)). **Not** `manage_task`, which manages background processes. |

## Plugin-root paths

Skill commands invoke bundled scripts through `fk-run <plugin> <relpath> [args...]` (symlinked to `~/.local/bin/fk-run` by `bin/setup-global`) and run from the project directory. `fk-run` checks `${CLAUDE_PLUGIN_ROOT}` when present and falls back to the main field-kit clone automatically, so commands work identically in Antigravity, T3 Code, and Claude Code. Use `fk-run --path <plugin> <relpath>` when a command needs a resolved asset or directory path.

## Subagent dispatch and lifecycle

Subagents must NEVER be spawned without explicit user confirmation. Before calling `invoke_subagent`, formulate and present a structured **Sub-Agent Usage Plan** (roles, scopes, models, deliverables) to the user for explicit approval, modification, or rejection. If rejected, perform the work directly within the main session.

- **Remediation via `send_message`**: If an implementer subagent completes work but verification or review finds issues, do NOT call `invoke_subagent` to spawn a new agent. Send the failure details and review findings back to the existing idle subagent using `send_message(Recipient=conversation_id, Message=...)`. The implementer retains the working tree, mental model, and context of its changes.
- **Reviewer isolation**: When an independent review or re-review is needed, dispatch a fresh reviewer subagent with `invoke_subagent` so it inspects the diff objectively without conversation bias.

## Task tracking

Antigravity has **no todo tool** (`manage_task` manages background
processes — `list`/`kill`/`status`/`send_input` — it is *not* a checklist). When a
skill says to create a todo list or track tasks, maintain a **task artifact**: a
markdown checklist saved with `write_to_file` (`IsArtifact: true`,
`ArtifactMetadata.ArtifactType: "task"`), edited with `replace_file_content` /
`multi_replace_file_content` as you go.

At the start of any multi-step task, create the task artifact listing every step of
your plan. As you complete each step, edit the artifact to mark it done (`- [x]`).
If the plan changes, update the checklist. Keep it current — it is your source of
truth for what remains; once the conversation gets long, re-read it before starting
each step.

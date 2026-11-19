# Codex tool mapping

Codex support is frozen: not maintained or tested since 2026-11 (AGENTS.md).

## Paths in a source-linked install

`~/.codex/field-kit.json` records the absolute field-kit `root`. Resolve field-kit commands beginning with `plugins/` or `bin/` against that root, while keeping the current project's working directory. Resolve skill-local paths against the loaded `SKILL.md` folder, following its symlink. Source-linked skills do not set `CLAUDE_PLUGIN_ROOT`: in a command, replace `${CLAUDE_PLUGIN_ROOT}` with `<root>/plugins/<plugin>`, where `<plugin>` owns the loaded skill (the folder above its `skills/`). Run the command from the project directory so its outputs land there. Run flow's `scripts/inventory` by its absolute path with the project as the working directory; `--harness codex` lists Codex's linked, enabled skills.

Resolve workflow actions from the tools exposed in the current session. Capabilities vary by client and session; there is no blanket feature flag that guarantees a tool is available. Read the actual tool schema when it differs from this guide.

## Subagents

- **Approval Gate**: Never call `spawn_agent` without prior explicit human approval. Present a structured Sub-Agent Usage Plan (roles, scopes, models, deliverables) to the user first. If rejected, proceed sequentially within the primary session.
- **Spawn** with `spawn_agent`, using its exposed fields: `task_name`, `message`, optional `fork_turns`, `model`, and `reasoning_effort`. This tool has no `agent_type` field; roles are optional in clients that support them.
- **Context and model**: default to inheriting the current model and effort. Use `fork_turns: "none"` for a clean context when useful. Full-history forks use the parent settings; only request a model or effort override when the user or applicable skill explicitly directs it and the exposed tool accepts it.
- **Fix rounds**: use `followup_task` to continue an existing child when available. It sends the new task and can trigger another turn; use the schema exposed by the current session.
- **Waits**: use `wait_agent` only when idle with active children, and keep each wait at or below 60 seconds so you can communicate status and handle new input. For longer work, make progress locally between waits.
- **Status and cleanup**: use `list_agents` to see live children. Use lifecycle tools only when exposed; do not assume a `close_agent` tool exists.

## Worktrees

When Codex app managed-worktree tools are exposed, inspect attached artifacts and reuse a suitable active worktree; otherwise create one when isolation is useful. Use the app's create/attach/archive tools as appropriate. When using Git directly, inspect the current checkout and observed baseline before creating a worktree or branch. Do not assume the checkout is detached or that a particular default branch name exists.

Prefer the `codex/` prefix for new branches unless the user or repository instructions specify another convention. After integrating changes, preserve the task worktree until its result is reviewed and no longer needed; archive a managed worktree through the app when appropriate.

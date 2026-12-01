# field-kit

field-kit is the private companion for every repository on this machine. Its machine-wide rules live in `rules/global.md`, which each harness loads globally through a symlink. This file holds only the rules for working on field-kit itself.

Editing a file here immediately affects later sessions in every harness. Verify locally before saving.

## Harnesses

- **Claude Code** loads the local marketplace plugins in `plugins/<name>` and the global rules from `~/.claude/CLAUDE.md`.
- **Antigravity** loads field-kit as a global plugin in `~/.gemini/config/plugins/field-kit`: the global rules and `hooks.json` at the plugin root. It does not register field-kit skills; its agents read them by path. T3 Code's Antigravity homes get the same plugin links.
- `bin/setup-global` creates these links from the main clone, and `bin/check-agent-rules` fails when one is missing. Run it after merging a change to `rules/` or `harness/`.

## Guards

- `plugins/core/hooks/deny-dangerous.sh` blocks catastrophic shell commands in Claude Code and Antigravity. `ask-subagent.sh` holds the sub-agent gate and allows spawns that match an approved plan file.
- A guard listed here must be installed in every harness listed above. `bin/check-hooks` fails when one is missing.

## Skills

- New skills enter through the off-by-default `shelf`. A broken or misrouting skill is fixed, with an eval case via `bin/check-evals`, or deleted. It is never parked in the shelf. Promoting or deleting a skill needs human approval.
- Batch reviews ask four questions of each skill: does it tell the model something it does not already know; is any part mechanically checkable and so belongs in a script; does it overlap or conflict with another skill; is it written for the model that reads it, the coordinator or a worker on a cheaper model. Verdict: keep, trim, enhance, merge, script or delete.
- The vault engine lives in its standalone repository (`~/dev/understory`, ADR-0037), exposing `understory`, `understory-mcp`, and `understory-sync`. `field-kit/plugins/vault` holds only the thin skill hubs, fail-open hooks, and MCP wiring; the vault owns its data and the projected copy in `.understory/scripts`.

## Verifying

- Manifest and rule integrity: `bin/check-manifests` and `bin/check-agent-rules`.
- Core suite: `bin/check-core`.
- Prose in changed Markdown: `bin/check-prose`.
- Skill commands match their scripts and call them by `${CLAUDE_PLUGIN_ROOT}`: `bin/check-skill-cli`.
- `NOTICE` covers every upstream named in `plugins/`: `bin/check-notice`.
- Run the smallest proof that the change works, for what you touched.

## Adding to this file

- A correction earns a line after the second time. Once is a mistake, twice is a pattern.
- A hazard earns a line the first time, if the damage cannot be undone.
- Everything else goes behind a skill. Every line here loads in every field-kit session.

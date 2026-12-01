# 0038: Cross-Harness `fk-run` Skill Script Contract

**Status:** accepted (2026-12-01)

Skill Markdown commands will invoke bundled plugin scripts through a single portable launcher (`fk-run <plugin> <skill>/scripts/<script> [args...]`) symlinked into `~/.local/bin/fk-run` by `bin/setup-global`, replacing the 342 hardcoded `${CLAUDE_PLUGIN_ROOT}` shell invocations across `plugins/`. `fk-run` checks `${CLAUDE_PLUGIN_ROOT}` first when set by Claude Code, and falls back to the main clone's `plugins/<plugin>` directory so every skill command runs identically in Claude Code, Antigravity, T3 Code, and plain terminals.

## Considered Options

- **Keep `${CLAUDE_PLUGIN_ROOT}` everywhere:** Rejected because `${CLAUDE_PLUGIN_ROOT}` is unset in Antigravity, T3 Code, and standard shells, silently breaking documented skill CLI commands outside Claude Code.
- **Inline POSIX fallback (`${CLAUDE_PLUGIN_ROOT:-$HOME/dev/field-kit/plugins/<name>}`):** Rejected because it repeats machine-specific `$HOME` paths across hundreds of skill lines and degrades readability.
- **Declare Antigravity hooks-only (no skill script parity):** Rejected because both Claude Code and T3/Antigravity are active daily harnesses on this machine.

## Consequences

- `bin/setup-global` and `bin/check-agent-rules` manage and verify `~/.local/bin/fk-run -> <clone>/bin/fk-run`.
- `bin/check-skill-cli` and `bin/lib/skill_cli.py` validate `fk-run <plugin> <relpath>` commands against script `argparse` ASTs and reject raw `${CLAUDE_PLUGIN_ROOT}` invocations in skill Markdown (while Claude Code's native `hooks.json` continues using `${CLAUDE_PLUGIN_ROOT}` where Claude expands it).
- Portable downstream bundles (`distributions/`) can ship their own thin `fk-run` pointing at the bundle root without rewriting skill Markdown.

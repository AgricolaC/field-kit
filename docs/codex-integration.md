# Codex source integration

`bin/setup-codex` installs selected field-kit skills as links into a Codex user's
`~/.agents/skills/` directory. The links point to this checkout, so edits in the
source tree are visible in the next Codex session. The installer records the
selected plugins and links in `~/.codex/field-kit.json`; that registry lets it
remove links it previously created when a plugin is deselected.

Codex uses each `SKILL.md` name in its selector: use `$flow` or
`$life-interview`, for example. Field-kit's `core:flow` and
`vault:life-interview` references identify their source plugins; source-linked
skills do not acquire native plugin namespaces. Skill-local script paths resolve
relative to the loaded skill folder. Commands beginning with `plugins/` or
`bin/` resolve against the registry's `root`; commands keep the project's working
directory. This lets the same playbooks operate from an unrelated repository.

Start with a dry run, inspect the listed paths, then use `--write` to apply it:

```sh
bin/setup-codex --home "$HOME" --source-root "/Users/berkcalisir/dev/field-kit" --plugins core,vault
bin/setup-codex --home "$HOME" --source-root "/Users/berkcalisir/dev/field-kit" --plugins core,vault --write
bin/setup-codex --home "$HOME" --source-root "/Users/berkcalisir/dev/field-kit" --plugins core,vault --check
```

Pass only the plugins you want enabled. A later `--write` with a smaller
selection removes only matching links recorded in the registry and marks their
Codex skill entries disabled. Links that have since been changed are left alone.
Links that already pointed to the same source before installation remain
discoverable but user-owned, so deselecting a plugin leaves them in place.
An existing non-field-kit file or link with a generated link name stops the
install with a collision message. A conflicting
`mcp_servers.field-kit-vault` entry also stops the install without printing its
contents. Other TOML settings, MCP servers, and hook handlers are preserved.

Selecting `vault` adds the source-linked `field-kit-vault` MCP server to
`~/.codex/config.toml`. The server command and working directory use absolute
paths, including when the source checkout or home path contains spaces. When
vault is later deselected, the installer removes that server section only if it
created it and it still matches the installed values. An identical server that
was already present remains user-owned.

Selecting `core` adds the source-linked dangerous-command guard for Bash.
Selecting `vault` adds the pursuit-context and vault-sync signposts at
`SessionStart`. Hook handlers outside these three commands are retained. The
installer does not set or bypass Codex hook trust. After reviewing the hook
commands in `~/.codex/hooks.json`, open `/hooks` in Codex and trust the hooks
there. Trust depends on Codex's own review flow and a cold session is required
to confirm that skills and hooks activate as intended.

The installer checks that every skill whose `SKILL.md` declares
`disable-model-invocation: true` has matching `agents/openai.yaml` policy
metadata (`allow_implicit_invocation: false`). Other skills keep Codex's default
automatic invocation behavior. This metadata and a clean `--check` prove only
user-level mechanical readiness; the installer does not modify project-level
Codex configuration or establish its effective skill settings. They do not
prove that a new session routes or activates the workflow correctly. Verify
that separately in a fresh Codex session.

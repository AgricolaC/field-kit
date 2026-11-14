---
name: onboard
description: Scope which plugins a project actually needs, with the evidence and the router cost, then write its profile. Use when opening or onboarding a repository, or when the skills on offer do not match the work.
disable-model-invocation: true
---

# onboard

`enabledPlugins` resolves per directory, so a project can carry a profile scoped
to itself. Most don't. One global profile makes an Obsidian vault carry eleven
web skills, and a training run carry fifteen Obsidian skills, in every session.

This reads the project in front of you and proposes the profile it earns.

## Run it

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/profile"            # current directory
"${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/profile" <path>     # another project
"${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/profile" --json     # to reason over
```

In Codex, resolve `scripts/profile` relative to this loaded source-linked
`SKILL.md` and run that absolute path, keeping the target project as the
working directory. Source-linked skills do not set `CLAUDE_PLUGIN_ROOT`:

```bash
/absolute/path/to/plugins/meta/skills/onboard/scripts/profile --harness codex
```

It prints each proposed plugin with the file that argued for it, what would go
off, and the routed-char total before and after. It writes nothing.

## Then decide, with the human

**Show the proposal and its reasons before writing anything.** The detector reads
file extensions and manifests; it cannot see that a repo is about to grow a
frontend, or that its Python is glue rather than research. The human can.

Take an explicit yes, then:

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/onboard/scripts/profile" <path> --write
```

That writes `<path>/.claude/settings.local.json`, setting every marketplace
plugin true or false. Add `--harness codex` to propose and write Codex skill
overrides in `<path>/.codex/config.toml`; linked skills belonging to off
plugins are disabled for that project. Missing plugin links are reported with
the `setup-codex --plugins ...` command needed to make them discoverable. The
Codex proposal uses a rough description-text estimate, not an exact catalog
cost, and its inventory is a static config view rather than verified runtime
loading. Other TOML settings are preserved by the shared Codex installer
updater. Restart the session for the harness to pick up the profile. Codex
applies project config only when user config trusts the project.

`settings.local.json` is per machine and usually gitignored. A profile that
should travel with the repo goes in `.claude/settings.json` instead — move it
by hand and say so, because that is a decision about everyone who clones it.

## Reading the proposal

- **A plugin proposed with thin evidence is a question, not an answer.** One
  stylesheet is not a design system. Ask.
- **A plugin you expected and did not get means the detector is wrong**, not the
  project. Fix `scripts/profile` and say which signal was missing. A detector
  that gets quietly overridden every time teaches nothing.
- **`core` is always proposed.** It is the router. `craft` is proposed wherever
  source exists, because `core:flow` delegates shaped work to
  `craft`'s execution playbooks and a router that hands off to a plugin that is not
  installed is broken.
- **`shelf` is never proposed.** It is off by design; see `plugins/shelf`.

## What this is not

Not a lifecycle. One command, one proposal, one write. No stages, no profile
registry, no drift detection. If a project's needs change, run it again.

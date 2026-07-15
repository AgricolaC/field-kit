# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

`claude-kit` is a personal Claude Code kit — plugins plus repo-maintenance tooling. Two plugins
ship from here: **forge** (an idea-lifecycle workflow — log → grill → tracer → PRD → build, with
mechanical gates between stages) and **axiom** (rigor skills for ML/research work: falsify, defend,
compressor, referee, and more).

`projects/` holds separate, self-contained side projects with their own `src/`, docs, and PRDs, and
is gitignored. **This file does not cover them.** If one needs its own guidance, add a *nested*
`CLAUDE.md` inside that subdirectory — Claude Code merges nested files, most-specific-wins — rather
than folding its internals into this root file.

## Layout

| Path | What it is |
|---|---|
| `forge/` | The idea-lifecycle plugin. `ROUTER.md` (stages + gates), `commands/`, `skills/`, `scripts/` (gate/view/handoff + `test_*.sh` suites), `templates/`. |
| `axiom/` | The rigor-skills plugin (`skills/`). |
| `scripts/` | Repo-maintenance tooling: `sync.sh`, `check-plugins.sh`. |
| `learnings.md` | Compounding log of hard-won gotchas (plugins, sync, forge mechanics). |
| `.claude/` | Repo-local settings live here (`settings.local.json`). |

Note: live Claude Code config files (`settings.json`, `.claude/settings.json`) are gitignored on
purpose — see `.gitignore`. Never commit a live config into the repo; only `settings.snapshot.json`
is a deliberate reference artifact.

## Working on the kit

**Use the dispatcher locally:** test commands via `bash forge/bin/forge <verb>`.

**Run forge's tests** — one suite, or all at once:

```bash
bash forge/scripts/test_all.sh      # everything
bash forge/scripts/test_gate.sh     # a single suite
```

Suites: `gate`, `view`, `prd_gate`, `portable`, `handoff`, `rework`, `artifact`.

**After editing anything under `forge/` or `axiom/`, run `scripts/sync.sh`.** The plugin runs from a
**copy** in `~/.claude/plugins/cache/`, keyed by version — *not* a live mount. `claude plugin update`
compares version *numbers*, not file contents, so it reports "already at the latest version" and
keeps serving the stale copy. `sync.sh` uninstall+reinstalls to force a fresh copy; skills reload in
a **new** session.

**When a skill won't fire,** run `scripts/check-plugins.sh` before debugging anything else. Plugin
state has two sources of truth — declared intent vs. installed reality — and they drift apart
silently; the script diffs them and prints the fix.

**The forge ledger of record** lives at `${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}`, resolved by
`forge/scripts/init-ledger.sh`. It lives *outside* the plugin because `sync.sh` destroys the cached
copy on every edit. View it per-project with `/forge:ls [tag]`.

## Pointers, not copies

Read these rather than re-deriving them:

- **Forge stages, gates, and the harness-allocation philosophy → `forge/ROUTER.md`.**
- **Hard-won gotchas (sync, plugin state, forge internals) → `learnings.md`.** Check it *first* when
  a kit/plugin/forge issue bites, before debugging from scratch.

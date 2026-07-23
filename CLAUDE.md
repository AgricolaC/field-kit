# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

**field-kit** is a personal Claude Code marketplace (repo folder may still be `claude-kit`) — plugins
plus repo-maintenance tooling. Two plugins ship from here: **forge** (`forge@field-kit`: idea-
lifecycle workflow — log → grill → tracer → PRD → build, with mechanical gates between stages) and
**rigor** (`rigor@field-kit`: rigor skills for ML/research work — falsify, defend, compressor,
referee, and more). Skills remain named `axiom-*` and live under `axiom/` on disk.

`projects/` holds separate, self-contained side projects with their own `src/`, docs, and PRDs, and
is gitignored. **This file does not cover them.** If one needs its own guidance, add a *nested*
`CLAUDE.md` inside that subdirectory — Claude Code merges nested files, most-specific-wins — rather
than folding its internals into this root file.

## Layout

| Path | What it is |
|---|---|
| `forge/` | Idea-lifecycle plugin (`forge@field-kit`). `ROUTER.md`, `HARNESSES.md`, `bin/forge` (harness-neutral dispatcher), `commands/`, `skills/`, `scripts/` (gates + `test_*.sh`), `templates/`. |
| `axiom/` | On-disk home of the **rigor** plugin (`rigor@field-kit`); skill names stay `axiom-*`. |
| `scripts/` | Repo-maintenance tooling: `sync.sh`, `check-plugins.sh`. |
| `learnings.md` | Compounding log of hard-won gotchas (plugins, sync, forge mechanics). |
| `.claude/` | Repo-local settings live here (`settings.local.json`). |

Note: live Claude Code config files (`settings.json`, `.claude/settings.json`) are gitignored on
purpose — see `.gitignore`. Never commit a live config into the repo; only `settings.snapshot.json`
is a deliberate reference artifact.

### Snapshot protocol (living plan)

`settings.snapshot.json` is the **living plan** of the **user-global** plugin set — not an archive
and not runtime state.

- **In scope:** user-scoped `enabledPlugins` + `extraKnownMarketplaces`.
- **Out of scope:** project-local enables in `.claude/settings.local.json` (kit meta tools,
  portfolio stack, etc.).
- **When to refresh:** same session as any global install / uninstall / enable flip. Then run
  `bash scripts/check-plugins.sh` until it reports OK.
- **Restore** is still two steps: copy intent into `~/.claude/settings.json`, then actually
  `claude plugin install` each enabled plugin (declarations do not install).

### Skill routing (collision note)

When more than one skill could match, pick by utterance class — do not stack them:

| Utterance class | First skill | Stop condition |
|---|---|---|
| New **product** idea ("I have an idea", "what if I built", "I want to make") | `forge:idea-ledger` | Log and stop — no research, design, or planning unless the user advances a ledger row |
| New **ML/math mechanism** ("implement" a loss, architecture, algorithm) | `axiom-formalize` | Spec + user approval before code |
| **Feature** work in an existing codebase | `superpowers` (brainstorming → plans → TDD) | Normal build loop |

Forge log-only wins over brainstorming/formalize on pure idea capture. Do not formalize or
brainstorm past a forge log unless the user is clearly past the kill gates (named IDEA, grill,
tracer GO). Superpowers is a **separate marketplace plugin**, not shipped under `forge/`. Depend on
it via settings; do not copy its skills into this repo.

## Working on the kit

**Use the dispatcher locally:** test commands via `bash forge/bin/forge <verb>`.

**Run forge's tests** — one suite, or all at once:

```bash
bash forge/scripts/test_all.sh      # everything
bash forge/scripts/test_gate.sh     # a single suite
```

Suites in `test_all.sh`: `gate`, `prd_gate`, `handoff`, `artifact`, `rework`, `view`,
`portable`, `dispatch`.

**After editing anything under `forge/` or `axiom/` (the rigor plugin tree), run `scripts/sync.sh`.**
The plugin runs from a **copy** in `~/.claude/plugins/cache/`, keyed by version — *not* a live mount.
`claude plugin update` compares version *numbers*, not file contents, so it reports "already at the
latest version" and keeps serving the stale copy. `sync.sh` uninstall+reinstalls to force a fresh
copy; skills reload in a **new** session.

**rigor (`axiom-*`) skill descriptions:** frontmatter `description` is always-on ambient cost. Keep
it to when / triggers / disambiguation only; procedure stays in the skill body. After rigor/axiom
(or forge) edits, run `scripts/sync.sh` and start a **new** session.

**When a skill won't fire,** run `scripts/check-plugins.sh` before debugging anything else. Plugin
state has three layers that drift silently: the living plan (`settings.snapshot.json`), live
intent (`~/.claude/settings.json`), and runtime install (`installed_plugins.json` /
`known_marketplaces.json`). The script diffs them and prints the fix.

**The forge ledger of record** lives at `${FORGE_LEDGER:-~/.claude/forge/IDEAS.md}`, resolved by
`forge/scripts/init-ledger.sh`. It lives *outside* the plugin because `sync.sh` destroys the cached
copy on every edit. View it per-project with `/forge:ls [tag]`.

**Stage 9 review:** default is `superpowers:requesting-code-review`. For hard PRs only, temporarily
install `pr-review-toolkit@claude-plugins-official`, review, then uninstall — never leave it
user-global (proactive multi-agent tax). See `forge/ROUTER.md`.

**Grok:** hitchhiking Claude’s plugin cache is not a supported install. On Grok (including dual-harness machines), run `bash scripts/install-grok.sh` and `bash scripts/check-grok.sh`. See README “Grok (native field-kit)” and idea #23 PRD.

## Pointers, not copies

Read these rather than re-deriving them:

- **Forge stages, gates, and the harness-allocation philosophy → `forge/ROUTER.md`.**
- **Multi-harness explicit floor (`forge <verb>`) → `forge/HARNESSES.md`.**
- **Hard-won gotchas (sync, plugin state, forge internals) → `learnings.md`.** Check it *first* when
  a kit/plugin/forge issue bites, before debugging from scratch.

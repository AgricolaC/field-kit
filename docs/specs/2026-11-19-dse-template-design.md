# DSE starter template: design

Status: revised after triage and review, 2026-11-19. Author: coordinator (Opus 5.5). Decisions quoted from the user in this session.

## Problem

A classmate in Data Science & Engineering asked for the user's field-kit and Obsidian vault setup. He gets a one-time snapshot he owns and maintains himself ("He's an engineer so it's up to him to maintain after I've given him the template"). Nothing personal leaves this machine.

## Decisions

| # | Decision | User's words |
|---|---|---|
| D1 | Built by an allowlist export script into a fresh tree with no git history | "1. c" |
| D2 | Vault ships the skeleton plus meta notes that explain how field-kit and the vault work; no made-up example notes | "b, but no made up notes. Instead we can have notes that are meta" |
| D3 | One-time snapshot, no upstream sync | "3. A" |
| D4 | Supports Claude Code, Antigravity and Codex | "We have to assume he uses all 3 harnesses." |
| D5 | `rules/global.md` ships as-is; a meta note tells him to edit it | "Yes, approved." |
| D6 | No ADRs or `docs/` history; meta notes summarize the decisions that matter | "Yes, approved." |
| D7 | `NOTICE`/`LICENSE` keep the user as original author without email; plugin author fields blank | "Yes, approved." |
| D9 | The vault engine gets a seam so the study and understory CLIs run without the personal telemetry modules; the template ships without them | "Add a seam, drop telemetry" |
| D10 | Broken skills are fixed in field-kit before export, with a script that checks documented commands against each script's argparse | "Fix in field-kit first" |
| D11 | Upstream licenses are researched from primary sources; `NOTICE` gains the missing entries and any required attribution is restored | "Research licenses, fix NOTICE" |
| D12 | The guide labels each skill use / use with care / skip for DSE; maintenance notes go in an appendix | "Use / careful / skip" |
| D8 | Ships a plugin guide: what each plugin does, how they interact, the most important skills, and skills that are useless, redundant or problematic | "it would be useful to give him information about what each plugin does..." |

## Prior art

`distributions/academic-tr/` (verdict: ADAPT). It already has an allowlist (`selection.json`), a builder that refuses in-repo or non-empty output, vault projection through `plugins/vault/scripts/template_builder.py`, a hash manifest, and a private-string scan in `plugins/vault/scripts/tests/test_vault_template.py`. It differs from this one by copying adapted single skills, not whole plugins, and by being Turkish, humanities-oriented and Windows-first.

## Architecture

New distribution `distributions/dse-en/`:

```
distributions/dse-en/
  selection.json     plugins, bin scripts, root files, vault notes (allowlist)
  scrub.json         literal replacements + denylist patterns
  build.py           selection -> clean tree -> scrub -> leak scan -> zip
  notes/             English meta notes for the vault
  vault-template/    English skeleton (folders, AGENTS.md, CONTEXT.md, Start Here.md)
  tests/test_build.py
```

Output (outside the repo, empty target):

```
dse-starter/
  field-kit/   plugins, bin, rules/global.md, harness/, AGENTS.md, README, LICENSE, NOTICE
  vault/       skeleton + meta notes + .understory engine projection
  SETUP.md     per-harness install: bin/setup-global, bin/setup-codex, Antigravity plugin link
```

### Allowlist (field-kit side)

- Plugins: every plugin except `shelf`. The marketplace has no `enabled` field, so "off" means not installed: `SETUP.md` installs core, craft, research, science-*, vault, meta and factory, and lists design, studio, web, mobile and seo as optional installs.
- Skills excluded: `vault:life-interview` (built around the owner's daily telemetry) and `plugins/vault/skills/learn/references/gre/` together with the routes that point to it (`learn/SKILL.md:40,66`, `playbooks/gre.md`).
- Vault engine: `plugins/vault/scripts/` minus the telemetry set (pulse_*, day_evidence, wake_debrief, ingest_biometrics, telemetry_sync, life_hq and their plist and tests), after the D9 seam lands. `projection.py`'s list gains a template variant.
- `bin/`: setup, checks and the tools the shipped skills call. Personal tools (`fk-today`, `fk-debrief`, `claude-profile`, `film`, `check-film`) are excluded unless triage shows a shipped skill needs one.
- Excluded: `learnings.md`, `docs/`, `evals/*/runs`, `distributions/`, `PULSE.md` state, `plugins/vault/skills/learn/references/gre/`, `.sdd/`, `.scratch/`, caches.

### Scrub and leak scan

1. Literal rewrites from `scrub.json`: email -> removed, `/Users/berkcalisir/...` -> `~/...` or `$FIELD_KIT_ROOT`, `AgricolaC/field-kit` URLs -> placeholder, `~/Documents/Obsidian Vault` -> `$VAULT` / "your vault".
2. Denylist scan over every output file of every type (`.py`, `.json`, `.plist`, `.sh`, tests included), not only Markdown. The list covers the owner's name, username and `com.berkcalisir`, the email, the GitHub handle, health and substance terms, real vault note titles, `bumexgarage.com`, `Chromatic`, and the music-app example fields. It extends the private-string list in `test_vault_template.py`. Any hit fails the build and names file:line. Fail visible: no silent drop.
3. Integrity: every relative link and every `bin/` call in shipped skills resolves inside the output; `bin/check-manifests`, `bin/check-agent-rules` (paths parametrized), `bin/check-hooks` and `bin/check-template` pass when run inside the output tree.

### Vault side

English skeleton from the folder layout (`00_Inbox` ... `99_Archive`), `AGENTS.md`, `CONTEXT.md` and `Start Here.md`, built through `template_builder.py` (or a sibling that accepts an English manifest). Meta notes (no example content):

- How the vault is organized and why (folders, Life Atlas as an empty scaffold, concept notes, journal)
- How field-kit routes work (`flow`, plugins, skills, explicit-only)
- The loops that fill the vault: `learn`, ingest, `vault-search`, `vault-health`
- The vault MCP server and the SessionStart hooks (`pursuit-context.sh`, `vault-sync-check.sh`)
- Rules and guards: `rules/global.md`, sub-agent gate, deny-dangerous hook; how to edit them
- Key design decisions, summarized from ADRs (D6)
- Plugin guide (D8), from the triage below

### Harnesses (D4)

`SETUP.md` covers Claude Code (marketplace install of the plugins, which brings the hooks; `bin/setup-global` links `~/.claude/CLAUDE.md`), Antigravity (`~/.gemini/config/plugins/field-kit`) and Codex (`bin/setup-codex`, which installs `deny-dangerous`; skills that use `${CLAUDE_PLUGIN_ROOT}` need the Codex substitute from `flow/references/codex-tools.md`). `bin/setup-global` must take his paths, not assume ours. `plugins/vault/.mcp.json` hard-codes `/opt/homebrew/bin/python3`; the template uses `python3` from PATH. Codex is disabled in this T3 environment, so Codex setup is verified by file checks only and labeled unverified.

### Licensing

Upstreams named by shipped files but absent from `NOTICE`: K-Dense scientific-agent-skills, pbakaus/impeccable, SuperiorByteWorks agent-project, i-have-adhd, deja-vu. D11 resolves them in field-kit before export. `NOTICE` ships whole. Every vendored file keeps its provenance header. The build fails if a shipped file carries a provenance header whose upstream is absent from `NOTICE`.

## Plugin triage (D8)

Extraction workers gather per-skill evidence; the coordinator writes the verdicts (keep / trim / merge / delete / problematic) and the guide. See `docs/plans/2026-11-19-dse-skill-triage.md`. A mechanical pre-pass (sizes, frontmatter, broken links, personal-string hits, explicit-only flag) runs as a script first, so workers do not spend tokens on it.

## Docs references

24 shipped Markdown files cite ADRs or `docs/`, which D6 excludes. The build rewrites each to a meta-note anchor or removes the citation; the link check fails on any left.

## Verification

- `python3 -B -m unittest discover -s distributions/dse-en/tests` passes.
- Build into an empty temp dir; leak scan clean; the check scripts pass inside the output.
- Fresh-home smoke test: `HOME=<tmp>` run of `bin/setup-global` from the output, then `bin/check-agent-rules` and `bin/check-hooks` there.
- Live harness acceptance on his machine is out of scope and stated as pending in `SETUP.md`.

## Out of scope

Update and merge tooling (D3), Windows launchers, translating skills, his personal content.

## Free parameters

None numeric.

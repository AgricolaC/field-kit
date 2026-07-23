# PRD: Grok-native field-kit install (first-class harness)

**Ledger ID:** 23  
**Tracer verdict:** go  
**Loop:** closed  
**Scope:** solo  
**Date:** 2026-07-23  
**Type:** tool  
**Predecessor:** #25 SHIPPED (marketplace `field-kit`, plugin ids `forge` / `rigor`); #9 PARK (Codex — domain undrivable). This is the Grok port, not a Codex redo.

---

## Problem

Grok already surfaces forge and rigor skills when Claude’s plugin cache is present
(`~/.claude/plugins/cache/field-kit/...`). That is **hitchhiking**, not a port.

| Machine | Claude field-kit installed | Grok sees forge/rigor without extra work? |
|---|---|---|
| Dual-harness (today) | yes | yes — hitchhike from Claude cache |
| Cold Grok only | no | **no** — tracer cold-HOME proved this |
| New box, “install via Claude first” | yes after Claude bootstrap | yes — but Grok is never first-class |

The grill’s riskiest assumption was:

> Cold Grok with no Claude plugin cache or Claude install can still run forge stages and
> rigor skills because they live on Grok’s native skill surface.

Tracer **held** that assumption: `grok plugin install` of repo `forge/` and `axiom/` (`rigor`)
into an isolated HOME loaded 21 kit skills under `~/.grok/installed-plugins/` only (zero
`~/.claude` paths). Explicit floor (`forge ls` / `grill` / `prd` refuse) already works without
`CLAUDE_PLUGIN_ROOT`.

What remains is productization: a **supported install path**, **elegant dual-box hygiene**
(no duplicate kit sources), docs, and a closed verification loop — without publishing a public
marketplace and without redesigning Claude restore.

---

## Audience and form

1. **Operator, daily Grok** — forge/rigor skills and slash commands from **Grok-native** paths
   (`~/.grok/installed-plugins/...`), not Claude cache.
2. **Operator, HARNESSES.md** — a Grok row: explicit floor recorded; auto-fire optional/bonus.
3. **Operator, README** — install path that does **not** require Claude as bootstrap.

Second-machine Claude restore and public distribution are out of scope (already documented /
deferred).

---

## Strategy (locked)

| Decision | Choice |
|---|---|
| Source of truth | **Private git repo** (`AgricolaC/claude-kit` — private). Not Anthropic public catalog. |
| Claude install | **Unchanged** — directory or private-GitHub marketplace `field-kit` → `forge@field-kit` / `rigor@field-kit`. Authoring machine keeps directory source for `sync.sh`. |
| Grok install | **Native twin** — `grok plugin install ./forge --trust` + `./axiom --trust` from the same clone; `forge/bin` on PATH. |
| Hitchhike | **Accident**, not the supported Grok path. |
| Public Grok marketplace (C) | **Later**, only if distribution-without-clone is wanted. |
| Vendored `.grok/plugins` in repo (B) | **Deprioritized** (prefer C over B if ever needed). |
| Superpowers-style public listing | **Not required** for first-class Grok. Public plugins solve stranger install; this kit is personal/private tooling. |
| Duplication | **Elegant hygiene** — kit-only; see below. |

### How public plugins (e.g. superpowers) differ

Superpowers uses a **public** GitHub marketplace: new machine → `install superpowers@…` without a
personal monorepo. field-kit is a **private repo + registered source**. Both still require an
explicit install step; enable flags alone never materialize plugins. field-kit does not need to
become public to be first-class on Grok.

---

## Goals

1. Cold Grok (no Claude) can install forge + rigor from the private clone and use them.
2. Explicit floor remains `forge <verb>` (document + reconfirm in checklist).
3. Dual-box: after the install entrypoint, **kit** skill sources are Grok-native only;
   hitchhiked forge/rigor are disabled in Grok config.
4. Non-kit Claude plugins may keep hitchhiking (superpowers, github, …) — out of scope to remove.
5. Closed loop: a check script asserts the kit path policy via `grok inspect --json`.
6. Claude new-machine / marketplace story unchanged (cross-link only).
7. Names stay as #25 locked: plugins `forge` / `rigor`, skills `axiom-*`, marketplace id `field-kit`.

---

## Non-goals

- Public field-kit marketplace (Claude or Grok).
- Auto-fire rate as a **ship gate** (HARNESSES **bonus** only; unmeasured is OK).
- Grok analogue of `sync.sh` as a hard requirement (document reinstall-on-edit if Grok copies
  on install; optional follow-up).
- Renaming skills, repo path, or ledger Project tags.
- Porting superpowers or other Claude-only plugins.
- Redesigning Claude restore, ledger migration, or `check-plugins.sh` living-plan protocol.
- Turning off all Claude compat in Grok.

---

## Approaches considered

| # | Approach | Verdict |
|---|---|---|
| 1 | Docs-only twin install; dups “hope native wins” | Rejected — fails elegant duplication bar. |
| 2 | Install + path-aware hygiene script + check script | **Chosen.** |
| 3 | Disable all Claude compat in Grok | Rejected — collateral damage to useful hitchhikes. |

---

## User stories

1. As operator on a **Grok-only** machine, I clone the private repo, run the Grok install
   entrypoint, and forge/rigor skills load from `~/.grok/installed-plugins/...`; `forge ls` works.
2. As operator on a **dual** machine, the same entrypoint installs native plugins **and** disables
   Claude-sourced forge/rigor in Grok so kit skills have a single native source.
3. As operator verifying, I run the check script and get exit 0 iff kit skill paths are
   Grok-native and none live under `~/.claude/`.
4. As operator reading README, Claude and Grok sections are parallel “install from this repo”
   stories; hitchhike is described as unsupported for Grok.
5. As operator who wants hitchhike back, I can reverse kit disables without reinstalling Claude.

---

## Architecture

```text
private repo (source of truth)
  forge/     →  grok plugin install ./forge --trust
                  →  ~/.grok/installed-plugins/<forge-…>/
  axiom/     →  grok plugin install ./axiom --trust   (plugin id: rigor)
                  →  ~/.grok/installed-plugins/<rigor-…>/
  forge/bin/forge  →  PATH (explicit floor; harness-neutral)

Hygiene (dual box, automated in install entrypoint):
  grok inspect --json
    → plugins with name ∈ {forge, rigor}
       AND path contains "/.claude/"
    → add those entries to ~/.grok/config.toml [plugins].disabled
       without disabling the Grok-native install of the same bare name
  other Claude-discovered plugins untouched

Verify (check entrypoint):
  kit skills (forge + rigor provides) source paths
    ⊆ Grok-native roots (installed-plugins, and any intentional Grok plugin roots)
  kit skills source paths ∩ paths under ~/.claude  =  ∅
```

### Duplication rules (locked — elegant hygiene)

| Rule | Detail |
|---|---|
| Scope of disable | **Only** plugins named `forge` or `rigor` whose **path** is under a Claude plugin tree (`/.claude/`). |
| Never | Disable all Claude compat; disable superpowers/github/etc.; delete Claude cache; uninstall Claude plugins. |
| Winner | Grok-native install is the **supported** kit source on Grok. |
| Targeting | Prefer **path-qualified / full plugin id** targeting so disabling hitchhike does **not** disable the native install of the same bare name. If inspect only exposes bare names, resolve by path before writing config. |
| Idempotent | Re-running install/hygiene does not stack duplicate `disabled` entries; safe when already clean. |
| Reversible | Document how to remove those `disabled` entries to restore hitchhike (unsupported but possible). |
| Skill dedup | Name-level dedup by the host is a fallback, not the design; **path policy in check script** is the contract. |

### Explicit floor (already true; reconfirm)

Harness-neutral dispatcher: `forge/bin/forge`. Conformance (from `forge/HARNESSES.md`):

1. `forge ls` prints ledger view  
2. `forge grill <id>` prints skill body + row  
3. `forge prd <non-go-id>` REFUSES with exit 1  
4. Auto-fire: **bonus**, not required for GO/ship of this PRD  

---

## Components to ship

| Piece | Role |
|---|---|
| `scripts/install-grok.sh` | Idempotent: install forge + rigor via `grok plugin install --trust` from repo paths; run kit-only hygiene; run verify; print PATH hint for `forge/bin`. |
| `scripts/check-grok.sh` | Closed loop: `grok inspect --json` (or equivalent); assert kit skill paths are Grok-native and not under `~/.claude`; non-zero exit on failure with actionable message. |
| README | Section **Grok (native)** twin of Claude new-machine; state hitchhike unsupported; point at scripts. |
| `forge/HARNESSES.md` | Add **Grok** row to capability matrix; note adapter = `grok plugin install` + install script; explicit floor yes; auto-fire unmeasured/bonus. |
| Optional one-liner in CLAUDE.md or learnings.md | Hitchhike ≠ install; dual boxes run `install-grok.sh`. |

### Install script behavior (normative)

Working directory: repo root (or script resolves repo root from its location, same pattern as
`check-plugins.sh`).

1. Require `grok` on PATH; clear error if missing.  
2. `grok plugin install "$ROOT/forge" --trust`  
3. `grok plugin install "$ROOT/axiom" --trust`  
4. Hygiene: disable Claude-path `forge`/`rigor` only (rules above).  
5. Invoke `check-grok.sh` (or inline same asserts); fail the install if check fails.  
6. Print: add `"$ROOT/forge/bin"` to PATH; remind ledger is outside the plugin
   (`init-ledger.sh` / `~/.claude/forge/IDEAS.md` — unchanged).  

### Check script asserts (normative)

Pass only if **all** hold:

1. At least one skill attributed to forge and one to rigor (or name sets covering the kit skill
   inventory) are present in inspect output.  
2. Every kit skill’s source `path` does **not** contain `/.claude/` (or `~/.claude` expanded).  
3. Every kit skill’s source `path` is under a Grok-native root (minimally
   `~/.grok/installed-plugins/`; allow other Grok plugin roots if install places them there).  
4. Optional soft warning (non-fatal): Claude-path forge/rigor still listed as discovered but
   disabled — OK. Fatal if they still contribute loaded skills.

Exact skill name inventory can be derived from inspect plugins’ `provides` or a fixed list
matching repo skills/commands; implementation plan picks one and locks it in tests if added.

---

## Verification plan (criterion 6 — closed)

| Check | How | Pass |
|---|---|---|
| Native install | Run `scripts/install-grok.sh` on a machine/session where Grok works | exit 0 |
| Path policy | `scripts/check-grok.sh` | exit 0; kit paths Grok-native only |
| Cold intent | Logic does not require Claude binaries or `~/.claude` to exist | script + check succeed when Claude tree absent (replicable with isolated HOME as in tracer) |
| Explicit floor | `forge ls`; `forge grill 23`; `forge prd <logged-or-grilled-id>` | ls/grill OK; prd REFUSE exit 1 |
| Dual hygiene | On dual box after install: inspect kit skill paths | no `~/.claude` kit skill paths |
| Non-regression | `bash forge/scripts/test_all.sh` | green (install scripts must not break forge gates) |

Auto-fire (5 prompts, rate note in HARNESSES) is **optional post-ship measurement**, not a
blocker.

---

## Risks and implementation notes

| Risk | Mitigation |
|---|---|
| `plugins.disabled` by bare name disables **both** hitchhike and native | Path- or full-id targeting; test on dual box before calling done |
| Grok copies on install → edits in repo do not live-reload | Document reinstall/`install-grok.sh` after pull; optional later sync helper |
| `grok plugin list` empty while inspect shows Claude plugins | Hygiene/check use **inspect --json**, not `plugin list` alone |
| Operator depends on hitchhike and runs check without install | Check fails closed with “run install-grok.sh” message |
| Config.toml edit is user-global | Surgical edits only to `disabled` for kit hitchhike ids; no rewrite of unrelated keys |

---

## Success criteria (ship #23)

1. `scripts/install-grok.sh` and `scripts/check-grok.sh` exist, documented, exit 0 on a clean
   native install.  
2. README has a Grok native install section that does not require Claude.  
3. HARNESSES.md lists Grok with explicit floor **yes** and adapter pointer.  
4. Dual-box after install: check-grok passes (no Claude kit skill paths).  
5. `forge/scripts/test_all.sh` still green.  
6. Ledger #23 can move to `shipped` with a dense Verdict when the above are evidenced.

---

## Implementation order (for writing-plans)

1. `check-grok.sh` (assert path policy; fail closed) — TDD against fixture or live inspect.  
2. Hygiene helper (disable Claude-path forge/rigor only; idempotent).  
3. `install-grok.sh` (install + hygiene + check).  
4. README + HARNESSES.md.  
5. Dual-box and/or isolated-HOME manual verification; `test_all` non-regression.  
6. Ledger → shipped when success criteria met.

---

## Open questions (resolved)

| Question | Resolution |
|---|---|
| Primary install surface? | **A now** — local `grok plugin install` from clone; B/C later; prefer C over B if ever. |
| Coexistence? | **Path-aware kit-only disable**; native wins; other hitchhikes kept. |
| Public marketplace? | No for MVP; repo private is fine. |
| Claude new-machine? | Unchanged; not blocked on public repo. |
| Approach? | **2** — scripted install + hygiene + check. |

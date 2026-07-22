# PRD: Partial marketplace + rigor-plugin rename

**Ledger ID:** 25  
**Tracer verdict:** go  
**Loop:** closed  
**Scope:** solo  
**Date:** 2026-07-22  
**Predecessor:** #24 KILL (full multi-surface rename); this is the surviving partial subset.

---

## Problem

The marketplace is named `claude-kit` while the kit already runs across harnesses (Claude Code, Antigravity; Grok/Codex ports planned). That name is a **brand lie**.

Separately, the rigor plugin is named `axiom`. On Grok’s official marketplace, `axiom` is already the **Axiom observability** product (axiomhq: logs, APL, SRE skills). Same string, different product → **install/search collision**.

A full rename (skill prefixes, repo path, ledger Project tags) was **killed** by tracer #24: residual after a partial id rename does not force a second migration. Skill names `axiom-*` have **zero exact overlap** with axiomhq skills (`axiom-sre`, `axiom-alerting`, …).

**This PRD ships only the partial fix:** new marketplace id + new rigor plugin id. Everything else stays.

---

## Audience and form

**Who:** the operator (you), now.  
**Form:** daily plugin identifiers (`forge@…`, `rigor@…`), marketplace registration, `scripts/sync.sh`, `scripts/check-plugins.sh` / `settings.snapshot.json` restore paths, and install instructions in README/CLAUDE.md.

Second-machine restore and future public install are deferred payoffs, not extra scope.

---

## Goals

1. Marketplace id is harness-neutral (no `claude` vendor in the name).
2. Rigor plugin id does not collide with Grok/xAI marketplace `axiom` (axiomhq).
3. `forge` plugin id stays `forge` (no collision observed; high muscle-memory value).
4. Skill dirs and frontmatter stay `axiom-*` (tracer-approved residual).
5. Repo path `~/dev/claude-kit` and ledger Project tags `claude-kit` stay (filter/history, not marketplace ids).
6. Post-migration: `check-plugins` OK, `test_all` green, `forge` CLI works, skills load under new fully-qualified ids.
7. Sequence: **before** idea #23 (Grok port) so the port does not install under dying ids.

---

## Locked names (design decision)

| Surface | Old | New | Notes |
|---|---|---|---|
| Marketplace | `claude-kit` | **`field-kit`** | Portable “field kit” across harnesses; no vendor string. |
| Rigor plugin | `axiom` | **`rigor`** | Purpose-named; no axiomhq collision. |
| Workflow plugin | `forge` | **`forge`** | Unchanged. |
| Fully-qualified ids | `forge@claude-kit`, `axiom@claude-kit` | **`forge@field-kit`**, **`rigor@field-kit`** | |
| Source directory | `./axiom` | **`./axiom`** | Directory path ≠ plugin id; leave as-is. |
| Skill names | `axiom-falsify`, … | **unchanged** | |
| Repo / local path | `~/dev/claude-kit` | **unchanged** | Path rename is #24-killed ceremony. |
| Ledger Project tags | `claude-kit` | **unchanged** | Tags are filters, not marketplace registration. |

### Alternatives considered (not chosen)

| Marketplace | Rigor plugin | Why not |
|---|---|---|
| `agent-kit` | `rigor` | Fine but vaguer; “agent” is overused. |
| `forge-kit` | `rigor` | Centers forge; undersells rigor as peer plugin. |
| `field-kit` | `proof` | `proof` overlaps ML “proofs” and is narrower than the skill set. |
| Keep `claude-kit` | `rigor` only | Fixes collision, leaves brand lie. |

**Recommendation locked for implementation:** `field-kit` + `rigor`. Change only if a hard conflict appears at install time (e.g. another local marketplace already named `field-kit`).

---

## User stories

1. As the operator, when I run `bash scripts/sync.sh`, I sync `forge@field-kit` and `rigor@field-kit`, not `*@claude-kit`.
2. As the operator, when I run `bash scripts/check-plugins.sh`, the living plan lists `forge@field-kit` / `rigor@field-kit` and agrees with live settings and installed plugins.
3. As the operator, when I browse Grok’s marketplace, installing **my** rigor kit is not the same id as axiomhq’s `axiom`.
4. As the operator, when I invoke skills, `axiom-falsify` etc. still trigger (skill names unchanged).
5. As the operator restoring a machine, README/CLAUDE.md tell me to `marketplace add` / `install …@field-kit` correctly.

---

## Deep modules (contracts)

These are the stable public interfaces. Migration is correct iff they hold.

### C1 — Marketplace manifest

`.claude-plugin/marketplace.json`:

- `"name": "field-kit"`
- Plugin entry formerly `axiom` becomes `"name": "rigor"` with `"source": "./axiom"` unchanged.
- Plugin entry `forge` unchanged.

### C2 — Living plan

`settings.snapshot.json`:

- `enabledPlugins`: `forge@field-kit`, `rigor@field-kit` (remove `*@claude-kit` entries for these two).
- `extraKnownMarketplaces.field-kit` with the same directory source path as today’s `claude-kit` entry (still `/Users/berkcalisir/dev/claude-kit` or equivalent).
- Remove old `claude-kit` marketplace key once live is migrated (no dual registration left as the end state).

### C3 — Sync

`scripts/sync.sh`:

- Default `PLUGINS=(forge rigor)` when no args.
- Install/uninstall fully-qualified `${p}@field-kit`.
- Comments/prose in the script refer to `field-kit`, not `claude-kit`.

### C4 — Root `plugin.json` (if used)

Repo-root `plugin.json` `"name"` becomes `field-kit` if it currently mirrors the marketplace name.

### C5 — Live runtime (operator machine)

End state:

- `~/.claude/settings.json` matches the living plan (field-kit enables).
- `known_marketplaces.json` registers `field-kit` (directory source).
- `installed_plugins.json` has `forge@field-kit` and `rigor@field-kit`.
- Old `forge@claude-kit` / `axiom@claude-kit` uninstalled (bare-name uninstall pitfall: always use fully-qualified ids; verify `installed_plugins.json` after).

### C6 — Accept suite (criterion 6 — closed loop)

All must pass after migration; agent-verifiable:

```bash
bash scripts/check-plugins.sh          # exit 0
bash forge/scripts/test_all.sh         # all green
bash forge/bin/forge ls                # works (ledger view)
# skills present under new plugin cache path, e.g.:
#   ~/.claude/plugins/cache/field-kit/rigor/<ver>/skills/
#   ~/.claude/plugins/cache/field-kit/forge/<ver>/skills/
```

No runtime path under `cache/claude-kit/` for these two plugins in the end state.

---

## Migration procedure (implementation order)

Execute as one sitting; git makes repo edits reversible. Live Claude state needs careful ordering.

1. **Repo edits first** (manifests, snapshot, sync, prose).
2. **Register** new marketplace: `claude plugin marketplace add` path (or rename registration per Claude’s CLI — if add-under-new-name is required, add `field-kit` then remove `claude-kit` after install).
3. **Install** `forge@field-kit` and `rigor@field-kit` with fully-qualified ids.
4. **Enable** in live settings (or rely on snapshot → copy intent).
5. **Uninstall** `forge@claude-kit` and `axiom@claude-kit` (fully-qualified; verify JSON).
6. **Refresh** `settings.snapshot.json` if live drifted; run `check-plugins` until OK.
7. **Sync smoke:** `bash scripts/sync.sh` then confirm cache under `field-kit/`.
8. **Test:** `bash forge/scripts/test_all.sh`.

### Half-state failure modes (must not ship)

| Failure | Symptom | Guard |
|---|---|---|
| Snapshot updated, live not | check-plugins DRIFT | Do not stop until check-plugins OK |
| Live enabled, not installed | BROKEN zero skills | install then re-check |
| Uninstall by bare name | wrong plugin removed | always `plugin@marketplace`; verify installed_plugins.json |
| Prose still says `@claude-kit` | restore instructions lie | grep accept step below |

### Grep accept (no old runtime ids in load-bearing files)

```bash
# Must find zero hits in runtime files (prose historical notes in learnings.md may mention old ids as history):
grep -n 'claude-kit\|axiom@claude-kit\|@claude-kit' \
  .claude-plugin/marketplace.json plugin.json settings.snapshot.json scripts/sync.sh
# expect empty
```

Historical entries in `learnings.md` / killed ledger rows may retain old names as *history*; do not mass-rewrite learnings for purity. **Do** update operational instructions in README.md and CLAUDE.md.

---

## Prose / docs in scope

Update install and maintenance instructions:

| File | What to change |
|---|---|
| `README.md` | marketplace name, `install forge@field-kit`, `install rigor@field-kit`, setup paths |
| `CLAUDE.md` | any `claude-kit` / `axiom@claude-kit` operational references |
| `scripts/sync.sh` | comments + `@field-kit` + default plugins |
| `settings.snapshot.json` | living plan keys |
| `forge/HARNESSES.md` | if it names the marketplace |

### Explicitly out of prose-rewrite scope

- `learnings.md` historical incident writeups (optional one-line “now field-kit” only if touching that section).
- `IDEAS.md` Project column values and killed-row text.
- Test fixtures that use `claude-kit` as a **Project tag** string (`test_view.sh`, etc.) — that is a tag, not the marketplace id.
- Skill bodies under `axiom/skills/**` (no renames).

---

## Out of scope (YAGNI)

- Renaming skill prefixes (`axiom-falsify` → …).
- Renaming directory `axiom/` → `rigor/`.
- Renaming git repo or `~/dev/claude-kit` path.
- Rewriting ledger Project tags.
- Grok/Codex port packaging (#23, #9) — **after** this ships.
- Monetization (#12).
- Dual-marketplace compatibility shims (no forever-alias of `claude-kit`).

---

## Implementation notes

- **solo** — no Antigravity research artifact; no handoff.
- Prefer one PR/commit series: repo rename files → live reinstall → verify.
- `sync.sh` uninstall+install is the known way to refresh cache (learnings 2026-07-13).
- Plugin uninstall resolves by bare name if mis-invoked — always fully-qualified (learnings).
- Tracer did **not** require choosing names for GO; this PRD locks them so implementation is not a naming debate mid-diff.

---

## Success criteria (ship when all true)

1. `bash scripts/check-plugins.sh` → OK.  
2. `bash forge/scripts/test_all.sh` → all green.  
3. `bash forge/bin/forge ls` works.  
4. No `forge@claude-kit` / `axiom@claude-kit` in live enabled/installed.  
5. `forge@field-kit` and `rigor@field-kit` installed and enabled.  
6. Skill dirs still named `axiom-*` and load from `cache/field-kit/rigor/…`.  
7. README/CLAUDE operational install lines say `@field-kit` / `rigor`.  
8. Ledger row #25 → `shipped` with dense verdict.

---

## Risks

| Risk | Mitigation |
|---|---|
| Claude CLI cannot “rename” marketplace in place | Add `field-kit`, install, then remove old marketplace registration |
| Stale cache serves old skills | `sync.sh` after id change |
| Operator has project-local enables of old ids | Out of check-plugins scope; grep `~/.claude` / project `.claude` if skills missing |
| Name `field-kit` already taken on machine | Fall back to `field-kit-berk` or `bk-field-kit` — only if install fails |

---

## Open questions

**None load-bearing.** Names are locked above. If you reject `field-kit` / `rigor`, change this PRD before implementation — do not improvise mid-migration.

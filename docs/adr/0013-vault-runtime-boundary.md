# 0013 — Vault Runtime Boundary & Script Home Consolidation

**Status:** Accepted

## Context

ADR-0010 established the Obsidian Vault Bridge and rejected symlinking (Option C) to preserve "self-contained standalone portability if opened on another machine without field-kit." It did not say which capabilities that portability covers, and the implementation answered the question by accident.

`plugins/vault/scripts/` holds 16 Python modules. `projection.py` names 8 of them plus 3 SQL migrations for export to `<vault>/.understory/scripts/`. The exported set is exactly the subtree import-closed over `graphify_common.py`. A vault without field-kit therefore has lint, graph analysis, horizon scanning, indexing, and principle extraction, and has no semantic search, no note CRUD, no ingest, and no `today`/`debrief`. Half the durability promise is kept and no record says which half was intended.

A second script home exists that field-kit does not own. `<vault>/90_Meta/scripts/` holds `agent_grill.py` (238 lines), the `srs/` package (1,801 lines across `fsrs.py`, `db.py`, `cas_validator.py`, `latex_render.py`), `anki_local_sync.py` (171), `dashboard.py` (535), `vault_ingest.py` (393), `paper_ingest.py` (138), and `batch_ingest_slides.py` (64). Tallying runtime references across the 23 vault `SKILL.md` files: 25 name `vault_cli.py`, 13 name `srs.sqlite`, 6 name `leech_triage_queue.json`, 4 name `agent_grill.py`, 1 names `anki_local_sync.py`. The second-most-referenced runtime in the plugin sits outside the SSOT, the projection manifest, `bin/sync-vault-scripts --check`, and `bin/check-vault`. Its 46 tests pass and no field-kit gate counts them.

`vault_ingest.py` in the vault is a 27-line-divergent fork of `plugins/vault/scripts/vault_ingest.py`, which was deleted at HEAD. ADR-0010 §2 ordered exactly this file retired; the order was never executed. Neither `vault_ingest.py`, `paper_ingest.py`, `batch_ingest_slides.py`, nor `dashboard.py` is referenced by any caller in either repository or named in any Markdown file in the vault, including `90_Meta/Vault Operating Protocol.md`.

`.understory/AGENTS.md` describes itself as the machine layer and links to `<vault>/AGENTS.md` as "the master vault contract." That file does not exist. The phrase "Clean Machine Seam" appears nowhere in the vault. ADR-0011 cites "Vault Contract Rule 4" and "Rule 5" as the binding constraint on a retirement decision. `.understory/AGENTS.md` carries three unnumbered "Machine Invariants," one of which is "Clean Seams," and documents `scripts/` as holding three modules while the projection ships eleven.

`.understory/scripts/` is fully git-tracked in the vault, including `conflict_detectors.py`, `conflict_ledger.py`, and `conflict_render.py`, which field-kit has already deleted. The vault also commits `knowledge_graph.json` (2.1 MB), `conflicts.json` (151 KB), and `srs.sqlite` (binary, rewritten on every review). `.gitignore` excludes only `principles.sqlite` and `logs/`.

## Decision Drivers

- The durability guarantee must name a capability, not a file count, or it will be re-litigated at every addition to the projection.
- Daily recall is the vault's most-exercised loop (`Vault Operating Protocol` Stage 3) and must survive any relocation of its engine.
- A subsystem that skills reference 18 times must be under test by a gate field-kit runs.
- ADR-0001 forbids third-party dependencies in cannibalized code. `dashboard.py` is the sole `rich` importer in either home.
- An ADR may not rest on a rule whose document does not exist.
- Regenerable output and irreplaceable state have opposite version-control needs and are currently treated identically.

## Considered Options

| Option | Pros | Cons |
|--------|------|------|
| **A (Capability boundary: audit + review projected, authoring not; FSRS moves to SSOT and is projected back)** | One script home for everything under test. Stage 3 keeps working from a field-kit-less vault. Durability stated as a capability, so future additions have a rule to apply. | Projection grows by roughly 1,300 lines. `dashboard.py` is stranded outside CI. |
| **B (Freeze the projection at the current 8 files literally)** | Zero code movement. | Seam 1 stays open by design: 18 skill references keep pointing at an ungated home. |
| **C (Full durability: project the entire runtime)** | Strongest standalone guarantee. | Doubles the sync surface to protect a machine that does not exist. |
| **D (Drop the projection and the sync guard entirely)** | Removes a subsystem. | Discards a working drift guard and contradicts ADR-0010 without replacing it. |

## Decision

**Chosen: Option A** — the vault's standalone guarantee is a capability boundary, not a file list: a field-kit-less vault can audit itself and run daily review, and cannot author.

1. **Audit Floor.** `EXPECTED_SYNC_FILES` is the projected capability set, admitting modules that serve audit or review and excluding modules that serve authoring. The current 8 modules plus 3 migrations are the floor; the FSRS subtree joins them.

2. **Script Home consolidation.** `srs/`, `agent_grill.py`, and `anki_local_sync.py` move from `<vault>/90_Meta/scripts/` into `plugins/vault/scripts/`. All are stdlib-only. They join `EXPECTED_SYNC_FILES`, so `Vault Operating Protocol` Stage 3 becomes `python3 .understory/scripts/agent_grill.py`.

3. **Rump retirement.** `vault_ingest.py` (executing ADR-0010 §2), `paper_ingest.py`, and `batch_ingest_slides.py` are deleted. `dashboard.py` remains in `90_Meta/scripts/` as a human convenience outside the SSOT; its `rich` dependency bars it from field-kit under ADR-0001.

4. **The Vault Contract is `.understory/AGENTS.md`.** Its Machine Invariants are numbered, its `scripts/` listing corrected, and the dead link to `<vault>/AGENTS.md` removed. ADR-0011's Rule 4 and Rule 5 citations are repointed there. No second governance file is created.

5. **Version control split.** Projected scripts stay tracked, so a fresh clone is runnable. `knowledge_graph.json` and `conflicts.json` are gitignored as regenerable output. `srs.sqlite` stays tracked: it is irreplaceable review history, not derived state. The three stale conflict modules are `git rm`'d.

## Consequences

**Positive:**
- One script home under one test gate. The 18 skill references to `srs.sqlite`, `agent_grill.py`, and `anki_local_sync.py` resolve into the SSOT.
- Stage 3 daily recall runs from a field-kit-less vault for the first time, because the engine is now projected rather than merely resident.
- ADR-0010's unexecuted retirement order is discharged, and roughly 595 lines of unreferenced ingest code leave the vault.
- Future projection questions have a rule instead of a precedent.

**Negative:**
- `bin/check-vault` drops from 140 tests to 116, not the 140 first estimated: `test_regressions.py` imports `dashboard` at module scope, so 4 of its 21 tests and all 3 of `test_dashboard.py` stay behind with the TUI. The floor of 100 still clears.
- `dashboard.py` keeps 7 tests that no gate runs. It is retained on a human's judgment that a 535-line TUI should not be deleted on the strength of a grep.
- The projection grows by roughly 1,300 lines, so `bin/sync-vault-scripts --check` covers more surface and takes longer.
- `srs.sqlite` stays tracked, so every review session produces a binary diff.

**Neutral:**
- `leech_triage_queue.json` is created lazily by `agent_grill.py` at lapses ≥ 3. Its absence reflects 1 review and 0 lapses on record, not drift; the six skill references are correct as written.
- `20_Concepts/`, the note corpus, and all human Markdown are untouched.

**Amendment, 2026-09-21. Loader and contract are two files.** §4 said "no second governance file is created," and since this record landed on 2026-09-15 the vault has had no root instruction file at all. The consequence was measured, not inferred. Claude Code loads a subdirectory `AGENTS.md` only when the Read tool opens a file inside that subdirectory, so the Contract's rules on `20_Concepts/` and on the machine seam were never in context while an agent worked in `20_Concepts/`. Nothing in a cold vault session named `core:flow` either. The fix keeps §4's intent and splits its wording. The Contract stays `.understory/AGENTS.md`, the single text of the rules. A root `AGENTS.md` under fifteen lines is its loader. It states identity, routes to `core:flow`, names the verify gate, carries the one rule that applies to every note (Clean Machine Seam), and points at the Contract with the branch condition in its leading words. A root `CLAUDE.md` holds `@AGENTS.md` and nothing else. `.claude/rules/concepts.md` scopes Propose-Before-Mutate to `20_Concepts/**` so it loads when a file there is read. No rule is written twice at full length; the loader points, the rule file quotes one sentence and cites the Contract section. The same measurement found that `CLAUDE.md` files reading `See AGENTS.md.` in field-kit and five stamped projects loaded nothing, because a prose mention neither imports the file nor leaves native `AGENTS.md` loading enabled. `bin/check-agent-rules` now fails on that shape, and `verify.yml` runs it.

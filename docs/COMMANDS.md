# Global Command Map: field-kit, understory, and Obsidian Vault

Reference map of every user-runnable terminal command across:
1. Global `PATH` binaries (`~/.local/bin/`)
2. `field-kit` (`~/dev/field-kit`)
3. `understory` (`~/dev/understory`)
4. `Obsidian Vault` (`~/Documents/Obsidian Vault`, symlinked to `~/Vaults/Obsidian Vault`)

Note: When running from a non-vault directory inside an agent harness protected by `fk-guard` Seatbelt (`sandbox-exec`), direct shell access to `Obsidian Vault` is blocked (`Operation not permitted`). From your own terminal, all commands below run directly.

---

## 1. Global PATH Commands (`~/.local/bin/`)

| Command | Target | Purpose |
|---|---|---|
| `understory` | `understory_entrypoints:cli_main` | Main vault CLI (`index`, `graph`, `lint`, `note`, `search`, `provenance`, `ingest`, `today`, `debrief`) |
| `understory-sync` | `understory_entrypoints:sync_main` | Project and check `<vault>/.understory/scripts/` parity against `~/dev/understory/scripts/` |
| `understory-mcp` | `understory_entrypoints:mcp_main` | Stdio MCP server (`field-kit-vault`: 7 read-only vault tools) |
| `fk-run` | `~/dev/field-kit/bin/fk-run` | Cross-harness plugin script runner (`fk-run <plugin\|bin> <relpath> [args...]`) |

(Note: `~/.local/bin/fk-plugins` is currently a stale symlink pointing to a removed `bin/fk-plugins` target.)

---

## 2. `field-kit` (`~/dev/field-kit`)

Run from `~/dev/field-kit` as `bin/<cmd>` (or anywhere via `fk-run bin <cmd>`).

### 2.1 Setup, Harnesses & Security Guards

| Command | Options / Subcommands | What it does |
|---|---|---|
| `bin/setup-global` | `[--check] [--home PATH] [--root PATH]` | Symlink `rules/global.md` -> `~/.claude/CLAUDE.md`, `bin/fk-run` -> `~/.local/bin/fk-run`, Antigravity plugin/skills, and sync `field-kit-vault` in `mcp_config.json` (`--check` reports drift without writing) |
| `bin/setup-claude-sandbox` | `[--dry-run \| --apply] [--template PATH] [--target PATH]` | Preview or merge Claude Code Seatbelt sandbox settings into `~/.claude/settings.json` |
| `bin/setup-codex` | `--home PATH --source-root PATH --plugins core,vault (--write \| --check)` | Install or verify skills and hooks for a Codex home |
| `bin/claude-profile` | `dev [PATH] [--all]` \| `productivity\|personal\|prod [PATH] [--all]` \| `disable-canva-zoom` \| `status [PATH]` \| `list` | Switch Claude Code MCP profiles per project or globally |
| `bin/build-fk-guard` | `(no args)` | Compile `guards/fk-guard` release binary into `bin/fk-guard` and run `doctor` |
| `bin/fk-guard` | `doctor` \| `cmd` \| `file-ops` \| `subagent` \| `syntax` \| `tool-monitor` \| `stop-check` \| `session-start` | Rust hook binary (`doctor` checks regex patterns and Seatbelt; other subcommands read hook JSON on stdin) |
| `bin/fk-sandbox` | `[--plan ID --role ROLE] [--allow-write PATH] [--deny-write PATH] [--deny-read PATH] [--repo-root DIR] [--no-net \| --allow-net] [--allow-local-bind] [--allow-git-auth] [--allow-api-keys] [--no-tmp] [--print-profile] -- <cmd...>` | Run a command inside a compiled macOS Seatbelt profile |
| `bin/fk-box` | `[--runtime auto\|container\|docker] [--image IMG] [--workspace DIR] [--workdir DIR] [--read-only] [--no-net \| --allow-net] [--cpus N] [--memory 2G] [--mount-ro H:G] [--mount-rw H:G] [-e K=V] [-it] [--print-cmd] -- <cmd...>` | Run untrusted workloads in an ephemeral Tier B Linux microVM/container |

### 2.2 Verification & CI Gates

| Command | Options | What it checks |
|---|---|---|
| `bin/check-manifests` | `(no args)` | Marketplace JSON resolves to real plugins |
| `bin/check-intake` | `[--base REF]` | New skills/plugins enter through `plugins/shelf/` or carry promotion records |
| `bin/check-hooks` | `(no args)` | All hook commands resolve and are executable; Claude/Antigravity parity holds |
| `bin/check-evals` | `[--run] [--trace-dir DIR] [--evidence-dir DIR]` | Lint routing eval cases (or run/replay Claude routing traces) |
| `bin/check-reachable` | `(no args)` | Every deferred skill is reachable from `AGENTS.md` or active skills |
| `bin/check-routable` | `(no args)` | Every always-on skill in enabled plugins is routable |
| `bin/check-provenance` | `(no args)` | Text-derived skill provenance, universal links, and `openai.yaml` parity |
| `bin/check-skill-cli` | `[PATH ...]` | Compare documented skill CLI commands against script `argparse` ASTs |
| `bin/check-core` | `(no args)` | Run core library, delegate, `how`, and `writing-plans` Python unit suites |
| `bin/check-template` | `(no args)` | Verify `plugins/factory/template/` links |
| `bin/check-agent-rules` | `[--repo-only]` | Verify `AGENTS.md`/`CLAUDE.md` pointers, size ceilings, and global links |
| `bin/check-prose` | `[--base REF] [--warn-only] [PATH ...]` | Mechanical Markdown prose checks (dashes, curly quotes, emoji, AI tells) |
| `bin/check-notice` | `(no args)` | Verify `NOTICE` matches upstream license ledger and plugin provenance |
| `bin/check-film` | `(no args)` | Run `plugins/studio` film CLI unit/syntax checks (`FIELD_KIT_FILM_INTEGRATION=1` for integration) |
| `bin/fk-eval` | `budget [--update] [--baseline PATH]` \| `task-lint [DIR]` \| `route [--model haiku] [--no-cache]` \| `ablation --arm SPEC [--tasks DIR] [--epochs 3] [--k 1] [--auth-mode auto\|bare\|oauth] [--use-box] [--agent-image IMG] [--no-cache] [--dry-run]` | 3-tier eval runner (context budget ratchet, Harbor lint, routing, ablation) |

### 2.3 Workspaces, SDD Plans, Evals & Media Wrappers

| Command | Options / Subcommands | What it does |
|---|---|---|
| `bin/fk-run` | `[--print-cmd \| --path] <plugin\|bin> <relpath> [args...]` | Portable dispatcher resolving `${CLAUDE_PLUGIN_ROOT}` or repo `plugins/<plugin>/` |
| `bin/field-kit` | `[new] <directory>` | Stamp a new project from `plugins/factory/template` (alias for `plugins/factory/stamp`) |
| `bin/stamp.sh` | `[new] <directory>` | Standalone/remote project stamper |
| `bin/worktree-new` | `<branch> [--dir DIR] [--base HEAD]` | Create an isolated git worktree workspace |
| `bin/finish-branch` | `[--action merge\|pr\|keep\|discard] [--base REF] [--skip-tests] [--test-cmd CMD] [--plan PATH] [--skip-plan-close]` | Verify, integrate/PR/clean up a branch and close SDD plan |
| `bin/fk-revert` | `--plan SLUG [--task N] [--phase P] [--base REF] [--dry-run] [--allow-dirty] [--plan-file PATH] [--repo DIR]` | Revert commits matching `Plan:` / `Task:` / `Phase:` trailers |
| `bin/fk-trace` | `<PLAN_ID> [--json] [--state DIR]` | Report recorded sub-agent spawns per role from trace ledger |
| `bin/fk-today` | `[understory today args...]` | Swap advisory + `exec understory today` |
| `bin/fk-debrief` | `[understory debrief args...]` | `exec understory debrief` |
| `bin/extract-media` | `[source] [--output-dir DIR] [--mode text\|technical] [--threshold N] [--probe] [--json]` | Workbench media/PDF/transcript extractor (delegates to `understory/scripts/extract_media.py`; respects `UNDERSTORY_ROOT`) |
| `bin/film` | `manual \| doctor \| setup \| init DIR \| look DIR \| render DIR [--out FILE.mp4] [--fps N] [--workers N] [--timeout N] [--force]` | HTML/MP4 motion-graphics renderer (`plugins/studio/scripts/film.mjs`) |
| `bin/fetch-benchmarks` | `[--out DIR]` | Fetch model benchmark data to `$STATE/benchmarks` |
| `bin/mine-routing-evals` | `[--projects-dir DIR] [--since YYYY-MM-DD] [--limit 50] [--dry-run] [--drafts-dir DIR]` | Harvest routing friction events from Claude transcripts |
| `evals/model-trials/trial` | `[--vault PATH]` + `next --task T --model M --effort E [--force]` \| `submit ITEM --pick N --model M --effort E [--seconds S]` \| `grade` \| `answer ITEM --pick N --model M --effort E [--seconds S]` \| `note --task T --model M --effort E --outcome O [--checker C] [--detail TXT]` \| `report [--json]` | Record/score model canary and real-work error trials in `<vault>/.understory/experiments/model-trials/` |

### 2.4 Plugin Skill Scripts (`fk-run <plugin> <relpath>`)

- **Core (`fk-run core ...`):**
  - `skills/flow/scripts/inventory [--full] [--plugin NAME] [--cost] [--harness claude\|codex]`
  - `skills/writing-plans/scripts/delta-spec validate <slug> [--root DIR]` | `archive <slug> [--root DIR] [--date YYYY-MM-DD]`
  - `skills/delegate/scripts/plan-file <PLAN.md> [--close \| --force-close --reason TEXT]`
  - `skills/delegate/scripts/board <PLAN.md> <ROLE> <MESSAGE...>`
  - `skills/delegate/scripts/task-brief <PLAN_FILE> <TASK_NUMBER> [OUTFILE]`
  - `skills/delegate/scripts/review-package <PLAN_FILE> <BASE> <HEAD> [OUTFILE]`
  - `skills/delegate/scripts/integrate-task <task_ref> [--base REF]`
  - `skills/delegate/scripts/sdd-workspace <PLAN_FILE>`
  - `skills/brainstorming/scripts/start-server.sh` | `stop-server.sh`
- **Craft / Design / Meta / Studio / Shelf:**
  - `fk-run craft skills/how/scripts/codekb [--repo DIR] [--json] [--refresh] [--read-notes] [--write-notes [PATH]]`
  - `fk-run craft skills/bug-fix/scripts/find-polluter.sh`
  - `fk-run design skills/design/scripts/{measure-type,measure-motion,check-states,capture-motion,collect-awards}.mjs` and `selftest.sh`
  - `fk-run meta skills/onboard/scripts/profile [PATH] [--write] [--json]`
  - `fk-run meta skills/plugin-review/scripts/plugin_review.py [TARGET] [--layers all] [--plugin-name NAME] [--repo-root DIR] [--usage-window DAYS] [--no-antigravity] [--always-on-ceiling 1000] [--no-strict] [--json [PATH]]`
  - `fk-run studio scripts/compile-brief <brief.md>` | `scripts/inspect-image <image>` | `scripts/film.mjs ...`
  - `fk-run shelf skills/pr-ops/scripts/pr-wait [PR] [--repo OWNER/NAME] [--until green\|ready\|any-change] [--interval 20]`
- **Vault plugin helpers (`fk-run vault ...`):**
  - `fk-run vault skills/ingest/scripts/fetch_transcript.py [SOURCE] [--probe] [--asr] [--model base.en] [--download-model] [--lang CODE] [--vault DIR] [--folder Sources] [--out PATH] [--max-chars 500] [--max-seconds 45] [--force] [--json]`
  - `fk-run vault skills/learn/scripts/model_trial ...` (wrapper to `evals/model-trials/trial`)
  - `fk-run vault skills/learn/scripts/render_3b1b.py {decision-boundary,loss-landscape,function-plot,distribution,basis-transform,bayes-area} -o OUT [-t TITLE] [--svg]`
- **Research (`fk-run research skills/<skill>/scripts/<script>.py`):**
  - `paper-lookup`: `arxiv_atom.py`, `jats_to_text.py`, `openalex_abstract.py`, `paginate.py`
  - `literature-review`: `search_databases.py`, `doi_to_bibtex.py`, `extract_metadata.py`, `format_bibtex.py`, `check_references.py`, `validate_citations.py`, `validate_manifest.py`, `verify_citations.py`, `verify_quotes.py`, `generate_pdf.py`
  - `peer-review`: `validate_review_intake.py`, `generate_review_scaffold.py`, `select_reporting_guidelines.py`, `audit_citations.py`, `audit_statistics_reproducibility.py`, `lint_causal_claims.py`, `lint_review.py`, `validate_claim_evidence.py`
  - `publish`: `query_template.py`, `customize_template.py`, `export_plan.py`, `figure_export.py`, `image_metadata.py`, `palette_audit.py`, `style_presets.py`, `style_preview.py`, `validate_format.py`
  - `quant`: `capability_manifest.py`, `tabular_profile.py`, `eda_analyzer.py`, `missingness_leakage_audit.py`, `assumption_checks.py`, `power.py`, `simulate_power.py`, `doe_designs.py`, `randomization.py`, `distribution_sensitivity.py`, `convert_units.py`, `audit_units.py`, `check_plausibility.py`, `propagate_uncertainty.py`, `uncertainty_budget.py`, `format_result.py`, `image_inspector.py`, `sequence_inspector.py`

---

## 3. `understory` (`~/dev/understory`)

### 3.1 Main Global CLIs

- **`understory`** (`scripts/vault_cli.py`, run from anywhere with `--vault PATH` or inside vault):
  - `understory index [--vault DIR] [--force] [--foreground] [--json]`
  - `understory graph [--vault DIR] [--html [PATH]] [--json]`
  - `understory lint [--vault DIR] [--fix] [--doc FILE] [--json]`
  - `understory note create FILE [--title T] [--tags CSV] [--aliases CSV] [--body TXT] [--agent ID] [--session UUID] [--session-note LINK] [--summary TXT] [--vault DIR] [--no-index] [--json]`
  - `understory note read FILE [--json]`
  - `understory note set FILE --key K --val V [--vault DIR] [--no-index] [--json]`
  - `understory note links FILE [--vault DIR] [--json]`
  - `understory search <query> [--vault DIR] [--top-k 5] [--min-score 0.25] [--no-auto-index] [--expand-graph] [--graph-depth 1] [--json]`
  - `understory provenance FILE --agent ID --session UUID [--note LINK] [--summary TXT] [--json]`
  - `understory ingest <input> [-o DIR] [--attachments-dir DIR] [-t 50] [--dpi 200] [--force-ocr] [--mode text\|technical] [--force] [--agent ID] [--session UUID] [--session-note LINK] [--summary TXT] [--vault DIR] [--no-index] [--json]`
  - `understory today [--vault DIR] [--date YYYY-MM-DD] [--vitality-physical 4.0] [--vitality-mental 3.0] [--waking 08:30] [--force] [--json]`
  - `understory debrief [--vault DIR] [--date YYYY-MM-DD] [--completed TXT] [--learnings TXT] [--pursuit PATH] [--milestone TXT] [--json]`
- **`understory-sync`** (`bin/sync-vault-scripts`):
  - `understory-sync [--check \| --write] [--prune] [--vault PATH]` (exits `0` clean, `1` drift, `2` unreachable/no vault on `--check`)
- **`understory-mcp`** (`scripts/mcp_server.py`):
  - Stdio JSON-RPC 2.0 server (`vault_retrieve_evidence`, `vault_study_feedback`, `vault_query_decisions`, `vault_search`, `vault_get_concept`, `vault_query_principles`, `vault_health_summary`)

### 3.2 Repo Gates, Packaging & Setup (`~/dev/understory`)

- `bin/check-vault [--env]` (uses `~/.understory-venv/bin/python` or `UNDERSTORY_PY`; runs all `scripts/tests/`)
- `bin/sync-vault-scripts` (same as `understory-sync`)
- `~/.understory-venv/bin/python scripts/template_builder.py --output DIR [--zip FILE.zip]` (builds Turkish starter vault)
- `~/.understory-venv/bin/python scripts/vault_config.py migrate --vault DIR [--write]` (migrates `owner_defaults.json` into `.understory/vault_config.json`)
- `~/.understory-venv/bin/python scripts/vault_setup.py {install,check,onboard,status} [--vault DIR] [--answers FILE\|-] [--json]`

---

## 4. `Obsidian Vault` (`~/Documents/Obsidian Vault`)

Inside the vault, `understory-sync --write` projects 124 runtime files into `.understory/scripts/` so you can run all vault engines locally with `python3 .understory/scripts/<script>.py ...` (or `~/.understory-venv/bin/python` for semantic/fastembed/pygments paths). Every script below also runs directly from `~/dev/understory/scripts/` with `--vault "<vault_path>"`.

### 4.1 Study Engine & Dashboard (`study_cli.py`, `applet_cli.py`, `study_server.py`, `dashboard_launchd.py`)

Run `python3 .understory/scripts/study_cli.py <subcommand> [--vault DIR] [--now TS] [--json] [--seed 0]`:
- **Daily study loop:**
  - `sync` (sync concepts, `srs-begin` cards, `srs-problem-begin` problems, concept links)
  - `plan [--minutes N] [--force \| --no-force]`
  - `compose [--mode auto\|request\|exam\|sort] [--minutes N] [--force \| --no-force] [--anchor NOTE] [--slots CSV] [--per-slot 1] [--rounds 1] [--pursuit ID] [--deck PREFIX] [--limit N]`
  - `review [--session ID] [--minutes N] [--force \| --no-force]` (interactive terminal card review)
  - `sort [--deck PREFIX] [--limit N]` (interactive new-card sorting: `k`/`j`)
  - `session [--id ID]`
  - `grade --session S --item ID [--verdict JSON \| --rating 1..4] [--rationale TXT] [--rubric R] [--confidence F] [--latency-s F] [--bundle-latency-s F]`
  - `override --grade ID --rating 1..4 [--note TXT]`
  - `commit --session ID`
- **Diagnostics, planning & telemetry:**
  - `cockpit [--minutes N] [--force \| --no-force]`
  - `radar [--pursuit ID]`
  - `ledger [--date YYYY-MM-DD]`
  - `actuals [--date YYYY-MM-DD]`
  - `day [--date YYYY-MM-DD]`
  - `why (--item ID \| --grade ID)`
  - `readiness --pursuit ID [--from D] [--to D]`
  - `weights [--confirm]`
  - `repair-review-times [--apply] [--threshold-seconds 600]`
  - `serve [--host 127.0.0.1] [--port N] [--no-open]` (starts Study Dashboard web UI)

Related study/dashboard CLIs in `.understory/scripts/`:
- `applet_cli.py`: `import FILES... [--applet gre-awa]` | `list [--status ungraded\|graded] [--kind K] [--limit 50] [--full]` | `show ID` | `grade ID [--score F] [--verdict V] --notes TXT [--grader G] [--force]` (all take `--vault DIR`)
- `dashboard_launchd.py`: `{plist,install,start,stop,restart,status,uninstall} [--vault DIR] [--port N] [--python PY]`
- `agent_grill.py`: `[--sync] [--stats] [--random] [--count 10] [--deck SUBSTR] [--leeches] [--min-lapses 2] [--unsuspend ID] [--unsuspend-all] [--dashboard] [--vault DIR]`
- `anki_local_sync.py`: `[--dry-run] [--dump-tsv FILE] [--dir 20_Concepts] [--vault DIR]`

### 4.2 Understory Ops, Evidence, Debrief & Point Events (`understory_cli.py`)

Run `python3 .understory/scripts/understory_cli.py <subcommand> [--vault DIR] [--json]`:
- `doctor` | `backup` | `verify-backup <snapshot>`
- `decisions [--query Q] [--status accepted\|proposed\|superseded\|unresolved] [--limit 20]`
- `retrieve --query Q [--method exact\|semantic\|auto\|hybrid] [--top-k 5]`
- `feedback [--session ID \| --card ID \| --concept PATH]`
- `evidence [--mode wake\|weekly\|reentry] [--from YYYY-MM-DD] [--to YYYY-MM-DD]`
- `point (--kind KIND --at TIME \| --span START END)`
- `debrief <action>` where `<action>` is one of:
  - `prefill`, `prefill-write`, `rest [--phase wake\|midday]`, `confirm-voice --id N --confirmed [--text TXT]`, `ack-voice-issues --confirmed [--kind K --id N]`, `rationalize --date D --pattern P --counter-evidence E`, `confirm-rationalization --id N --confirmed`, `question --date D --fact F --missing-signal S`, `resolve-question --id N`, `freeze-metric --date D --passes N --duration-seconds N --contradictions N`, `memory`, `voices [--min-sessions N]`, `voice-session --date D --surface S --voice V --peak-level N [--fun 1..5] [--flags N] [--praise] [--cast-offered CSV --cast-rank N]`

### 4.3 Pulse Daemon, Biometrics & Telemetry Sync

- `pulse_daemon.py {init,run,plist,install,uninstall,status,relabel} --vault DIR [--config FILE] [--output FILE] [--python PY] [--apply] [--json]`
- `ingest_biometrics.py [--source SQLITE] [--vault DIR] [--stats] [--dry-run]`
- `telemetry_sync.py [--sync] [--stats] [--correlations] [--json] [--infer [DATE]] [--days 7] [--vault DIR]`

### 4.4 Knowledge Graph, Lint, Horizon, Media & Notifications

- `vault_cli.py ...` (projected copy of `understory` CLI; all `index`, `graph`, `lint`, `note`, `search`, `provenance`, `ingest`, `today`, `debrief` commands)
- `horizon.py [--vault DIR] [--days 14] [--today YYYY-MM-DD] [--format markdown\|json] [--notify] [--all] [--write-json] [--quiet]`
- `lint.py [--vault DIR] [--fix] [--doc FILE]`
- `graph_analyzer.py [--vault DIR]`
- `index_generator.py [--vault DIR]`
- `ingest_principles.py [DOC] [--vault DIR] [--all] [--force] [--limit N]`
- `life_hq.py [--today] [--tomorrow] [--week] [--days N] [--subject CODE] [--all] [--json] [--html] [--sync-atlas]`
- `day_boundary.py {intake,pulse,debrief} ... [--vault DIR]`
- `notification_manager.py [--vault DIR] [--webhook URL] [--webhook-type slack\|custom] [--webhook-enabled]`
- `extract_media.py ...` (available from `~/dev/understory/scripts/` or `bin/extract-media`)

### 4.5 Portable Turkish Vault Commands (Windows / Cross-Platform Starter)

- `Setup.cmd [--json]` (runs `.understory\scripts\vault_setup.py install --vault .`)
- `Vault.cmd <cmd>` (runs `.understory\scripts\operator_cli.py <cmd>`)
- `python3 .understory/scripts/operator_cli.py {today,pulse,debrief,weekly,quarterly,habits} [--date YYYY-MM-DD] [--completed TXT] [--learnings TXT] [--energy TXT] [--next TXT] [--json]`

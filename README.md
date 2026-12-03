# field-kit

Your personal engineering companion across every repository on your machine.

`field-kit` gives AI coding agents (in **Google Antigravity / T3 Code** and **Claude Code**) one shared set of rules, safety guards, planning tools, and domain skills, installed once from a single clone.

## What it does for you

- **Keeps your machine safe by default:** A fast compiled Rust guard (`fk-guard`) and macOS Seatbelt sandbox prevent agents from reading your SSH keys, API tokens, or personal Obsidian vault, block dangerous shell commands and doom loops, and ask before sending data off-machine or spawning sub-agents.
- **Scales rigor to the job:** Small edits happen immediately with zero ceremony. Bigger changes get structured plans, dependency checks, independent reviews, and clean rollbacks.
- **Works across harnesses from one clone:** Edit a rule or skill once here, run `bin/setup-global`, and both Antigravity/T3 Code and Claude Code pick it up.
- **Connects to your Obsidian vault:** Thin vault skills (`plugins/vault`) connect to the standalone `understory` engine (`~/dev/understory`) while keeping personal notes out of code repos.

---

## Quickstart

Requires Rust (`brew install rust` or `rustup`) for the fast `fk-guard` binary, and Python 3.11+:

```sh
bin/build-fk-guard   # compiles guards/fk-guard -> bin/fk-guard (~2-7 ms per hook)
bin/setup-global     # links global rules, Antigravity hooks/skills, and ~/.local/bin/fk-run
```

`bin/fk-guard` is built locally and gitignored. In standalone stamped repos where `bin/fk-guard` isn't present, core hooks fall back to Bash/Python (command denylist, file-ops guard, sub-agent gate, and syntax check); the compiled-only features (macOS Seatbelt wrapping, deep shell scanning, outbound egress checks, doom-loop detection, and `stop-check`) require `bin/fk-guard`.

---

## Day-to-day workflow

You don't need to memorize CLI flags: your agent runs these tools automatically when a task calls for them.

- **Adaptive depth (`core:flow`):**
  - *Minimal* (single-file, local, reversible): edit directly, no plan needed.
  - *Standard* (multi-file feature): write a plan (`core:writing-plans`), validate it, and review it.
  - *Comprehensive* (guards, auth, payments, migrations, cross-harness contracts): stress-test requirements first (`core:grilling`), then run a multi-model review council (`core:delegate`).
- **Plan checks & automatic closeout:** `plan-file` checks task dependencies, write-scope collisions, and unresolved `[NEEDS CLARIFICATION]` markers up front, and verifies `must_haves` (that promised files exist, aren't stubs, and are actually wired in) on `--close`, automatically triggered when finishing a branch with `bin/finish-branch`.
- **Fast repo orientation (`codekb`):** `craft:how` caches a zero-token structural snapshot (`tree-map.md`, `snapshot.json`) under `~/.cache/field-kit/codekb/` so agents don't re-scan repos from scratch on every question.
- **Opt-in living specs (`delta-spec`):** Repos with `docs/specs/domains/` and `docs/specs/changes/` get automated scenario loss-prevention checks and atomic archiving when a plan closes.
- **Logical-unit undo (`bin/fk-revert`):** Task commits carry `Plan:`, `Task:`, and `Phase:` Git trailers so you can cleanly `git revert --no-commit` an entire task, phase, or plan at once.

---

## Safety & sandboxing

Even for solo personal use, guards protect against **model mistakes and prompt injection** (for example, hidden instructions in a web page or external repo trying to exfiltrate credentials):

- **Command & egress guard (`fk-guard cmd`):** Catches dangerous commands ([dangerous-patterns.txt](plugins/core/hooks/dangerous-patterns.txt)), prompts on obfuscated/dynamic shells (`eval`, `$(...)`, backticks), and prompts on outbound network transfers (`curl -d`, `scp`, `s3://`, `npm`/`cargo` publish) while allowing normal local builds and web reads.
- **macOS Seatbelt (`overwrite` & `bin/fk-sandbox`):** In Antigravity `run_command`, Seatbelt blocks reads/writes to credentials, `~/.ssh`, sensitive `~/Library` stores, your Obsidian vault, `.git` metadata, and `$FIELD_KIT_STATE` (so agents can't forge their own plan approvals). Set `FK_GUARD_NO_SEATBELT=1` to disable Seatbelt wrapping if needed while keeping all other guards active.
- **MicroVM containment (`bin/fk-box`):** Runs untrusted repositories or autonomous evals inside an Apple `container` Linux microVM with no `$HOME` and no network (`--no-net`) by default ([ADR-0035](docs/adr/0035-two-tier-containment-and-apple-container-microvm.md)).
- **File, sub-agent, and loop guards (`file-ops`, `subagent`, `tool-monitor`, `syntax`, `stop-check`):** Enforces plan write scopes, holds sub-agent spawns until a plan is approved, breaks 3-repeat doom loops (`REP-001`), gives fast post-edit syntax feedback, and runs approved verification commands on `Stop`.

> **Note:** Regexes and shell scanning are tripwires, not a security boundary on their own. Real containment comes from macOS Seatbelt for trusted repos and `bin/fk-box` microVMs for untrusted code.

---

## Harnesses

- **Google Antigravity / T3 Code:** Loaded globally from `~/.gemini/config/plugins/field-kit` (and T3 Code's Antigravity homes). `bin/setup-global` syncs non-deferred skills into `~/.gemini/config/skills/` independently of Claude Code settings ([ADR-0040](docs/adr/0040-fk-guard-rust-antigravity-native.md)).
- **Claude Code:** Loads local plugins from `plugins/<name>` and global rules from `~/.claude/CLAUDE.md`.
- **Codex:** Frozen (not maintained).

---

## Plugins

Nine active plugins grouped into four clusters (all bundled scripts run portably via `fk-run`, [ADR-0038](docs/adr/0038-cross-harness-fk-run-script-contract.md)):

1. **Engineering substrate:** `core` (`flow`, `writing-plans`, `brainstorming`, `grilling`, `to-questionnaire`, `wait-what`, `delegate`, and safety hooks), `craft` (`tdd`, `codebase-design`, `code-review`, `bug-fix`, `code-archaeology`, `how`, `prototype`, `research`, `unslop`), `factory` (`interview`, `stamp.sh`), and `meta` (`writing-skills`, `plugin-review`, `cannibalize`).
2. **Production craft:** `web` (live-docs-first web engineering), `design` (`design`, `audit`), and `studio` (`director`, `openfilm`).
3. **Research & computation:** `research` (`paper-lookup`, `peer-review`, `literature-review`, `quant`, `publish`).
4. **Personal knowledge:** `vault` (`life-interview`, `learn`, `ingest`, `ops` wired to `~/dev/understory` via `understory-mcp`, [ADR-0037](docs/adr/0037-extract-understory-vault-engine.md)).

New third-party skills stage in `plugins/shelf` (off by default). Portable downstream bundles live under `distributions/`.

---

## Stamping a new project

```sh
bin/stamp.sh ../my-project   # or: bin/field-kit new ../my-project
```

Creates a standalone repository with its own `.agent-guard/deny-dangerous.sh` (no Rust toolchain or dependency on `field-kit` required).

---

## Verification

Local and CI gates ([.github/workflows/verify.yml](.github/workflows/verify.yml)):

- `cargo test --manifest-path guards/fk-guard/Cargo.toml` & `bin/build-fk-guard`: Rust guard tests and binary self-test (`fk-guard doctor`).
- `plugins/core/hooks/test-*.sh`: Black-box parity and red-team security suites (`test-guard.sh`, `test-subagent-gate.sh`, `test-write-scope-guard.sh`, `test-syntax-check.sh`, `test-redteam.sh`).
- `bin/check-core`, `bin/check-manifests`, `bin/check-hooks`, `bin/check-agent-rules`: Core library/CLI tests, plugin manifests, hook parity, and global rule symlinks.
- `bin/check-evals`, `bin/fk-eval budget`, `bin/fk-eval task-lint`: Routing evals, context-budget ratchet, and Harbor eval tasks.
- `bin/check-skill-cli`, `bin/check-provenance`, `bin/check-notice`, `bin/check-prose`: Portable `fk-run` contract, provenance/[NOTICE](NOTICE) alignment, and Markdown prose checks.

---

## Philosophy

- **The agent writes. A human approves.** Nothing merges to a default branch, pushes to release branches, or deploys unless asked.
- **Deterministic checks over prompt wishes.** Boundaries, syntax, plan graphs, and closeouts are enforced by compiled guards, OS sandboxes, and scripts.
- **Attention is the budget.** Skills and rules load on demand so always-on context stays lean.

*Agents: see [AGENTS.md](AGENTS.md).*

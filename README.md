# field-kit

The private companion for every repository on this machine.

field-kit bundles machine-wide agent rules, a compiled Rust hook binary (`fk-guard`), macOS Seatbelt and microVM sandboxing (`fk-sandbox`, `fk-box`), a cross-harness skill script launcher (`fk-run`), modular skill plugins, a standalone project stamper, and thin Obsidian vault hubs wired to the standalone `understory` engine (`~/dev/understory`). It installs once from one clone and runs across all repositories and harnesses.

## Quickstart

Requires Rust (`brew install rust` or `rustup`) for the compiled `fk-guard` fast path, plus Python 3.11+ for setup and domain scripts:

```sh
bin/build-fk-guard   # compiles guards/fk-guard -> bin/fk-guard (~2-7 ms per hook)
bin/setup-global     # links global rules, Antigravity hooks/skills, and ~/.local/bin/fk-run
```

`bin/fk-guard` is built locally and gitignored so the clone stays portable across architectures. When `bin/fk-guard` is absent (for example in stamped downstream repos), the core hook shims fall back to standalone Bash/Python implementations covering the command denylist, file-ops guard, sub-agent gate, and syntax check; the Rust-only capabilities (`Seatbelt overwrite`, `shell_scan`, `egress`, `tool-monitor`, and `stop-check`) require `bin/fk-guard`. `bin/setup-global` warns if `bin/fk-guard` is missing or older than `guards/fk-guard/`.

## Harnesses

field-kit supports two active harnesses from one clone:

- **Google Antigravity** (including T3 Code Antigravity homes): Loads field-kit as a global plugin in `~/.gemini/config/plugins/field-kit` (and `<T3 Antigravity home>/config/plugins/field-kit`) with `rules/AGENTS.md` and `hooks.json` at the plugin root. `bin/setup-global` also syncs all non-deferred skills from non-`shelf` plugins into `~/.gemini/config/skills/` (pruning stale/broken field-kit links) independently of Claude Code's settings ([ADR-0040](docs/adr/0040-fk-guard-rust-antigravity-native.md)).
- **Claude Code**: Loads the local marketplace plugins in `plugins/<name>` and global rules from `~/.claude/CLAUDE.md`.
- **Codex** (frozen): Not maintained. `bin/setup-codex` remains for reference, and `bin/check-agent-rules` warns once `~/.codex/sessions` has no session newer than 30 days.

## Guards and sandboxing

Hot-path hooks compile into a single minimal-dependency Rust binary ([guards/fk-guard](guards/fk-guard/Cargo.toml), [ADR-0040](docs/adr/0040-fk-guard-rust-antigravity-native.md)), wired across both harnesses and verified by `bin/check-hooks`:

- **Command guard (`fk-guard cmd` via `deny-dangerous.sh`):**
  - Single-pass `RegexSet` matching against [dangerous-patterns.txt](plugins/core/hooks/dangerous-patterns.txt) (including encoded shell payloads, reverse shells, and privilege-escalation patterns adapted from `block/goose`).
  - UTF-8-safe, quote/comment-aware shell splitter and `OpaqueReason` detector (adapted from `anomalyco/opencode`) that routes dynamic or obfuscated shells (`eval`, `source`, `$(...)`, backticks, `<(...)`/`=(...)`, `$'...'`, `{r,x}m`, `'r'm`, `r\m`, `bash -lc "$VAR"`) to `force_ask` / `ask`.
  - Per-segment outbound egress inspector (adapted from `block/goose`) that hard-denies suspected credential/secret exfiltration and prompts (`force_ask` / `ask`) on external outbound transfers (`curl -d/-F/-T`, `scp`/`rsync`, `s3://`/`gs://`, `docker push`, `npm`/`cargo` publish, raw IPv4/IPv6 `nc`/`socat`) while allowing inbound fetches and localhost.
  - **Antigravity Tier A Seatbelt `overwrite`:** On macOS, compiles a deterministic SBPL profile in-process and rewrites Antigravity `run_command` via `PreToolUse` `overwrite` to execute under `/usr/bin/sandbox-exec -p <profile>` with dynamically stripped credential env vars (`GH_TOKEN`, `*_API_KEY`, `*_SECRET`, `*_TOKEN`, `DATABASE_URL`, `SSH_AUTH_SOCK`, etc.). Kernel-blocks reads/writes on credentials, sensitive `~/Library` stores, `~/.cargo/{config,credentials}*`, cross-vault Obsidian paths, `.git` metadata, and `$FIELD_KIT_STATE`. Trade-off: interactive `git push` over SSH and `gh` CLI calls inside Antigravity `run_command` are blocked by design (matching Claude Code's `sandbox-settings.json`); use T3 Code's `pull_request_*` MCP tools or your own terminal for pushes.
- **File-ops guard (`fk-guard file-ops` via `guard-file-ops.sh`):** Wraps built-in read, write, edit, and search tools with POSIX left-to-right symlink + `..` resolution, APFS case-folding, and `(st_dev, st_ino)` checks. Blocks sensitive credential/personal/cross-vault reads and searches, protected writes (`.git` metadata, linked worktree gitdirs, all of `$FIELD_KIT_STATE`, and `.sdd`/`.agents/verify.cmd`), and out-of-scope edits when bound to a plan role.
- **Sub-agent plan gate (`fk-guard subagent` via `ask-subagent.sh`):** Holds sub-agent spawns until the user approves a plan file (roles, models, effort, write scopes, and spawn budget). `PostToolUse` updates approvals/counts atomically and appends trace events to `$FIELD_KIT_STATE/trace-events.jsonl`, folded lazily into `trace.sqlite` by `bin/fk-trace` (with malformed lines quarantined to `trace-events.bad.jsonl`).
- **Doom-loop breaker (`fk-guard tool-monitor` via `tool-monitor.sh`):** Adapted from `block/goose`; triggers `force_ask` / `ask` (`REP-001`) after 3 consecutive identical `(tool, args)` calls per conversation, with stale state GC. Wired in both Antigravity and Claude Code.
- **Post-edit syntax feedback (`fk-guard syntax` via `syntax-check.sh`):** Fail-open in-process JSON/TOML parsing plus timeout-bounded Python and shell syntax checks.
- **Antigravity lifecycle hooks (`stop-check` and `session-start`):** `fk-guard stop-check` (adapted from `block/goose`) runs only state-protected (`$FIELD_KIT_STATE/verify/<repo_sha16>.cmd`), SHA-256-approved (`$FIELD_KIT_STATE/verify-approvals/`), or `FK_VERIFY_CMD` verification commands inside macOS Seatbelt (`no_net: true`) with stripped env, concurrent pipe draining, and process-group timeout kills. `fk-guard session-start` renders a zero-token `user_markdown` guard status card.
- **Explicit Tier A & Tier B isolation (`bin/fk-sandbox`, `bin/fk-box`, `bin/setup-claude-sandbox`):** [ADR-0035](docs/adr/0035-two-tier-containment-and-apple-container-microvm.md). Use `bin/fk-sandbox` for explicit `--no-net` / role-scoped host commands, `bin/setup-claude-sandbox --apply` for Claude Code's native Seatbelt settings, and `bin/fk-box` (Apple `container` Linux microVM, zero `$HOME`, default `--no-net`) for untrusted repositories and autonomous ablations.

### Security boundary and non-goals

- Regexes and shell scanning are heuristic tripwires, not a standalone security boundary. Real containment against indirect child processes, malicious build scripts, and package-manager lifecycle hooks comes from macOS Seatbelt (`overwrite` / `fk-sandbox` / Claude sandbox) for trusted repos and `bin/fk-box` microVMs for untrusted code.
- Third-party MCP tools that perform filesystem or network I/O outside shell/file tools are not inspected by `cmd` or `file-ops` unless explicitly matched in `hooks.json`.

## Plugins

Skills compete for model attention on every turn. field-kit splits skills between auto-invocable entry points and explicit-only deferred skills (`disable-model-invocation: true`), paired with adaptive routing ([ADR-0026](docs/adr/0026-adaptive-capability-routing.md)) and progressive disclosure (`SKILL.md` plus `references/` and `scripts/`).

Nine active plugins are grouped into four clusters (skills invoke bundled scripts portably via `~/.local/bin/fk-run`, linked by `bin/setup-global`, [ADR-0038](docs/adr/0038-cross-harness-fk-run-script-contract.md)):

1. **Engineering substrate**
   - `core`: Adaptive router (`flow`), planning and inquiry (`writing-plans`, `brainstorming`, `grilling`, `to-questionnaire`, `wait-what`), plan-gated delegation (`delegate`, including pair, wide, and bounded council review shapes), deferred `action-first` and `domain-modeling`, and the cross-harness safety hooks.
   - `craft`: Software engineering playbooks (`tdd`, `codebase-design`, `code-review`, `bug-fix`, `code-archaeology`, `how`, `prototype`, `research`, `unslop`).
   - `factory`: Project values `interview`, deferred `compression-stack`, and the standalone repository stamper.
   - `meta`: Skill authoring (`writing-skills`), plugin auditing (`plugin-review`), zero-dependency mechanism harvesting (`cannibalize`), and deferred `onboard` and `wizard`.

2. **Production craft**
   - `web`: Live-docs-first web engineering hub (`web`, covering framework and package version lookup alongside security, payments, and client/server boundaries).
   - `design`: Visual craft hub (`design`, with five lenses including presentations) and technical, WCAG, performance, and SEO auditing (`audit`).
   - `studio`: Deferred creative direction hub (`director`) and HTML-to-MP4 motion graphics (`openfilm`).

3. **Research and computation**
   - `research`: Five workflow-staged hubs backed by deterministic CLI scripts, with auto-invocable `paper-lookup` and `peer-review` and deferred `literature-review`, `quant`, and `publish`.

4. **Personal knowledge**
   - `vault`: Four thin Obsidian hubs, with auto-invocable `life-interview` and `learn` and deferred `ingest` and `ops`, plus fail-open `SessionStart` hooks and `.mcp.json` wired to `understory-mcp`. The Python vault engine (retrieval, semantic search, study/SRS cockpit, biometrics, Pulse daemon, and projection) lives in its standalone repository `~/dev/understory` ([ADR-0037](docs/adr/0037-extract-understory-vault-engine.md)).

New third-party skills stage in `plugins/shelf` (off by default; currently holds `pr-ops`). Retired plugins (`mobile`, `seo`, `science-data`, `science-math`, `science-viz`) remain archived at git tag `pre-minimalism-2026-11`; `science-sim`, `research:timesfm`, and legacy scripts remain archived at `pre-great-trim-2026-12` ([ADR-0039](docs/adr/0039-immediate-trim-verified-eval-isolation-and-hook-fast-path.md)). Portable downstream bundles live under `distributions/`.

## Personal and project seam

- **The vault is the personal companion**: Life pursuits, lifelong learning, and cross-project knowledge synthesis belong in the Obsidian vault at `~/Documents/Obsidian Vault` (`plugins/vault`).
- **Repositories stay scoped**: Non-vault repositories hold only project-local code and docs. Global rules ([rules/global.md](rules/global.md), [ADR-0028](docs/adr/0028-universal-agent-kernel-and-clean-instruction-seam.md)) keep personal life metadata and review state out of project workspaces.

## Stamping a new project

To start a new project from scratch, stamp a standalone repository:

```sh
bin/stamp.sh ../my-project
```

`bin/field-kit new ../my-project` invokes the same stamp engine. A stamped project forks from the template at creation time, stages its own standalone executable `.agent-guard/deny-dangerous.sh` (requiring no Rust toolchain), never depends on field-kit, and never calls back.

## Verification

Repo gates in `bin/` and `plugins/core/hooks/` check integrity locally and in CI ([.github/workflows/verify.yml](.github/workflows/verify.yml)):

- `cargo test --manifest-path guards/fk-guard/Cargo.toml` and `bin/build-fk-guard`: Rust guard unit tests and release binary self-test (`fk-guard doctor`).
- `plugins/core/hooks/test-guard.sh`, `test-subagent-gate.sh`, `test-write-scope-guard.sh`, `test-syntax-check.sh`, `test-redteam.sh`: Black-box parity and adversarial security suites (obfuscation, egress, symlink traversal, Seatbelt `overwrite`, `REP-001`, `stop-check`).
- `bin/check-manifests`, `bin/check-hooks`, `bin/check-agent-rules`: Marketplace manifests, cross-harness guard parity, and global rule symlinks.
- `bin/check-core`, `bin/fk-eval budget`, `bin/fk-eval task-lint`: Core library tests, always-on context budget ratchet, and Harbor eval task verification (vault engine tests live in `~/dev/understory/bin/check-vault`).
- `bin/check-evals`, `bin/check-reachable`, `bin/check-routable`, `bin/check-intake`: Routing evals, skill reachability, and shelf intake rules.
- `bin/check-skill-cli`, `bin/check-provenance`, `bin/check-notice`, `bin/check-prose`: CLI/script alignment, upstream provenance and [NOTICE](NOTICE) (across `plugins/` and `guards/`), and Markdown prose checks.

## Philosophy

- **The agent writes. A human approves.** Nothing merges to a default branch, pushes to release branches, or deploys unless asked in that session.
- **Deterministic enforcement over prompt persuasion.** Safety boundaries, syntax rules, and hook parity are enforced by compiled guards, OS sandboxes, and exit codes rather than prose reminders ([ADR-0025](docs/adr/0025-deterministic-harness-gates-and-lean-invariant-contracts.md), [ADR-0040](docs/adr/0040-fk-guard-rust-antigravity-native.md)).
- **State is allowed. Drag is not.** State comes from files or append-only logs. Missed intervals reconcile silently without punishing manual counters.
- **Attention is the budget.** Load skills and rules on demand. Every line in global instructions competes for attention in every session on the machine.

Agents: read [AGENTS.md](AGENTS.md).

# Field-kit

Field-kit is the owner's portable collection of methods, references, and executable capabilities for work across agent environments.

## Language

**Inventory**: A discovered description of available skills and capabilities, with their source and availability limits. Field-kit's inventory and a host's exposed catalog describe different parts of this space.
_Avoid_: Treating a static installation listing as proof of runtime availability.

**Route**: A revisable choice of the next useful action and resources for the user's current objective.
_Avoid_: Mandatory lifecycle, fixed pipeline.

**Skill contribution**: The specific knowledge, operation, method, or boundary a skill adds to a task.
_Avoid_: Skill invocation as evidence of task quality.

**Composition**: A coherent use of complementary contributions from multiple skills or tools within one task.
_Avoid_: Concatenating all procedures without resolving duplication or conflict.

**Personal context**: Task-relevant knowledge, decisions, and preferences belonging to the owner, interpreted within their scope and time.
_Avoid_: Permanent instructions inferred from any past preference.

**Work mode**: The current purpose of assistance: producing a result, investigating uncertainty, supporting learning, or making a decision with the owner. Modes can overlap and change.
_Avoid_: Permanent session classification.

**Shelf inbox (`plugins/shelf`)**: The zero-cost holding inbox for un-integrated external mechanisms or experimental skills (`disable-model-invocation: true`, plugin disabled globally) awaiting a live session to reach for them.
_Avoid_: Using `shelf` as a demotion graveyard for broken skills, or placing curated per-project domain suites (`web`, `mobile`, `seo`, `studio`, `science-*`) into `shelf`.

**Harness parity**: Exact agreement across active harnesses (Claude Code and Antigravity/T3 Code) on global rules, fail-closed safety guards, deferred skill visibility (`disable-model-invocation: true`), and portable script invocation via `fk-run`.
_Avoid_: Pseudo-keys such as `router-exempt:` that silence repo linters while leaking descriptions into the runtime router, or Claude-only `${CLAUDE_PLUGIN_ROOT}` shell commands in skill Markdown.

**Understory**: The standalone Obsidian vault engine repository (`~/dev/understory`) owning the Python study/SRS/retrieval/MCP/Pulse codebase and `<vault>/.understory/scripts` projection, exposed via `understory`, `understory-mcp`, and `understory-sync`. `field-kit/plugins/vault` holds only the thin skill hubs, fail-open hooks, and MCP wiring.
_Avoid_: Treating the vault engine as an in-place sub-project of `field-kit` or importing vault internals from `field-kit` core.

**Portable skill launcher (`fk-run`)**: The single PATH-installed dispatcher (`~/.local/bin/fk-run`) that resolves plugin scripts via `${CLAUDE_PLUGIN_ROOT}` when set and falls back to the main clone's `plugins/<plugin>` directory otherwise.
_Avoid_: Hardcoding `$HOME/dev/field-kit` or raw `${CLAUDE_PLUGIN_ROOT}` paths inside skill Markdown commands.

**Clean seam**: Clear boundary between global/project execution context and private domain stores. Project codebases do not store personal pursuits or life tracking; vault operations route via `plugins/vault` to the Obsidian Vault (`~/Documents/Obsidian Vault`).
_Avoid_: Leaking private life atlas state or FSRS internal algorithms into general project instructions.

**Universal agent kernel**: The minimal machine-wide contract in `rules/global.md`, loaded in every harness through a symlink, defining inviolable invariants and routing principles.
_Avoid_: Loading domain-specific directories or narrative post-mortem lore into root instructions.

**Coordinator**: The session the user talks to. It writes plans and briefs, and does the synthesis.
_Avoid_: Orchestrator as a separate role; a coordinator that does the workers' reading itself.

**Worker**: A sub-agent that executes one brief and returns evidence or a diff, never conclusions.
_Avoid_: Worker summaries treated as findings.

**Reviewer**: A sub-agent that reviews work it did not write, on a different model from the author. A task reviewer is fresh for each diff; a project reviewer persists through its own review log.
_Avoid_: Calling a worker that runs tests a reviewer.

**Plan file**: The approved team (roles with agent type, model, effort, spawn limit, write scope and deliverable, plus a spawn budget) that `ask-subagent.sh` matches each spawn against. Written from a plan document by `core:delegate`'s `scripts/plan-file`.

**Board**: A plan's append-only log in `.sdd/<slug>/board.md`, where the coordinator and workers post findings, questions and handoffs.
_Avoid_: A plan stated only in chat.

**Blind pass**: The first half of a review, over files only, before the reviewer reads any coordination chat.
_Avoid_: Reading the chat first and calling the review independent.

**Spawn ledger**: The SQLite table in `$STATE/trace.sqlite` holding one deduplicated row per matched sub-agent spawn with its role, resolved model, last-request token counts, final context size, duration, tool-call count, status, and any null reason, reported per role by `bin/fk-trace`. The ledger does not hold a spawn's total token use, because the hook payload carries only the sub-agent's last API request.
_Avoid_: Treating a ledger row as total token spend or cost, or treating a null field as zero.

**Tier A host boundary**: Host-level macOS Seatbelt + `write_scope_guard.py` isolation for trusted personal repos, blocking credential stores, sensitive `~/Library` session/personal subpaths, and direct `Obsidian Vault` reads when `cwd` sits outside the vault.
_Avoid_: Treating Tier A as untrusted-code containment or blanket-denying `~/Library/Caches`.

**Tier B microVM (`fk-box`)**: An ephemeral Linux microVM launched via `bin/fk-box` (backed by Apple's `container` CLI) mounting only the target workspace at `/workspace` with no `$HOME`, no Docker socket, and default-off networking.
_Avoid_: Running untrusted repos or autonomous ablations directly on the host.

**Harbor task**: A self-contained Tier 3 eval directory (`task.toml`, `instruction.md`, `tests/test.sh`) that runs an agent in isolation and emits a fail-closed finite numeric reward.
_Avoid_: Ungraded prompt transcripts or LLM-as-judge-only scoring where a deterministic test script works.

**Eval arm**: One tested configuration in a side-by-side matrix (model, effort, and skill/vanilla toggle) executed across repeated epochs to measure `pass@k`, `pass^k`, `clustered_stderr`, and token cost.
_Avoid_: Drawing conclusions from `n=1` runs without a vanilla control arm.

**Verified eval isolation**: Mechanically asserted zero-bleed execution of a vanilla control arm confirmed from Claude Code's `stream-json` `init` event (0 field-kit plugins, 0 user `CLAUDE.md` rules), failing closed if host config leaks.
_Avoid_: Assuming a host `claude -p` invocation is vanilla without inspecting its runtime init telemetry.

**Context-budget ratchet**: The committed token-count baseline (`evals/context-budget.json`) for always-on auto-invocable skill metadata that CI forbids exceeding without an explicit baseline update.
_Avoid_: Arbitrary hardcoded token limits invented without measuring the current catalog.

**`fk-guard`**: The minimal-dependency compiled Rust binary (`guards/fk-guard` -> `bin/fk-guard`) consolidating `cmd`, `file-ops`, `subagent`, `syntax`, `tool-monitor`, and `stop-check` hooks across Antigravity and Claude Code, appending trace telemetry to `$FIELD_KIT_STATE/trace-events.jsonl` for lazy SQLite folding by `bin/fk-trace`.
_Avoid_: Porting cold-path Python/network tooling (`paper-lookup`, `fk-eval`, `setup-global`) into Rust or adding C/async runtime dependencies (`tokio`, `rusqlite`) to the hook hot path.

**Seatbelt `overwrite`**: Antigravity-native Tier A kernel containment where `fk-guard cmd` compiles an SBPL profile in-process and returns a `PreToolUse` `overwrite` rewriting `CommandLine` to execute under `/usr/bin/sandbox-exec`, enforcing credential, sensitive `~/Library`, Obsidian Vault, and `field-kit` state isolation on every shell call.
_Avoid_: Treating regex denylists alone as an OS security boundary, or enabling `overwrite` without verified shell-quoting and dev-toolchain spike tests.

**Opaque shell & egress gates**: Fail-closed command analysis inside `fk-guard cmd` (cannibalized from OpenCode `shell/scan.ts` + Goose `egress_inspector.rs`) that routes dynamic/obfuscated shell (`eval`, `$(...)`, backticks) and unknown outbound transfers (`curl -d`, `scp`, `s3://`) to `force_ask`/`ask`, while keeping destructive commands and credential exfil hard-denied.
_Avoid_: Silently allowing `eval` or outbound exfiltration because it missed a flat regex, or hard-blocking legitimate `$(...)` without a human prompt.

**Doom-loop breaker (`tool-monitor`)**: Per-conversation repetition guard (cannibalized from Goose `tool_monitor.rs`) in `fk-guard` that triggers `force_ask` (`REP-001`) after 3 consecutive identical `(tool, args)` calls to stop runaway retry loops.
_Avoid_: Unbounded identical tool retries burning context and quota.

**Stop verification hook (`stop-check`)**: Antigravity `Stop` hook (cannibalized from Goose `agents/retry.rs`) that runs a repo- or plan-declared verification command with a bounded timeout and 8 KB stderr tail cap before allowing turn completion, guarded by `continuationActive` and zero-cost no-op when no check is declared.
_Avoid_: Unbounded continuation loops or running slow checks when no verification contract exists.

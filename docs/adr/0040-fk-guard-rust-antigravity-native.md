# 0040: Compiled Rust `fk-guard`, Antigravity-Native Parity, and High-ROI Goose/OpenCode Grafts

**Status:** accepted (2026-12-02; builds on [ADR-0035](0035-two-tier-containment-and-apple-container-microvm.md) and [ADR-0039](0039-immediate-trim-verified-eval-isolation-and-hook-fast-path.md))

field-kit consolidates its four hot-path hooks (`deny-dangerous`, `guard-file-ops`, `ask-subagent`, `syntax-check`) into a single minimal-dependency Rust static binary (`guards/fk-guard` -> `bin/fk-guard`), closes the Antigravity-vs-Claude security and packaging gaps, and cannibalizes five small self-contained mechanisms from `block/goose` (Apache-2.0, Rust) and `anomalyco/opencode` (MIT) without adopting either project's framework or adding speculative harness adapters.

1. **Compiled Rust hot path (`guards/fk-guard` -> `bin/fk-guard`):**
   - Replaces per-tool-call Bash/`jq`/`python3` startup (~28 to 51 ms) with one static binary (~2 to 7 ms direct) using minimal crates (`serde`, `serde_json`, `regex`, `sha2`, `libc`, `toml`; no `tokio`, no `clap`, no `rusqlite`).
   - Trace telemetry uses zero-C-dependency append-only JSONL (`$FIELD_KIT_STATE/trace-events.jsonl`), folded lazily into `trace.sqlite` by `bin/fk-trace` on read (with malformed JSONL lines quarantined to `trace-events.bad.jsonl`).
   - Stamped downstream repos (`bin/stamp.sh`) keep the standalone bash `deny-dangerous.sh` so stamped projects require neither a Rust toolchain nor binary distribution.
   - Cold-path/network-bound tooling (`paper-lookup`, `fk-eval`, `setup-global`, `bin/check-*`) stays in Python.

2. **Antigravity-native parity (the 80% daily driver):**
   - **Tier A Seatbelt `overwrite`:** `fk-guard cmd` compiles macOS Seatbelt SBPL in-process (porting `sandbox_sbpl.py`), verifies cached profile SHA-256 on reuse, fails closed on error, dynamically strips credential env vars (`GH_TOKEN`, `*_API_KEY`, `*_SECRET`, `*_TOKEN`, `DATABASE_URL`, `SSH_AUTH_SOCK`, etc.), and emits Antigravity `PreToolUse` `overwrite` on `run_command` to enforce kernel-level credential, sensitive `~/Library`, `~/.cargo/{config,credentials}*`, cross-vault Obsidian, `.git` metadata, and `$FIELD_KIT_STATE` isolation while allowing workspace/cache writes and normal interactive network (subject to egress inspection). Trade-off: interactive `git push` over SSH and `gh` CLI commands inside Antigravity `run_command` are intentionally blocked (matching Claude Code's `sandbox-settings.json`); PR/git remote auth goes through T3 Code's `pull_request_*` MCP tools or the user's own terminal.
   - **Lifecycle hooks:** `harness/antigravity/hooks.json` wires `Stop` (`fk-guard stop-check`, guarded on `continuationActive`, running only state-protected or SHA-256-approved verification commands inside Seatbelt + stripped env with concurrent pipe draining and process-group timeout kills) and `SessionStart` (`metadata.user_markdown`, 0 model tokens).
   - **Authoritative skill sync (independent of Claude settings):** `bin/setup-global` / `global_install.py` prunes broken/stale `field-kit` symlinks in `~/.gemini/config/skills/` (previously 27/57 broken), retires stale `~/.gemini/config/field-kit-plugins.json`, and syncs all non-deferred skills from non-`shelf` plugins independently of Claude Code's `~/.claude/settings.json`.

3. **Cannibalized Goose & OpenCode mechanisms (with provenance headers, `NOTICE` attribution, and zero extra crates):**
   - **Goose `egress_inspector.rs`:** Per-segment outbound destination extraction (`http(s)`, `git@`, `s3://`, `gs://`, `scp`/`rsync`, `docker push`, `npm`/`cargo` publish, raw IPv4/IPv6 on `nc`/`socat`) and direction classification (`Outbound`/`Inbound`), handling attached curl flags (`-d@`, `-F`, `-T`). Unknown outbound egress triggers `force_ask` (Antigravity) / `ask` (Claude); credential/secret exfil stays hard `deny`.
   - **Goose `patterns.rs` diff:** Audit and merge missing high-risk command patterns into `dangerous-patterns.txt` / `RegexSet`.
   - **OpenCode `shell/scan.ts` + `permissions.ts` core:** UTF-8-safe, quote/comment-aware command splitter (`&&`/`||`/`;`/`|`/`&`/subshells) and fail-closed `OpaqueReason` detector (`eval`, `source`, `.`, `$(...)`, backticks, `<(...)`, obfuscated command heads `'r'm`/`r""m`/`r\m`/`$CMD`, indirect `sh -c`/`bash -lc`) triggering `force_ask`/`ask` rather than silent allow.
   - **Goose `tool_monitor.rs`:** Per-conversation consecutive identical `(tool, args)` hash tracker with stale-file GC triggering `force_ask` (`REP-001`) at `N=3` (wired in both Antigravity and Claude Code).
   - **Goose `agents/retry.rs`:** Sandboxed, deadlock-free bounded-timeout verification command runner with 8 KB rolling tail cap and process-group kill for `fk-guard stop-check`.

4. **Adversarial security verification:** Add a dedicated black-box red-team suite (`plugins/core/hooks/test-redteam.sh`) testing shell obfuscation, symlink + `..` traversal, credential env stripping, outbound egress, Seatbelt containment, `REP-001` doom-loop, and `stop-check` approval/deadlock safety alongside existing hook suites, with loud warnings if nested Seatbelt tests skip locally and fail-closed enforcement in CI (`CI=true`).

## Considered Options

- **Formal 4-harness adapter contract (Claude, Antigravity, OpenCode, Goose):** Rejected as premature abstraction; active daily harnesses are Antigravity (~80%) and Claude Code (~20%). `fk-guard` uses a minimal `Harness` enum cleanly extensible later if a 3rd harness earns daily use.
- **Direct `rusqlite` writes in `fk-guard`:** Rejected to avoid C SQLite build coupling and SQLite lock contention on `PostToolUse`; lazy JSONL folding in `bin/fk-trace` keeps `fk-guard` pure Rust and sub-millisecond.
- **Hard `deny` on all `$(...)` / opaque shell & outbound network:** Rejected because everyday `git`/build/research commands use command substitution and network; `force_ask` puts human eyes on opaque/outbound commands while preserving hard `deny` for destructive and credential-exfil patterns.
- **Allowing unapproved writable `.sdd/verify.cmd` to run unsandboxed in `stop-check`:** Rejected after adversarial review showed a sandboxed agent could write credential-exfil commands to `.sdd/verify.cmd` and read host secrets from the returned stderr; `stop-check` now requires state-protected or SHA-256-approved commands and executes inside Seatbelt with stripped env.
- **Coupling Antigravity skill sync to Claude's `~/.claude/settings.json`:** Rejected because disabling a plugin in the 20% harness should not silently prune skills from the 80% harness.

## Consequences

- **Kill criterion (Seatbelt `overwrite`):** Verified against `test-redteam.sh` and `test_sandbox_sbpl.py`; if Antigravity `PreToolUse` `overwrite` mangles quoting or breaks ordinary local dev workflows (`git` local ops, `cargo`, `uv`), disable `overwrite` wrapping by default (`FK_GUARD_NO_SEATBELT=1`) and keep Seatbelt explicit via `fk-sandbox`.
- **Kill criterion (Rust parity & latency):** Legacy Python/Bash hook scripts remain in place until `fk-guard` passes 100% of `test-guard.sh`, `test-write-scope-guard.sh`, `test-subagent-gate.sh`, `test-syntax-check.sh`, and `test-redteam.sh` at <10 ms median latency.
- **Kill criterion (`egress` / `opaque` friction):** If `force_ask` fires falsely >2x in a normal coding day, add targeted safe-pattern allowlists or downgrade the noisy rule to audit logging.
- **Infrastructure freeze after completion:** Once `fk-guard`, Antigravity parity, and the red-team suite land cleanly, `field-kit` core infrastructure enters maintenance mode; ongoing work focuses on domain skills (`research`, `vault`) and real project outcomes.

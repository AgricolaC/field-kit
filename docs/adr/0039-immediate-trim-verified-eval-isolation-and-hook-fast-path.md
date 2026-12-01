# 0039: Immediate Dead-Weight Trim, Verified Eval Isolation, and Hook Fast-Path

**Status:** accepted (2026-12-01; amends [ADR-0036](0036-cannibalized-holistic-eval-engine-and-eval-gated-trim.md))

field-kit will immediately archive and remove provably stale or off-scope bloat (`plugins/science-sim`, `plugins/research/skills/timesfm`, `scripts/grok/`, `resources/`, and `plugins/shelf/rigor-archived-2026-10/`) behind git tag `pre-great-trim-2026-12`, while keeping the five script-backed `research` hubs (`paper-lookup`, `literature-review`, `peer-review`, `quant`, `publish`), `studio`, and `distributions/`. In parallel, `evals/engine/runner.py` is hardened so arms test real `--plugin-dir` loading against a mechanically verified zero-bleed vanilla control arm, and the `PreToolUse` hooks are optimized in place without introducing a compiled binary.

## Considered Options

- **Wait for full domain benchmarks before cutting `science-sim` and `timesfm` ([ADR-0036](0036-cannibalized-holistic-eval-engine-and-eval-gated-trim.md)):** Rejected because static single-library API dumps (`qiskit` 1.x, `pennylane`, `networkx`, `timesfm`) already fail the live-docs invariant on inspection, whereas the five surviving `research` hubs carry 65 real CLI scripts whose verbose `references/` remain eval-gated.
- **API-key-only `--bare` evals:** Rejected so evaluations can run under either `ANTHROPIC_API_KEY` (`--bare`) or OAuth (`--setting-sources "" --strict-mcp-config --disable-slash-commands`), with fail-closed verification of `stream-json` `init` events proving zero leaked plugins/rules in the vanilla arm.
- **Rewrite all three hooks into a single compiled Go/Rust/Swift binary (`fk-guard`):** Deferred until latency measurements justify a build toolchain.

## Consequences

- `deny-dangerous.sh` collapses its per-line `grep` loop into a single compiled check; `guard-file-ops.sh` and `ask-subagent.sh` invoke `python3 -S` to cut startup overhead.
- `evals/tasks/` expands from 1 smoke task to 5 to 6 deterministic Harbor tasks seeded cheaply from existing repo fixtures (`evals/edge-peripherals/`, `citation-audit-smoke`, and surviving plugin scripts), with zero LLM token spend required to verify task schemas and verifiers.
- **Kill criteria:**
  - *Archived sim skills:* If an archived simulation skill is needed twice within 60 days, re-introduce it only as a thin live-docs hub (like `web:web`), never as a static API snapshot.
  - *Eval engine:* Unchanged from [ADR-0036](0036-cannibalized-holistic-eval-engine-and-eval-gated-trim.md) (`> 800` LOC or breaks across two Claude CLI updates → swap `runner.py` to `uvx inspect-ai`).
  - *Hook latency:* Switch to a compiled `fk-guard` binary only if measured p95 hook latency still exceeds `50ms` after the in-place fast-path optimization.

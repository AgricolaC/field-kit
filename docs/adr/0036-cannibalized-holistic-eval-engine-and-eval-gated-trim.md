# Cannibalized holistic eval engine (C1) and eval-gated plugin trimming

**Status:** accepted (2026-12-01)

field-kit will not cut `research` or `science-sim` references blindly before measuring whether cheap models (e.g., Haiku) benefit from them, and will not adopt heavy third-party eval frameworks (`inspect-ai`, `promptfoo`, `harbor`) as runtime dependencies. Instead:

1. **Hygiene-only trim now (`pre-trim-2026-12` tag):** Delete provably dead weight (empty orphan `__pycache__` skill directories, frozen-Codex `agents/openai.yaml` metadata across plugins, and unused vendored `.bst`/grant `.tex` templates in `plugins/research/skills/publish/assets/`) while keeping active skills and `references/` intact until empirical A/B data justifies removing them.
2. **Stdlib-only holistic eval engine (`evals/engine/` + `bin/fk-eval`):** Cannibalize four load-bearing primitives documented in [2026-12-01_eval-cannibalization.md](../research/2026-12-01_eval-cannibalization.md) with zero external dependencies:
   - **Inspect AI:** unbiased `pass_at(k)`, `pass_k(k)` (`pass^k`), and Miller (2024) finite-cluster `clustered_stderr`.
   - **Promptfoo:** repeat-scoped SHA-256 SQLite disk cache (14-day TTL, hashing prompt + arm + skill files + repeat index) and side-by-side comparison matrix.
   - **Harbor / Terminal-Bench:** `task.toml` (`tomllib`), `instruction.md`, `tests/test.sh`, stale-reward purge, and fail-closed finite numeric reward parser.
   - **Real harness CLI runner:** executes `claude -p --output-format stream-json` (and first-turn-aborted routing probes) inside `bin/fk-box` or an isolated scratch dir, testing real skills and hooks without re-implementing an LLM tool loop.
3. **Zero-token context-budget ratchet:** Commit measured auto-invocable skill metadata token counts in `evals/context-budget.json` and fail CI on unacknowledged growth instead of inventing arbitrary cutoffs.

## Considered Options

- **Aggressive upfront deletion of `science-sim` and `research` references:** Rejected because progressive disclosure avoids loading unused references at runtime and smaller models (Haiku) may gain measurable accuracy from domain references; evidence comes first.
- **Full API tool-calling loop (`C2`) or installing `inspect-ai` directly:** Rejected to avoid maintaining a synthetic agent loop that misses native skill/hook loading or taking on a heavy third-party dependency tree.

## Consequences

- **Replacement criterion (eval engine):** Replace `runner.py` with `uvx inspect-ai` only if upstream harness CLI drift causes recurring breakage or the engine's structural maintenance burden outweighs the zero-dependency benefit, keeping Harbor task dirs, scorers, and stats untouched (no arbitrary scalar LOC cutoff; see `learnings.md` Hazard 2).
- **Trimming criterion (plugins):** Any `research` or `science-sim` skill/reference that fails to improve Haiku or frontier `pass@k` (or adds cost with zero quality gain) across repeated epochs gets pruned in the post-eval pass.

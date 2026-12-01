---
question: Which load-bearing primitives should field-kit cannibalize from Inspect AI, Promptfoo, and Harbor/Terminal-Bench to build a zero-dependency holistic eval engine?
date: 2026-12-01
verdict: Cannibalize four stdlib-only primitives (<750 LOC total) behind a real harness-CLI runner inside fk-box (C1): Inspect AI's pass@k/pass^k reducers and clustered stderr, Promptfoo's repeat-scoped SHA-256 disk cache and arm comparison matrix, and Harbor's task.toml + strict finite-reward verifier contract.
evidence-floor: A
---

# Investigation: Cannibalizing Inspect AI, Promptfoo, and Harbor for a Holistic field-kit Eval Engine

## Verdict
All three upstream repositories are permissively licensed (MIT / Apache-2.0), and their load-bearing evaluation mechanics decompose cleanly into <750 LOC of Python 3.11+ standard library code (`math`, `hashlib`, `sqlite3`, `tomllib`, `subprocess`, `json`) with zero third-party dependencies. Pairing those primitives with a thin real-harness CLI runner (`claude -p --output-format stream-json`) inside `bin/fk-box` delivers multi-arm A/B ablations (e.g., Haiku + skill vs. Haiku vanilla vs. Opus vanilla) without re-implementing an LLM tool-calling loop. The weakest operational link is harness CLI stream-JSON schema stability, mitigated by a hard kill criterion (swap runner to `uvx inspect-ai` if >800 LOC or broken across two consecutive CLI updates).

## Load-bearing claims
| Claim | Grade | Source |
|---|---|---|
| Inspect AI's unbiased `pass_at(k)` and `pass_k(k)` (`pass^k`) reducers are pure combinatorics/products with explicit `total < k -> NaN` guards; `numpy` is replaceable with stdlib `math`. | A | `UKGovernmentBEIS/inspect_ai` @ `eb6fa8c14437b3ed01a3cd1c490ebcbc5c56531e`, `src/inspect_ai/scorer/_reducer/reducer.py#L178-L247` |
| Inspect AI's clustered standard error implements Miller (2024) Appendix A with finite-cluster correction `C / (C - 1)` and single-cluster guard `cluster_count < 2 -> 0.0`, replacing `numpy` with stdlib `math.sqrt`. | A | `UKGovernmentBEIS/inspect_ai` @ `eb6fa8c14437b3ed01a3cd1c490ebcbc5c56531e`, `src/inspect_ai/scorer/_metrics/std.py#L86-L119` |
| Promptfoo scopes disk cache keys by namespace and `repeat:<index>` with a 14-day default TTL so repeated epochs do not replay one cached draw, and skips caching error responses; `cache-manager`/`keyv` are replaceable with stdlib `sqlite3` + `hashlib.sha256` including skill-file content hashes. | A | `promptfoo/promptfoo` @ `3611fe209c0ed87e6352e94df13fb09052332881`, `src/cache.ts#L61-L70,L184-L199` & `src/cache/storage.ts#L12-L53` |
| Harbor's task & verifier contract uses `task.toml` (`tomllib`-compatible), deletes stale `reward.txt`/`reward.json` before verification, and fails closed on empty, non-numeric, or non-finite (`NaN`/`Inf`/`1e309`) reward payloads. | A | `harbor-framework/harbor` @ `86f2367657ebc5c7f0c4c69f01b87116d2dc3fdd`, `src/harbor/verifier/verifier.py#L69-L125,L167-L180` & `src/harbor/models/task/config.py#L40-L83,L289-L349` |

## Evidence

### 1. Inspect AI `pass_at(k)` and `pass_k(k)` (`pass^k`)
- **Source**: `UKGovernmentBEIS/inspect_ai`, `src/inspect_ai/scorer/_reducer/reducer.py#L190-L247`, commit `eb6fa8c14437b3ed01a3cd1c490ebcbc5c56531e` (MIT), read 2026-12-01
- **Verbatim**:
  ```python
  total = len(values)
  correct = sum(1 for v in values if v >= value)
  if total < k:
      return float("nan")
  if total - correct < k:
      return 1.0
  else:
      return 1.0 - cast(
          float,
          np.prod(1.0 - k / np.arange(total - correct + 1, total + 1)).item(),
      )
  ```
  ```python
  total = len(values)
  if total < k:
      return float("nan")
  correct = sum(1 for v in values if v >= value)
  return math.comb(correct, k) / math.comb(total, k)
  ```
- **Analysis**: Measuring both `pass@k` (capability ceiling) and `pass^k` (reliability across all `k` attempts) directly tests whether a skill stabilizes a cheap model like Haiku or only adds variance. Replacing `np.prod(...)` with `math.prod(1.0 - k / i for i in range(total - correct + 1, total + 1))` removes the `numpy` dependency with identical numerical behavior. (D)

### 2. Inspect AI clustered standard error
- **Source**: `UKGovernmentBEIS/inspect_ai`, `src/inspect_ai/scorer/_metrics/std.py#L86-L119`, commit `eb6fa8c14437b3ed01a3cd1c490ebcbc5c56531e` (MIT), read 2026-12-01
- **Verbatim**:
  ```python
  cluster_count = len(partition)
  if cluster_count < 2:
      return 0.0
  ...
  clustered_variance = 0.0
  for cluster_data in cluster_arrays:
      clustered_variance += ((cluster_data - mean).sum()) ** 2

  standard_error = np.sqrt(
      clustered_variance * cluster_count / (cluster_count - 1)
  ) / len(values)
  ```
- **Analysis**: Multi-epoch agent trials are correlated within each task; naive `std / sqrt(n)` understates uncertainty. Partitioning by `task_id` and applying the finite-cluster correction `C / (C - 1)` takes ~15 lines of stdlib Python and prevents over-interpreting noisy small-sample runs. (D)

### 3. Promptfoo repeat-scoped cache keys and TTL
- **Source**: `promptfoo/promptfoo`, `src/cache.ts#L61-L70,L184-L199`, commit `3611fe209c0ed87e6352e94df13fb09052332881` (MIT), read 2026-12-01
- **Verbatim**:
  ```typescript
  const DEFAULT_CACHE_TTL_SECONDS = 60 * 60 * 24 * 14;
  ...
  function currentNamespaceIncludesRepeatIndex(repeatIndex: number) {
    const namespaceParts = getCurrentCacheNamespace()?.split(':') ?? [];
    return namespaceParts.some(
      (part, index) => part === 'repeat' && namespaceParts[index + 1] === String(repeatIndex),
    );
  }
  export function getScopedCacheKey(cacheKey: string, namespace = getCurrentCacheNamespace()) {
    return namespace ? `${namespace}:${cacheKey}` : cacheKey;
  }
  ```
- **Analysis**: Promptfoo's `keyv`/`cache-manager` stack is Node framework baggage, but two design invariants are load-bearing: (1) include `repeat:<epoch>` in the cache key so `epochs=3` executes 3 independent trials while re-running an unchanged arm hits cache at $0 cost, and (2) hash external skill/prompt/task files into the key to eliminate Promptfoo's known stale-external-file footgun. Stdlib `sqlite3` + `hashlib.sha256` replaces the entire Node cache stack in ~110 LOC. (D)

### 4. Harbor task manifest and fail-closed reward verifier
- **Source**: `harbor-framework/harbor`, `src/harbor/verifier/verifier.py#L69-L125,L167-L180`, commit `86f2367657ebc5c7f0c4c69f01b87116d2dc3fdd` (Apache-2.0), read 2026-12-01
- **Verbatim**:
  ```python
  if not math.isfinite(value):
      raise VerifierOutputParseError(...)
  ...
  # Reject non-numeric and non-finite reward values. json.loads parses
  # NaN/Infinity tokens *and* numeric overflows like 1e309 into non-finite
  # floats...
  values = rewards.values() if isinstance(rewards, dict) else [rewards]
  for value in values:
      if not isinstance(value, (int, float)):
          raise VerifierOutputParseError(...)
      if isinstance(value, float) and not math.isfinite(value):
          raise VerifierOutputParseError(...)
  ```
- **Analysis**: Harbor's `pydantic` models and TPU/compose abstractions are framework baggage, but its task directory layout (`task.toml`, `instruction.md`, `tests/test.sh`), pre-verification stale-reward cleanup, and fail-closed finite numeric reward validation (also rejecting `bool`, since `isinstance(True, int)` is `True` in Python!) port directly into ~140 LOC of stdlib `tomllib` + `json` + `math`. (D)

## Recommendation

Graft four modules under `evals/engine/` (zero external dependencies) with one CLI entrypoint `bin/fk-eval`:
1. `evals/engine/stats.py` (~120 LOC, from Inspect AI): `pass_at`, `pass_k`, `mean`, `clustered_stderr`, arm delta summary.
2. `evals/engine/cache.py` (~120 LOC, from Promptfoo): SQLite content-addressed repeat-scoped cache (`hash(arm, model, effort, task_digest, skill_digest, repeat_idx)`) with 14-day TTL and error exclusion.
3. `evals/engine/harbor_task.py` (~150 LOC, from Harbor): `task.toml` parser via `tomllib`, task directory loader, stale-reward purge, fail-closed `reward.txt`/`reward.json` parser, and `tests/test.sh` runner.
4. `evals/engine/runner.py` (~220 LOC) + `bin/fk-eval` (~120 LOC): unified 3-tier holistic eval CLI covering:
   - **Tier 1 (`budget`):** Zero-token context-budget ratchet over auto-invocable skill metadata (`evals/context-budget.json`).
   - **Tier 2 (`route`):** Cached, first-turn-aborted routing eval over `evals/routing/`.
   - **Tier 3 (`ablation`):** Multi-arm (`vanilla` vs. `with-skill`, multi-model, multi-epoch) Harbor task runner executing real harness CLIs inside `bin/fk-box` (or local scratch sandbox) with side-by-side matrix reporting (`pass@1`, `pass^k`, `clustered_stderr`, tokens, duration, cache hits).

Revisit and swap `runner.py` to `uvx inspect-ai` if the grafted engine exceeds 800 LOC or breaks across two consecutive harness CLI updates.

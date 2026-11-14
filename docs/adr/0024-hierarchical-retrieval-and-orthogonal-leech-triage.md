# 0024 — Hierarchical Retrieval, Topological Boost, and Orthogonal Leech Triage

**Status:** Accepted

## Context

A survey and stress-testing of 25 landmark 2025–2026 AI/ML papers evaluated potential mechanisms for upgrading the local machine runtime (`.understory/`) across field-kit and the Obsidian Vault. 

Four key architectural pressure points were identified:
1. `semantic_engine.py` is constrained to 512-token chunks via `BAAI/bge-small-en-v1.5`, risking contextual fragmentation for long-form literature notes and concept cards.
2. Vector search and the wikilink graph are isolated silos, causing `vault_cli.py search` to ignore rich graph topology during semantic queries.
3. Leech management in `agent_grill.py` suffers from a potential "Leech Trap" in FSRS-5, where repeated card failures trigger daily re-testing without addressing the root cause (ill-formed card vs. conceptual gap in `20_Concepts/`).
4. On-device local LLM execution presents severe memory and thermal friction on developer laptops, violating the field-kit core invariant: *"State is allowed. Drag is not."*

## Decision Drivers

- Zero-drag machine runtime: Keep local operations fast, lightweight, and offline-first without resident background daemons.
- Preservation of FSRS-5 mathematical integrity: Never mutate interval calculations, scheduling states, or review logs with ad-hoc heuristics.
- High retrieval precision: Prevent needle-in-a-haystack dilution while unlocking whole-note thematic comprehension.
- Backward compatibility: Avoid schema fractures in `vectors.sqlite` and maintain sub-15ms search latencies.

## Considered Options

### 1. Vector Granularity & ModernBERT (8k Context)
- **Option A:** Monolithic whole-note embedding only (8k pooled vector).
- **Option B:** Chunked-only embedding (status quo 512-token windows).
- **Option C (Chosen):** Dual-scale hierarchical vectors (parent document vector for thematic clustering + child passage vectors for exact definition recall).

### 2. Graph-Vector Coupling
- **Option A:** Recursive in-database message passing in SQLite/C extension.
- **Option B (Chosen):** Two-stage Python boost (sub-5ms `sqlite-vec` search followed by in-memory NetworkX 1-hop/2-hop topological re-ranking).
- **Option C:** Strict separation without query-time graph influence.

### 3. FSRS Leech Remediation
- **Option A:** Manual Anki-style leech suspension and manual inspection.
- **Option B (Chosen):** Orthogonal diagnostic seam: deterministic MIP card syntax check first, out-of-band concept prerequisite gap probe second, leaving FSRS interval math untouched.
- **Option C:** Heuristic mutation of FSRS difficulty and stability parameters.

### 4. Model Provider & Inference Seam
- **Option A:** Always-on resident local 7B model (~4GB RAM consumption).
- **Option B (Chosen):** Remote-first via OpenRouter Free Tier (`OPENROUTER_API_KEY` in environment) with graceful fallback to subscription-based Antigravity or local deterministic CLI when offline.

## Decision

1. **Hierarchical Embeddings in `vectors.sqlite`:** Extend `vectors.sqlite` with a unified schema incorporating a `level` discriminator (`'doc'` vs `'chunk'`) and a `parent_id` foreign key. Leverage ModernBERT's 8k context for parent vectors while retaining sliding passage chunks for precise sentence/definition retrieval.
2. **Two-Stage Topological Re-Ranking:** Maintain sub-10ms raw vector retrieval in SQLite, applying an in-memory logarithmic boost in Python for candidates sharing 1-hop or 2-hop `[[wikilinks]]`.
3. **Orthogonal Leech Triage:** Separate card diagnosis from FSRS scheduling. Run deterministic rule-checks against Minimum Information Principle (MIP) violations, followed by out-of-band prerequisite concept analysis in `20_Concepts/`. Do not alter FSRS math or write scheduling counters into note markdown.
4. **Zero-Drag Remote Execution:** Route analytical synthesis (Socratic diagnosis, daily briefings) through OpenRouter Free Tier endpoints via environment credentials, falling back cleanly to offline deterministic operations when disconnected.

## Consequences

**Positive:**
- Entire concept notes and literature papers can be embedded as single semantic units without losing paragraph-level retrieval precision.
- Search queries benefit from vault graph connectivity without incurring complex database dependencies.
- Repeated learning failures (leeches) are treated as structural content defects rather than pure repetition deficits.
- Zero local RAM or battery drain from resident LLM daemons.

**Negative:**
- `vectors.sqlite` will store approximately 15–20% more vector records due to dual parent-child indexing.
- Free-tier OpenRouter endpoints may experience occasional public rate limits during peak usage.

**Neutral:**
- Existing `agent_grill.py` and `vault_cli.py search` calls remain 100% backward-compatible.

# Technical investigation: agent memory architectures and evaluation

## Summary of findings

This investigation examines four complementary projects spanning agent memory architectures, execution runtimes, and empirical evaluation:

1. **LongMemEval (ICLR 2025)** provides the standard evaluation methodology for long-term interactive agent memory across 500 multi-session test instances, measuring five failure modes: information extraction, multi-session reasoning, knowledge updates, temporal reasoning, and abstention.
2. **Mem0 (v3, April 2026 / arXiv:2504.19413)** represents the high-accuracy, extraction-heavy paradigm. It runs a single-pass LLM fact-extraction step on every ingested turn, boosting LoCoMo and LongMemEval scores through hybrid search (dense vector, BM25, entity graphs) at the expense of one generative LLM call per stored turn.
3. **Semvec (v0.8.7)** represents the constant-cost, deterministic vector-compaction paradigm. Built with a Rust core and Python/proxy interface, it eliminates LLM calls at ingest entirely, updating state in under 1ms and holding context to a fixed 4k-5k token core. It trails Mem0 by roughly 6 percentage points on LoCoMo answer quality (0.605 vs 0.669) while running 17x faster at zero ingest token cost.
4. **MnemoBrain** provides an operational, zero-logic glue architecture that separates memory into two decoupled engines: reflex memory (in-process SQLite via `mnemosyne-memory` with recency decay, auto-injected per turn) and deliberate knowledge (`gbrain` over MCP/HTTP on port 3131, manually queried by the agent for durable notes).

---

## Primary source evidence

### 1. LongMemEval: benchmark taxonomy and failure modes

- **Source**: [`xiaowu0162/LongMemEval`](https://github.com/xiaowu0162/longmemeval#readme) / ICLR 2025 paper
- **Verbatim quote / code snippet**:
  ```text
  We release 500 high quality questions to test five core long-term memory abilities:
  - Information Extraction (single-session user, assistant, preference)
  - Multi-Session Reasoning (synthesizing across separate sessions)
  - Knowledge Updates (detecting when new user information overrides prior facts)
  - Temporal Reasoning (reasoning about timestamps and relative dates)
  - Abstention (refusing when information was never discussed)
  ```
- **Analysis**:
  Standard needle-in-a-haystack tests only measure verbatim retrieval in single contexts. LongMemEval models real human-agent interaction by structuring test instances into timestamped multi-session conversational haystacks (LongMemEval_S at ~115k tokens across ~40-80 sessions; LongMemEval_M at ~500 sessions).
  The two hardest failure modes for existing systems are **Knowledge Updates** (preventing stale facts from poisoning answers when preferences change) and **Abstention** (avoiding hallucinations when the haystack lacks evidence).

### 2. Mem0: extraction-first hybrid architecture

- **Source**: [`mem0ai/mem0`](https://github.com/mem0ai/mem0#readme) / arXiv:2504.19413
- **Verbatim quote / code snippet**:
  ```python
  # From Mem0 v3 architecture (April 2026 update):
  # - Single-pass ADD-only extraction: one LLM call, no UPDATE/DELETE. Memories accumulate.
  # - Agent-generated facts are first-class.
  # - Entity linking: entities extracted, embedded, and linked across memories.
  # - Multi-signal retrieval: semantic, BM25 keyword, and entity matching scored in parallel.
  # - Temporal Reasoning: time-aware retrieval that ranks dated instances.
  ```
- **Analysis**:
  Mem0 achieves high benchmark scores (reporting 94.4 on LongMemEval and 92.5 on LoCoMo) by paying an upfront inference tax. Every conversation turn passed to `memory.add()` triggers an LLM completion to parse atomic facts, relationships, and entities. This produces clean, queryable knowledge units, but couples ingest throughput and operating costs directly to third-party LLM inference availability and latency.

### 3. Semvec: constant-cost deterministic compaction

- **Source**: [`semvec.io`](https://www.semvec.io) and [`semvec-docs.pages.dev`](https://semvec-docs.pages.dev/comparisons/vs-mem0/)
- **Verbatim quote / code snippet**:
  ```python
  # Ingest cost comparison from semvec head-to-head documentation:
  # "0 AI calls needed to store a memory. Storing is plain math.
  # The best-known competitor makes a generative AI call for every exchange it stores,
  # about 5,000 across the standard benchmark."
  # "LOCOMO LLM-as-Judge: Semvec 0.605 vs mem0 0.669 published (0.675 measured)."
  # "Wall-clock: ~60 minutes vs ~16.7 hours on the same GPU reference platform."
  ```
- **Analysis**:
  Semvec rejects the LLM-at-ingest pattern. It runs an in-process Rust core that accepts embeddings directly, using vector math and clustering to fold incoming dialog into a fixed-size state (~4k-5k tokens).
  The engineering trade-off is clear: users trade roughly 6 percentage points in answer extraction accuracy on complex reasoning tasks in exchange for:
  1. Complete removal of ingest LLM API costs.
  2. Sub-millisecond update latency.
  3. Deterministic state replay and GDPR right-to-erasure certificates.
  4. Fixed token overhead per prompt regardless of turn count.

### 4. MnemoBrain: the two-engine operational split

- **Source**: [`AxelFooley/MnemoBrain`](https://github.com/AxelFooley/MnemoBrain)
- **Verbatim quote / code snippet**:
  ```text
  MnemoBrain gives any AI agent a two-engine memory system:
  Mnemosyne (reflex memory: automatic recall and injection every conversation turn)
  + GBrain (deliberate knowledge: a searchable page brain with entity/take/graph layers).
  MnemoBrain implements neither engine. It is the installer, launcher, and doctor.
  ```
- **Source code dependency pins**:
  - `mnemosyne-memory==3.15.1` (Python, in-process SQLite with recency decay)
  - `github:garrytan/gbrain#v0.50.0.0` (Node/bun, single-writer SQLite daemon on port 3131, MCP support)
- **Analysis**:
  MnemoBrain separates memory based on access pattern rather than data structure:
  - **Reflex loop**: Runs invisibly before every LLM call. Reads SQLite, recalls memories matching the immediate turn, injects context into system prompt, and records the interaction.
  - **Deliberate loop**: The agent explicitly decides when to write structured pages or query GBrain via MCP/CLI tools.

---

## Architectural comparison matrix

| Dimension | LongMemEval | Mem0 (v3) | Semvec (v0.8.7) | MnemoBrain |
| :--- | :--- | :--- | :--- | :--- |
| **Role** | Evaluation benchmark | Full-lifecycle memory layer | Constant-cost memory engine | Multi-engine runtime glue |
| **Ingest mechanism** | Offline dataset generation | LLM prompt extraction (ADD-only) | Rust vector compaction (0 LLMs) | Reflex auto-hook + explicit MCP |
| **Storage layer** | JSON / JSONL evaluation suites | Vector DB + SQLite/Qdrant + Graph | Local memory file / embedded | In-process SQLite + GBrain pages |
| **Ingest latency** | N/A | High (1 LLM call per turn) | Sub-millisecond (<1ms) | Local disk write (sub-millisecond) |
| **Context budget** | Variable (115k to 500+ sessions) | Dynamic top-K retrieval | Constant (~4k-5k tokens) | Paged injection + tool lookups |
| **Retrieval signals** | Turn and session needle recall | Vector + BM25 + Entity + Temporal | Cosine similarity + state decay | Recency half-life + semantic/FTS |
| **Primary trade-off** | Measures memory, does not store | Highest accuracy, high ingest bill | Zero ingest bill, -6% accuracy | Requires two runtime dependencies |

---

## Constraints and edge cases

1. **Ingest cost scaling**: Systems like Mem0 that extract facts via LLM calls scale linearly in cost with conversation turn frequency. In high-volume chat or continuous background agent swarms, ingest costs often exceed the cost of the main generation model.
2. **Temporal decay vs durability**: Mnemosyne enforces an exponential recency half-life (default 168 hours). If an agent is not configured with an explicit deliberate tier (like GBrain), critical long-term facts will fade.
3. **Single-writer locks in local daemons**: MnemoBrain's GBrain engine uses a single-writer SQLite database. CLI operations fail if the background HTTP daemon (`gbrain serve`) holds the lock.
4. **Cold-start knowledge update handling**: As demonstrated by LongMemEval, vector-only retrieval frequently fails when users revise opinions or constraints. If a user previously stated "I live in Berlin" and later says "I moved to Munich", basic semantic search retrieves both with equal similarity. Mem0 addresses this via temporal ordering; Semvec via deduplication signals; Mnemosyne via recency decay.

---

## Actionable recommendations

1. **Adopt LongMemEval's 5-axis test criteria for memory evaluations**: When validating any agent memory layer, evaluate specifically against:
   - Fact extraction
   - Knowledge updates (counterfactual replacement)
   - Temporal reasoning
   - Abstention (hallucination resistance)
2. **Choose the memory strategy by conversation volume and latency tolerance**:
   - For **user-facing assistant products** where high answer nuance is paramount and revenue supports LLM-at-ingest costs, use **Mem0**.
   - For **autonomous agents, internal pipelines, or coding assistants** where thousands of turns execute continuously, use **Semvec** or a **Mnemosyne-style in-process local reflex store** to prevent token and financial bloat.
3. **Structure memory into reflex and deliberate tiers**: Do not force all knowledge into a single vector bucket. Implement automatic, recency-weighted conversational context for turn-to-turn coherence, paired with an explicit tool-accessed store for verified reference documentation and architectural decisions.

# Research Specification: Architecture and Mechanics of 2026 SOTA Self-Improving Agent Harnesses

**Date:** 2026-09-08  
**Author:** Field-Kit Research & Architecture  
**Status:** Validated Research Spec (To be acted upon in subsequent planning cycles)  
**Primary Source Anchor:** YC Paper Club (*"Why The Harness Matters More Than The Model"*, Sep 2026 [[`^block-1`](file:///private/tmp/yc_paper_club_harness.md#L38)-[`^block-131`](file:///private/tmp/yc_paper_club_harness.md#L298)])  

---

## 1. Executive Summary & Problem Formulation

Between 2020 and 2025 (Harness v0–v1), LLM agent systems relied on static scaffolding: hardcoded system prompts, static tool APIs (JSON schemas), fixed multi-agent DAGs, and episodic memory [[`^block-16`](file:///private/tmp/yc_paper_club_harness.md#L68)-[`^block-28`](file:///private/tmp/yc_paper_club_harness.md#L92)]. In this paradigm:
1. **The Intelligence Bottleneck**: While model scale and pre-training perplexity increased, test-time experience was discarded after every session [[`^block-5`](file:///private/tmp/yc_paper_club_harness.md#L46)]. Models plateaued quickly under in-context learning (ICL) without adapting to out-of-distribution environments (e.g., ARC-AGI-3) [[`^block-6`](file:///private/tmp/yc_paper_club_harness.md#L48)].
2. **Context Saturation**: Shoving raw environment logs, terminal outputs, and subagent transcripts directly into the prompt context window caused catastrophic forgetting, reasoning degradation, and high API token expenditure [[`^block-47`](file:///private/tmp/yc_paper_club_harness.md#L130), [`^block-74`](file:///private/tmp/yc_paper_club_harness.md#L184)].
3. **Rigid Scaffolding**: Static prompt engineering and immutable tool wrappers acted as an artificial ceiling ("unhobbling" ceiling) on the underlying model weights [[`^block-112`](file:///private/tmp/yc_paper_club_harness.md#L260)].

As of 2026, the SOTA has transitioned to **Self-Improving Harnesses (Harness v2)**. This paradigm redefines the agent harness as an **agentic operating system** and a **Von Neumann machine** [[`^block-46`](file:///private/tmp/yc_paper_club_harness.md#L128), [`^block-53`](file:///private/tmp/yc_paper_club_harness.md#L142)]. In this model, the agent and surrounding outer-loop processes possess Create, Read, Update, Delete (CRUD) authority over:
- System prompts and few-shot exemplars (DSPy, Continual Harness)
- Active context memory hierarchies (Prime Agent RLM, MemGPT)
- Persistent toolchains and executable skills (Voyager, Continual Harness)
- Multi-agent communication topologies (Prime Agent, Meta-Harness)
- The execution source code of the harness itself (Darwin Gödel Machines)

---

## 2. Deep-Dive: Seven SOTA Architectures

### 2.1 DSPy (Demonstrate-Search-Predict)
- **Primary Domain**: Algorithmic prompt and demonstration optimization.
- **Foundational Architecture**: Treats LM pipelines as declarative computational graphs composed of typed modules (e.g., `dspy.Predict`, `dspy.ChainOfThought`).
- **Mechanisms**:
  - Compilers (e.g., **MIPROv2**, **BootstrapFewShotWithRandomSearch**) operate on a training set of input-output pairs.
  - Generates candidate instructions and demonstration prefixes using a Bayesian search over candidate spaces [[`^block-31`](file:///private/tmp/yc_paper_club_harness.md#L98)].
  - Evaluates candidates against a formal objective function, continuously refining the prompt without manual trial-and-error.
- **Architectural Boundary**: Purely operates at the prompt/context compilation level. Does not alter runtime execution semantics, file operations, or harness code.

### 2.2 Darwin Gödel Machines (DGM)
- **Primary Domain**: Open-ended evolutionary self-modification of harness source code (Shen et al., Sakana AI / UBC 2025/2026).
- **Core Abstraction**: Replaces Jürgen Schmidhuber’s theoretical Gödel Machine (requiring formal mathematical proofs of utility improvement before rewriting code) with **empirical Darwinian evolution** [[`^block-32`](file:///private/tmp/yc_paper_club_harness.md#L100)].
- **Execution Loop**:
  ```
  ┌────────────────────────────────────────────────────────┐
  │                    Agent Archive                       │
  │     (Harness Source Code + System Prompts + Tools)     │
  └───────────────────────────┬────────────────────────────┘
                              │ 1. Sample agent
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │           Mutation Proposer (Foundation LLM)           │
  │ Proposes code diff to harness (e.g. edit tool, retry)  │
  └───────────────────────────┬────────────────────────────┘
                              │ 2. Mutated harness candidate
                              ▼
  ┌────────────────────────────────────────────────────────┐
  │         Empirical Verification (SWE-bench / Tests)     │
  │             Run candidate on test suite                │
  └───────────────────────────┬────────────────────────────┘
                              │ 3. Fitness validation
                              ▼
           [Fitness > Baseline?] ──Yes──► Commit to Archive
  ```
- **Emergent Capabilities**: In benchmark runs, DGM evolved custom file inspection tools, AST-based code navigators, dynamic context window compaction strategies, and automated self-healing retry routines, driving SWE-bench pass rates from 20% to 50% without human intervention.
- **Architectural Boundary**: Requires sandboxed execution environments and rigorous empirical unit/regression test suites to prevent regression or degenerative loops.

### 2.3 Meta-Harness
- **Primary Domain**: Outer-loop diagnostic synthesis of inner-agent scaffolding (Lee et al., 2026).
- **Two Modalities**:
  1. **Academic Formulation**: An outer supervisor agent that evaluates execution traces and failure telemetry from inner-loop agent runs. It diagnoses where the inner agent stumbled (e.g., tool call syntax errors, missing context, circular subagent delegating) and synthesizes code diffs or prompt updates for the inner harness [[`^block-33`](file:///private/tmp/yc_paper_club_harness.md#L102)-[`^block-34`](file:///private/tmp/yc_paper_club_harness.md#L104)].
  2. **Enterprise Orchestration Plane**: A governance and supervision layer (e.g., Omnigent) providing cross-agent audit logging, token budgets, credential vaults, and multi-agent routing above disparate agents [[`^block-113`](file:///private/tmp/yc_paper_club_harness.md#L262)].
- **Key Metric**: Zero-shot transfer of synthesized harnesses to out-of-distribution tasks.

### 2.4 Continual Harness
- **Primary Domain**: Reset-free online self-adaptation for long-horizon agents (Karten et al., 2026; born from *Gemini Plays Pokémon*).
- **The Reset-Free Invariant**: Unlike traditional RL or prompt-tuning methods that evaluate over episodic resets, the agent adapts **mid-trajectory** without dropping state [[`^block-35`](file:///private/tmp/yc_paper_club_harness.md#L106), [`^block-58`](file:///private/tmp/yc_paper_club_harness.md#L152)].
- **Mechanisms**:
  - **Live Meta-Tools**: The agent can call `update_system_prompt()`, `distill_skill()`, `register_subagent()`, or `prune_memory()` during active task execution [[`^block-45`](file:///private/tmp/yc_paper_club_harness.md#L126)].
  - **Model-Harness Co-Learning**: Rollout steps are captured and relabeled asynchronously by a frontier teacher model. The relabeled traces are continuously ingested via DAgger-style imitation learning or online parameter updates (LoRA/TTT), improving both the harness configuration and the model weights in lockstep [[`^block-36`](file:///private/tmp/yc_paper_club_harness.md#L108)].

### 2.5 Prime Agent: Self-Improving RLM Harness
- **Primary Domain**: Ultra-long-horizon engineering and autonomous scientific discovery (Seth et al., Prime Intellect).
- **Core Abstraction**: Implements the **Recursive Language Model (RLM)** principle by coupling the LLM with a persistent **IPython REPL** [[`^block-43`](file:///private/tmp/yc_paper_club_harness.md#L122)].
- **The Von Neumann 3-Tier Memory Architecture** [[`^block-46`](file:///private/tmp/yc_paper_club_harness.md#L128)-[`^block-52`](file:///private/tmp/yc_paper_club_harness.md#L140)]:
  - **L1 (Cache / Immediate Window)**: Active prompt tokens + model weights. When context reaches thresholds, **agentic compaction** compresses conversation history.
  - **L2 (RAM / REPL State)**: Live Python interpreter environment. Variables, ASTs, API responses, and intermediate calculations live in memory as Python objects. The agent writes code to slice, query, and transform these objects, saving millions of tokens compared to printing raw logs into the prompt. Features **agentic garbage collection** to prune in-memory variables.
  - **L3 (Disk / File System)**: Persistent storage for skills, long-term memory records, and subagent specs, maintained through trajectory-based refinement.
- **Out-of-Loop Experiments**: The agent conducts fast, cheap local experiments in Python (e.g., hyperparameter sweeps, image transformations, data validation) on CPU/local RAM before deciding to invoke expensive GPU runs or environment actions [[`^block-71`](file:///private/tmp/yc_paper_club_harness.md#L176), [`^block-79`](file:///private/tmp/yc_paper_club_harness.md#L194)].
- **Persistent Subagent Daemons & Nuclear Messaging**:
  - Subagents are stateful daemon sessions running in the background. When they complete a task, they remain idle in RAM rather than being destroyed [[`^block-44`](file:///private/tmp/yc_paper_club_harness.md#L124), [`^block-56`](file:///private/tmp/yc_paper_club_harness.md#L148)].
  - Subagents communicate across a **nuclear family topology** (parent $\leftrightarrow$ child $\leftrightarrow$ sibling) via peer-to-peer message queues, bypassing the root orchestrator for localized problem-solving [[`^block-62`](file:///private/tmp/yc_paper_club_harness.md#L160)].
- **Empirical SOTA**: Achieved 95.5% on ARC-AGI-3 with Claude Opus [[`^block-72`](file:///private/tmp/yc_paper_club_harness.md#L180)]; executed a 7-day continuous Factorio simulation running 633 subagents across 23M tokens without stalling [[`^block-80`](file:///private/tmp/yc_paper_club_harness.md#L196)].

### 2.6 OpenJarvis
- **Primary Domain**: Privacy-preserving, local-first personal AI agent execution (John Sadvalone, Christopher Ré et al., Stanford Hazy Research).
- **Core Value Proposition**: Replaces expensive cloud agent APIs ($1,000s/year) with local workstation execution (Apple Silicon, local Nvidia GPUs) at 800x lower cost and near-zero latency [[`^block-84`](file:///private/tmp/yc_paper_club_harness.md#L204), [`^block-97`](file:///private/tmp/yc_paper_club_harness.md#L230)].
- **The Five Modular Primitives** [[`^block-89`](file:///private/tmp/yc_paper_club_harness.md#L214)-[`^block-90`](file:///private/tmp/yc_paper_club_harness.md#L216)]:
  1. `UI`: Desktop, CLI, and web interfaces.
  2. `Logic`: Agent reasoning loops and decision flow.
  3. `Intelligence`: Local models (e.g., Qwen 3.8 27B, Gemma 3n, Llama).
  4. `Engine`: Local inference backends (Ollama, llama.cpp, vLLM, SGLang).
  5. `Tools & Memory`: MCP-compliant tool servers and persistent local memory.
- **Asymmetric Cloud-to-Local Optimization**:
  - Local models struggle when fed complex, generic frontier prompts.
  - OpenJarvis uses cloud frontier models (Opus 5, GPT-5.6) as an **offline compiler**: the cloud model analyzes local execution traces, diagnoses where the local model failed, and tailors the local system prompts, few-shot prompts, and tool abstractions specifically for the quantized local engine [[`^block-95`](file:///private/tmp/yc_paper_club_harness.md#L226)-[`^block-96`](file:///private/tmp/yc_paper_club_harness.md#L228)].
  - Once compiled, the agent runs completely offline at zero inference cost.

### 2.7 QM Agent Harness (Y Combinator)
- **Primary Domain**: Open-source production agent infrastructure for organizational workflows (Josh & Regan, YC Labs).
- **Key Architectural Shifts**:
  1. **"Brain Out of the Sandbox"**: In earlier systems (Hermes, OpenClaw), the agent lived inside a dedicated VM. Managing 50+ VMs led to SSH maintenance overhead and fragmented state [[`^block-110`](file:///private/tmp/yc_paper_club_harness.md#L256), [`^block-114`](file:///private/tmp/yc_paper_club_harness.md#L264)]. QM decouples brain and body: all conversation context, user memory, and execution traces are centralized in PostgreSQL [[`^block-115`](file:///private/tmp/yc_paper_club_harness.md#L266)].
  2. **Sandboxes as Transient Resources**: Compute environments (Docker/microVMs/GPU instances) are ephemeral resources provisioned on-the-fly based on workload weight and torn down when done [[`^block-116`](file:///private/tmp/yc_paper_club_harness.md#L268), [`^block-122`](file:///private/tmp/yc_paper_club_harness.md#L280)].
  3. **The Ultra-Thin Harness (The 3-Tool Core)**:
     - Remote sandbox shell execution
     - Read/write object storage
     - Git-backed internal app publishing [[`^block-125`](file:///private/tmp/yc_paper_club_harness.md#L286)]
  4. **Dynamic Model & Runtime Switching**: When encountering provider refusals (e.g., security research or sensitive data), the agent dynamically switches model endpoints or sandbox runtimes without aborting the session [[`^block-123`](file:///private/tmp/yc_paper_club_harness.md#L282)].
  5. **The "Grind Tool" (Budget Floors)**: Solves the premature surrender failure mode where agents give up after 2–3 failed iterations on complex tasks. Enforces mandatory minimum wall-clock time or token investment floors before allowing an agent to return an inconclusive result [[`^block-127`](file:///private/tmp/yc_paper_club_harness.md#L290)].
  6. **Human-Reviewed Bulk Upserts**: Solves database permissioning. Write operations generate a staged migration/upsert plan that requires human approval, preventing silent data corruption [[`^block-120`](file:///private/tmp/yc_paper_club_harness.md#L276)].

---

## 3. Structural Comparison Matrix

| System | Optimization Loop | Mutability Scope | Memory Hierarchy | Execution Model |
|---|---|---|---|---|
| **DSPy** | Offline metric compilation | Prompt templates & few-shot examples | Single context window | Synchronous pipeline graph |
| **DGM** | Empirical Darwinian evolution | Full harness Python code & tools | Archive of agent codebases | Benchmarked container runs |
| **Meta-Harness** | Outer-loop trace analysis | Multi-agent DAG & system prompts | Central trace store | Asynchronous supervisor |
| **Continual Harness** | Reset-free online adaptation | Live prompts, skills, subagents, weights | Trajectory buffer + L1/L2 | Continuous live trajectory |
| **Prime Agent** | RLM recursion & refinement | L1/L2/L3 memory + subagent daemons | L1 (Prompt), L2 (REPL RAM), L3 (Disk) | Persistent background daemons |
| **OpenJarvis** | Cloud-to-local asymmetric tuning | 5-primitive harness configuration | Local vector + MCP state | On-device local accelerators |
| **QM Agent** | Trace accumulation & human review | Ephemeral compute & routing choices | Central Postgres + ephemeral VMs | Multi-tenant Slack/Web server |

---

## 4. Critical Assessment & Architectural Translation for `field-kit`

### 4.1 Reality Check: Philosophy vs. Practice
A rigorous comparison reveals that while `field-kit` shares philosophical sympathies with self-improving harnesses, in **technical practice it remains firmly in the Harness v1 (static) paradigm**:
- **Philosophy**: Dynamic capability discovery (`scripts/inventory`), pruning broken skills, and multi-agent coordination.
- **Practice**: `field-kit` is an entirely static collection of Markdown instructions, bash wrappers, and prompt templates. It has **no live L2 runtime**, **no dynamic CRUD over executing agent state**, **no automated mutation loop**, and **no benchmark evaluation harness**. Every adaptation is currently manual human curation.

To move toward true v2 capabilities without violating `AGENTS.md` ("Copy, never compose", zero unmanaged dependencies, human approval gate), the ideas from the 2026 SOTA literature must be translated with precision:

```
                                  field-kit SOTA Evolution
                                              │
         ┌────────────────────────────────────┼────────────────────────────────────┐
         ▼                                    ▼                                    ▼
┌──────────────────┐               ┌───────────────────────┐             ┌─────────────────────┐
│  L2 REPL Memory  │               │   Cannibalize QM      │             │  Empirical Evals    │
│  (Prime Agent)   │               │   (YC Open Source)    │             │  (DGM / Benchmark)  │
│ Careful stateful │               │ Clone & dissect real  │             │ Code mutations must │
│ RAM; saved idea  │               │ runtime & state store │             │ pass concrete tests │
└──────────────────┘               └───────────────────────┘             └─────────────────────┘
```

### Blueprint 1: The L2 REPL Scratchpad (Prime Agent RLM Pattern) — *Saved Idea*
- **The Gap**: When `field-kit` agents inspect multi-megabyte logs or AST dumps, they flood the prompt context window, degrading reasoning.
- **The Concept**: Introduce a persistent local execution scratchpad (stateful IPython or Node runtime) where intermediate data structures and ASTs are held in RAM. The model writes code to filter, query, and compact data before returning answers to the main context.
- **Implementation Reality**: Requires high engineering care—process lifecycle management, state isolation across runs, error recovery, and preventing runaway memory leaks. Saved as a focused, high-leverage architectural initiative to design carefully rather than rush.

### Blueprint 2: Cannibalize the QM Agent Architecture (`meta:cannibalize`)
- **Critique of Naive "Grind Floor"**: Merely prompting an agent not to give up is superficial scaffolding. QM is fully open source; the robust path is to clone and dissect QM directly.
- **Cannibalization Vectors**:
  - How QM structures its **centralized Postgres state store** to decouple conversational memory from compute nodes.
  - How QM dynamically switches runtimes/models on safety refusals.
  - How QM's real budget enforcement and execution primitives are structured in code rather than prompt rhetoric.

### Blueprint 3: Empirical Benchmark-Driven Skill Refinement (DGM Reality)
- **Critique of Heuristic Transcript Auditing**: In the YC QM presentation, the authors noted that LLM-as-a-judge automated self-improvement suffered from "main character syndrome"—agents proposing localized fixes without understanding systemic health [[`^block-117`](file:///private/tmp/yc_paper_club_harness.md#L270)]. DGM and Meta-Harness succeed because they evaluate code mutations against **rigorous empirical benchmarks** (SWE-bench, Polyglot, deterministic test suites).
- **The Translation for field-kit**: If `field-kit` is to evolve its own skills or harness code automatically, it cannot rely on subjective LLM reviews of session logs. It requires a deterministic benchmark suite (e.g., runnable evaluation scenarios testing whether a skill's instructions actually prevent known failure modes).

### Blueprint 4: Ephemeral Workspace Decoupling (QM Sandboxing Pattern) — *High Conviction*
- **Problem**: Subagent mutations and experimental runs pollute the active working tree.
- **Solution**: Decouple the agent's persistent coordination context (tracker notes, parent decisions) from the mutation workspace. Ephemeral git worktrees (`core:using-git-worktrees`) act as disposable compute sandboxes that are created on demand and cleanly discarded upon failure.

---

## 5. Actionable Roadmap

1. **Wayfinder Initiative**: Launch a structured Wayfinder exploration map to chart the long-term architectural path for field-kit's self-improving capabilities.
2. **QM Cannibalization Spike**: Use `meta:cannibalize` on the open-source QM repository to extract concrete architectural patterns into `docs/evidence/`.
3. **L2 REPL Specification**: Formulate a careful design spec for stateful L2 execution in isolated subagents.

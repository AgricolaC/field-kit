# Technical Investigation: Cognitive Psychology, Meta-Learning & SOTA Agentic Workflows

**Date:** 2026-09-15  
**Author:** Antigravity  
**Status:** Completed Investigation / Ready for Implementation  
**Companion ADR:** [docs/adr/0015-cognitive-architecture-and-skill-pruning.md](../adr/0015-cognitive-architecture-and-skill-pruning.md)

---

## 1. Executive Summary

As field-kit evolves, its highest leverage does not come from accumulating more framework-specific wrappers or synthetic prompt templates. It comes from **deepening the cognitive and operational physics of the human-agent workbench**:
1. **Psychology & Naturalistic Decision Making**: Grounding agent deliberation in how expert humans actually operate under uncertainty (singular evaluation, cognitive task analysis, active inference, and attention hygiene) rather than generating combinatorial matrix slop.
2. **Meta-Learning & Epistemology**: Bridging the Obsidian Vault (`00_Life_Atlas.md`, biogenic/idiogenic pursuits) and the Learning Cockpit / GRE Vanguard module with empirical retention dynamics (Bjork's storage vs. retrieval strength), causal inference (Pearl's $do$-calculus), and adaptive scaffolding (Vygotsky's ZPD).
3. **SOTA Agentic Workflows (2025–2026)**: Moving from static single-turn prompt execution to experiential trajectory distillation (CoALA / ExpeL / Voyager), test-time compute scaling in isolated git worktrees, and asynchronous file-seam daemons with zero external API fees.
4. **Attention Budget & Skill Pruning**: Balancing new discoveries against field-kit's core constraint: *"Attention is the budget."* Staging candidates in `plugins/shelf/` (switched off, zero router cost) and systematically pruning active routed skills down to an elite, lean core.

---

## 2. Theoretical Grounding & SOTA Literature

```
                               ┌─────────────────────────────┐
                               │       Human Operator        │
                               │  (Limited Working Memory)   │
                               └──────────────┬──────────────┘
                                              │
                      ┌───────────────────────┴───────────────────────┐
                      ▼                                               ▼
     ┌─────────────────────────────────┐             ┌─────────────────────────────────┐
     │      Cognitive Psychology       │             │          Meta-Learning          │
     ├─────────────────────────────────┤             ├─────────────────────────────────┤
     │ • Klein: Naturalistic Decisions │             │ • Bjork: Desirable Difficulties │
     │ • Sweller: Cognitive Load (CLT) │             │ • Hofstadter: Concept Slipnets  │
     │ • Friston: Active Inference     │             │ • Pearl: Causal Inference (DAG) │
     │ • Argyris: Double-Loop Learning │             │ • Vygotsky: Dynamic Scaffolding │
     └────────────────┬────────────────┘             └────────────────┬────────────────┘
                      │                                               │
                      └───────────────────────┬───────────────────────┘
                                              ▼
                               ┌─────────────────────────────┐
                               │   Workbench Seam & Engine   │
                               │   (Deterministic & Gated)   │
                               └──────────────┬──────────────┘
                                              │
                      ┌───────────────────────┴───────────────────────┐
                      ▼                                               ▼
     ┌─────────────────────────────────┐             ┌─────────────────────────────────┐
     │    Agentic Execution Engine     │             │    Continual Memory System      │
     ├─────────────────────────────────┤             ├─────────────────────────────────┤
     │ • Worktree MCTS Tournaments     │             │ • CoALA Quad-Memory Taxonomy    │
     │ • Epistemic Probe Pre-Gates     │             │ • ExpeL Trajectory Distillation │
     │ • Reactive File-Seam Daemons    │             │ • Terminal Proof Verification   │
     └─────────────────────────────────┘             └─────────────────────────────────┘
```

### 2.1 Psychology & Naturalistic Decision Making

#### 1. Gary Klein (1998, 2009) — Recognition-Primed Decision (RPD) & Cognitive Task Analysis
* **Primary Sources**: *Sources of Power: How People Make Decisions* (MIT Press, 1998); *Streetlights and Shadows: Searching for the Keys to Adaptive Decision Making* (MIT Press, 2009).
* **Core Insight**: Classical rational-choice models demand enumerating all options, defining evaluation criteria, assigning weights, and computing a matrix. In naturalistic, high-stakes, time-pressured environments (firefighting, surgery, incident triage), experts do not do this. They practice **singular evaluation**:
  1. Pattern recognition matches situational cues to an internalized *prototype*.
  2. The expert immediately identifies the single most plausible course of action.
  3. They conduct a **mental simulation** of that action moving forward in time to spot physical barriers or failure modes.
  4. If a barrier is found, they adapt the plan; if it cannot be adapted, they discard it and simulate the next most plausible prototype.
* **Workbench Application**: Replaces combinatorial agent debate with singular simulation. In [grilling](file:///Users/berkcalisir/dev/field-kit/plugins/core/skills/grilling/SKILL.md) and postmortems, equips the agent with Cognitive Task Analysis (CTA)—a 4-pass interview protocol that extracts tacit engineering intuitions without questionnaire fatigue.

#### 2. John Sweller (1988, 2019) — Cognitive Load Theory (CLT) & Attention Hygiene
* **Primary Sources**: *Cognitive Load During Problem Solving: Effects on Learning* (Cognitive Science, 1988); *Cognitive Load Theory* (Springer, 2019).
* **Core Insight**: Working memory can only process $4 \pm 1$ interacting elements at once. Total cognitive load equals:
  $$L_{\text{total}} = L_{\text{intrinsic}} + L_{\text{germane}} + L_{\text{extraneous}}$$
  * $L_{\text{intrinsic}}$: Inherent difficulty of the domain (math, system race condition).
  * $L_{\text{germane}}$: Schema construction and memory consolidation.
  * $L_{\text{extraneous}}$: Non-functional drag introduced by the interface, presentation, split attention, or redundant text.
* **Workbench Application**: Modern AI agents routinely flood the context window with conversational preambles, redundant summaries, and detached references, causing severe **Split-Attention** and **Redundancy Effects**. Enforcing CLT mandates strict **Action-First** layouts: code diffs and paths lead the turn, narrative fluff is stripped, and human decision turns are capped at $4 \pm 1$ choices.

#### 3. Karl Friston (2010, 2022) — Active Inference & Epistemic Foraging
* **Primary Sources**: *The Free-Energy Principle: A Unified Brain Theory?* (Nat. Rev. Neurosci, 2010); Parr, Pezzulo & Friston, *Active Inference: The Free Energy Principle in Mind, Brain, and Behavior* (MIT Press, 2022).
* **Core Insight**: Biological and cognitive systems maintain structural integrity by minimizing variational free energy (surprise). Under expected free energy ($G$), action selection balances two formal drives:
  $$G(\pi) = -\underbrace{\mathbb{E}_{Q}[\ln P(o | \mathcal{C})]}_{\text{Extrinsic Value (Utility)}} - \underbrace{\mathbb{E}_{Q}[\text{KL}(Q(s | o, \pi) \parallel Q(s | \pi))]}_{\text{Epistemic Value (Information Gain)}}$$
* **Workbench Application**: Prevents "agent thrashing"—the common pathology where an LLM immediately modifies code when uncertain about a bug. An Active Inference gate requires that whenever the agent's posterior uncertainty over system state exceeds a threshold, *all mutating actions are hard-blocked until an epistemic probe (read-only grep, log slice, AST query) collapses the uncertainty*.

#### 4. Chris Argyris & Donald Schön (1978, 1983) — Double-Loop Learning & Reflective Practice
* **Primary Sources**: *Organizational Learning: A Theory of Action Perspective* (Addison-Wesley, 1978); *The Reflective Practitioner* (Basic Books, 1983).
* **Core Insight**:
  * **Single-Loop Learning**: Detects an error and adjusts behavior within existing governing variables (e.g. fix a syntax typo, adjust a loop counter).
  * **Double-Loop Learning**: Evaluates and modifies the underlying *governing variables* themselves (e.g. why did the type system allow this class of bug? why is our test harness blind to this state?).
* **Workbench Application**: Directly operationalizes field-kit's invariant: *"A correction earns a line after the second time."* After $N \ge 2$ occurrences of a defect class, the agent cannot close the ticket with a patch; it must trigger an audit of `learnings.md`, `AGENTS.md`, or the skill's detector rules.

---

### 2.2 Meta-Learning & Cognitive Retention

#### 5. Robert A. Bjork & Elizabeth L. Bjork (1992, 2020) — Desirable Difficulties & Dual-Memory Strength
* **Primary Sources**: *A New Theory of Disuse and an Analysis of the Effects of Spacing and Practice* (1992); *Desirable Difficulties in Learning* (2020).
* **Core Insight**: Human memory possesses two distinct, measurable dimensions:
  * **Storage Strength ($S$)**: How entrenched and interconnected a memory representation is in long-term memory. Increases monotonically with practice; does not decay.
  * **Retrieval Strength ($R$)**: Current ease of access/fluency of the memory trace. Constantly decays with time and interference.
  * **The Inverse Dynamics Axiom**: The gain in Storage Strength resulting from an act of retrieval is *inversely related* to current Retrieval Strength:
    $$\Delta S \propto \frac{1}{R}$$
    When an answer is easily retrieved (high $R$, e.g. immediately after reading or under passive review), storage strength gain $\Delta S$ approaches zero. This is the root cause of the **Illusion of Competence**.
* **Workbench Application**: Directly governs the GRE Vanguard module and the Obsidian Vault's pursuit drills. Replaces passive flashcard reviews with calibrated desirable difficulties: mandatory generation tests, delayed feedback, and systematic domain interleaving.

#### 6. Douglas Hofstadter (1995) — Fluid Concepts, Creative Analogies & Concept Slipnets
* **Primary Sources**: *Fluid Concepts and Creative Analogies: Computer Models of the Fundamental Mechanisms of Thought* (Basic Books, 1995).
* **Core Insight**: Creative cognition does not operate on fixed, brittle symbolic predicates; it operates on "slipnets"—conceptual graphs where concepts have varying degrees of slippage based on conceptual distance and contextual pressure. Hard problems are unblocked when a system identifies which rigid constraints can be systematically "slipped" into neighboring abstractions.
* **Workbench Application**: An architectural brainstorming skill that resolves deadlocks by mapping deep structural isomorphisms across disjoint domains (e.g. mapping operating system memory paging to LLM context management, or biological immune signaling to distributed consensus).

#### 7. Judea Pearl (2000, 2018) — Causal Inference & Counterfactual Debugging
* **Primary Sources**: *Causality: Models, Reasoning, and Inference* (Cambridge University Press, 2000); *The Book of Why* (Basic Books, 2018).
* **Core Insight**: The Ladder of Causation spans three distinct layers:
  1. **Association ($P(y|x)$)**: Observing correlations (what LLMs do by default).
  2. **Intervention ($P(y|do(x))$)**: Actively manipulating a variable while holding the graph structure constant.
  3. **Counterfactuals ($P(y_x|x', y')$)**: Retrospective reasoning about what would have happened in an alternate past.
* **Workbench Application**: Upgrades [craft:bug-fix](file:///Users/berkcalisir/dev/field-kit/plugins/craft/skills/bug-fix/SKILL.md) to formal causal attribution. The agent is barred from claiming an edit fixed an issue without establishing a minimal causal DAG and executing an explicit intervention ($do(x)$) that isolates confounding factors (cache hits, seed variance, environmental noise).

#### 8. Lev Vygotsky (1978) — Dynamic Scaffolding & Zone of Proximal Development (ZPD)
* **Primary Sources**: *Mind in Society: The Development of Higher Psychological Processes* (Harvard University Press, 1978); Wood, Bruner & Ross (1976).
* **Core Insight**: Cognitive growth occurs strictly within the Zone of Proximal Development—the band between tasks a learner can solve independently and tasks they cannot solve even with guidance. If an assistant does the work for the human, the skill atrophies; if the assistant provides zero support, the human experiences cognitive paralysis.
* **Workbench Application**: Protects human operator competence in the Learning Cockpit and academic pursuits. The agent implements **Fading Scaffolding**: dynamically titrating its responses from full implementation down to structural scaffolds, socratic nudges, and blind evaluation.

---

### 2.3 SOTA Agentic Workflows & System Paradigms (2025–2026)

#### 9. CoALA, ExpeL & Voyager — Experiential Trajectory Distillation
* **Primary Sources**: Sumers et al., *Cognitive Architectures for Language Agents (CoALA)* (arXiv:2309.02427, 2023); Zhao et al., *ExpeL: LLM Agents Are Experiential Learners* (AAAI 2024); Wang et al., *Voyager: An Open-Ended Embodied Agent with Large Language Models* (arXiv:2305.16291, 2023).
* **Core Insight**: Production agents in 2025–2026 achieve continual learning without weight updates by managing four distinct memory stores:
  * **Working Memory**: Active token context window.
  * **Episodic Memory**: Execution traces, tool results, and session logs (`transcript.jsonl`).
  * **Semantic Memory**: Domain concepts, schemas, and facts (`20_Concepts/`, Obsidian Vault).
  * **Procedural Memory**: Modular, executable skills, scripts, and detector rules (`plugins/*/skills/`).
* **Workbench Application**: Creates a zero-cloud bridge that extracts terminal-verified lessons from session transcripts (`transcript.jsonl`) and distills them into candidate Topology C skills in `plugins/shelf/` or invariant lines in `learnings.md`.

#### 10. Test-Time Compute Scaling & Worktree Tournaments
* **Primary Sources**: DeepSeek-R1 (2025); OpenAI o1/o3 System Cards (2024–2025); Process Reward Models (PRMs) in mathematical and code generation.
* **Core Insight**: Reasoning capability scales dramatically with test-time deliberation. For complex software engineering tasks, test-time exploration is most robustly conducted via **parallel rollout tournaments in isolated environments** rather than linear prompt retry loops.
* **Workbench Application**: Combines `core:using-git-worktrees` with an automated tournament harness. When an architectural Decision Ticket is open, the agent spawns $K=3$ candidate branches in disposable worktrees, subjects them to a frozen test suite and detector rules, and promotes the winning Pareto-optimal implementation.

---

## 3. Detailed Specifications for Candidate Skills

Below are the operational specifications for the 10 candidate skills slated for staging in `plugins/shelf/`.

| Slug | Category | Key Invariant / Mechanism | Fast Trigger |
|---|---|---|---|
| [`klein-rpd`](#31-klein-rpd) | Psychology | Singular mental simulation before option generation | Sizing up new systems, urgent triage |
| [`sweller-cognitive-load`](#32-sweller-cognitive-load) | Psychology | $4 \pm 1$ chunk limit; zero redundant context | Reviewing UI, CLI outputs, cockpits |
| [`friston-active-inference`](#33-friston-active-inference) | Psychology / Cybernetics | Hard-block mutation when state uncertainty is high | Debugging ambiguity, conflicting logs |
| [`argyris-double-loop`](#34-argyris-double-loop) | Psychology / Systems | Recurring bugs ($N \ge 2$) must audit governing rules | Repeated failures, rule drift |
| [`bjork-desirable-difficulties`](#35-bjork-desirable-difficulties) | Meta-Learning | Storage gain $\Delta S \propto 1/R$; anti-fluency gate | Designing GRE drills, retention loops |
| [`hofstadter-fluid-analogies`](#36-hofstadter-fluid-analogies) | Meta-Learning | Systematic constraint slippage along conceptual slipnets | Design deadlocks, novel architecture |
| [`pearl-causal-inference`](#37-pearl-causal-inference) | Meta-Learning / Rigor | Minimal causal DAG + $do(x)$ intervention requirement | Isolating flaky tests, race conditions |
| [`vygotsky-scaffolding`](#38-vygotsky-scaffolding) | Meta-Learning / Pedagogy | Fading scaffolding; never solve inside current ZPD | Academic coaching, concept acquisition |
| [`experiential-distillation`](#39-experiential-distillation) | Agentic Workflows | Transcript $\to$ terminal artifact $\to$ Topology C | Post-task harvesting, session closures |
| [`worktree-tournament`](#310-worktree-tournament) | Agentic Workflows | $K$-branch isolated rollouts evaluated on frozen oracle | High-stakes architectural decision tickets |

---

### 3.1 `klein-rpd`
* **Target Slug**: `plugins/shelf/skills/klein-rpd/`
* **Description**: "Naturalistic Decision Making via Recognition-Primed Decision (RPD) simulation and Cognitive Task Analysis (CTA). Explicit-only; invoke with /klein-rpd <topic>."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Singular Simulation)*: When addressing a technical crisis or architectural design, formulate exactly ONE prototype implementation that matches current cues. Mentally simulate its step-by-step execution forward in time. Only if simulation reveals an unfixable defect may you discard it for the next candidate.
  * *Rule 2 (The 80% Size-Up)*: Do not propose actions until situation awareness (cues, expectancies, causal factors) has been articulated.
  * *Rule 3 (CTA Interview Ladder)*: To extract tacit knowledge from the operator, follow: (1) Timeline Construction $\to$ (2) Decision Points $\to$ (3) Perceptual Cues ("What did you notice that an amateur wouldn't?") $\to$ (4) Counterfactual Probes ("If cue $X$ were absent, what would you have done?").

### 3.2 `sweller-cognitive-load`
* **Target Slug**: `plugins/shelf/skills/sweller-cognitive-load/`
* **Description**: "Cognitive Load Theory audit heuristics to minimize extraneous cognitive drag in agent outputs, CLI tools, and cockpits. Explicit-only; invoke with /sweller-cognitive-load <target>."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Action-First Lead)*: The first 3 lines of an agent turn must contain the file path, command, or concrete deliverable. Never bury actionable items beneath descriptive context.
  * *Rule 2 (Split-Attention Guard)*: Never separate an instruction from its code reference. Use clickable markdown links with exact line numbers.
  * *Rule 3 (Chunking Ceiling)*: Never offer more than $4 \pm 1$ actionable options in a interactive decision prompt.

### 3.3 `friston-active-inference`
* **Target Slug**: `plugins/shelf/skills/friston-active-inference/`
* **Description**: "Active inference control loop enforcing epistemic exploration (uncertainty reduction) before pragmatic exploitation (code mutation). Explicit-only; invoke with /friston-active-inference."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Epistemic Gate)*: If confidence in the root cause is $<85\%$, tool calls are restricted to read-only zero-token operations (`grep_search`, `find_by_name`, `view_file`, `git log`).
  * *Rule 2 (Entropy Reduction Metric)*: Select the inspection command that eliminates the maximum number of competing hypotheses simultaneously.
  * *Rule 3 (Prediction Error Registration)*: Before executing a modifying command, explicitly declare expected stdout/exit code. If the outcome deviates, halt and update the generative model before issuing another command.

### 3.4 `argyris-double-loop`
* **Target Slug**: `plugins/shelf/skills/argyris-double-loop/`
* **Description**: "Double-loop learning protocol for transforming recurring engineering failures into durable governing rule and detector updates. Explicit-only; invoke with /argyris-double-loop."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Recurrence Threshold)*: Any error that has occurred twice across sessions cannot be marked resolved by a code patch alone.
  * *Rule 2 (Governing Variable Audit)*: Identify which rule in `AGENTS.md`, `learnings.md`, or the skill definition failed to prevent the error.
  * *Rule 3 (Artifact Coupling)*: The resulting rule update must cite the exact failing command or diff artifact as proof of necessity.

### 3.5 `bjork-desirable-difficulties`
* **Target Slug**: `plugins/shelf/skills/bjork-desirable-difficulties/`
* **Description**: "Engineering memory retention via desirable difficulties, storage vs. retrieval strength dynamics, and anti-fluency gates. Explicit-only; invoke with /bjork-desirable-difficulties."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Anti-Fluency Gate)*: If a drill item is answered immediately with zero cognitive strain ($R \approx 1$), do not count it as a storage increase; space the next repetition at a wider interval.
  * *Rule 2 (Forced Generation)*: Never present multiple-choice options before the learner generates an initial hypothesis in free text or mental recall.
  * *Rule 3 (Interleaved Sets)*: Never practice homogeneous problem blocks (e.g. 10 consecutive rate problems). Interleave dissimilar problem classes to force category discrimination.

### 3.6 `hofstadter-fluid-analogies`
* **Target Slug**: `plugins/shelf/skills/hofstadter-fluid-analogies/`
* **Description**: "Generates creative system refactorings and breaks design deadlocks via conceptual slipnets and structural isomorphisms. Explicit-only; invoke with /hofstadter-fluid-analogies <topic>."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Constraint Rigidity Audit)*: List all system constraints and classify each as either 'Core Invariant' (immovable) or 'Incidental Structure' (slippable).
  * *Rule 2 (Conceptual Slippage Simulation)*: Systematically relax slippable constraints along their conceptual gradient (e.g., synchronous $\to$ queued $\to$ event-driven $\to$ file-based).
  * *Rule 3 (Cross-Domain Isomorphism)*: Map the blocked subsystem to an identical topological structure in biology, networking, or operating systems.

### 3.7 `pearl-causal-inference`
* **Target Slug**: `plugins/shelf/skills/pearl-causal-inference/`
* **Description**: "Formal causal root-cause analysis, Directed Acyclic Graph (DAG) modeling, and counterfactual debugging verification. Explicit-only; invoke with /pearl-causal-inference."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (No Correlation Without Graph)*: Before explaining a bug, draw the minimal causal DAG connecting inputs, environment variables, hidden states, and observed failure.
  * *Rule 2 (Do-Operator Isolation)*: To prove a fix, execute $do(X=x_0)$ (reproducing failure) followed by $do(X=x_1)$ (confirming fix) with all other DAG parents clamped.
  * *Rule 3 (Confounder Sweep)*: Actively verify that test success is not caused by unobserved confounders (disk caching, OS time jitter, random seed coincidence).

### 3.8 `vygotsky-scaffolding`
* **Target Slug**: `plugins/shelf/skills/vygotsky-scaffolding/`
* **Description**: "Dynamic pedagogical scaffolding that titrates AI assistance to keep the human in their Zone of Proximal Development without cognitive atrophy. Explicit-only; invoke with /vygotsky-scaffolding."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (ZPD Boundary Probe)*: Probe current operator mastery before offering solutions. If mastery is intermediate, supply only the diagnostic question.
  * *Rule 2 (Fading Assistance)*: As the operator logs correct solutions, step down assistance: Full Scaffold $\to$ Skeleton $\to$ Cue $\to$ Silent Observer.
  * *Rule 3 (Anti-Atrophy Invariant)*: Never write the final answer for an exercise that falls within the learner's active target skill zone.

### 3.9 `experiential-distillation`
* **Target Slug**: `plugins/shelf/skills/experiential-distillation/`
* **Description**: "Distills multi-turn session transcripts (transcript.jsonl) into verified procedural skills and detector rules with zero hallucination. Explicit-only; invoke with /experiential-distillation."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Terminal Evidence Coupling)*: Every candidate rule must cite an exact line or tool output from `transcript.jsonl`.
  * *Rule 2 (Topology C Target)*: Synthesize candidates directly into `plugins/shelf/skills/<slug>/` with the standard 5-file layout.
  * *Rule 3 (Zero Regression Validation)*: Verify that newly synthesized rules do not contradict standing invariants in `learnings.md`.

### 3.10 `worktree-tournament`
* **Target Slug**: `plugins/shelf/skills/worktree-tournament/`
* **Description**: "Parallel test-time compute scaling: runs $K$ candidate implementations in isolated git worktrees against a frozen verification oracle. Explicit-only; invoke with /worktree-tournament."
* **Frontmatter**: `disable-model-invocation: true`, `provenance.mode: research-synthesis`
* **Cheatsheet Decision Rules**:
  * *Rule 1 (Strict Isolation)*: Each candidate rollout executes in a dedicated git worktree (`../rollout-<id>`). Main working tree remains untouched.
  * *Rule 2 (Frozen Oracle)*: The verification script (`pytest`, `npm test`, custom AST linters) is read-only. Any modification to the test harness by a candidate triggers immediate disqualification.
  * *Rule 3 (Pareto Selection)*: Rank candidates by: (1) Zero regressions, (2) Execution latency / memory, (3) Smallest line diff. The winner is cherry-picked; runner-up worktrees are immediately deleted.

---

## 4. The Skill Pruning & Lean-Up Framework

As revealed by `inventory --cost`:
* **Total Skills**: 163 skills across 14 plugins.
* **Currently Routed Attention**: **3,093 characters** loaded into every conversation prompt across enabled plugins (`pstack`: 1044, `core`: 674, `meta`: 473, `craft`: 339, `ingest`: 286, `factory`: 177, `ondrej`: 100).
* **Shelf Advantage**: `plugins/shelf/` is switched OFF in the marketplace, costing **0 router characters**.

### 4.1 Pruning Rules

In accordance with [AGENTS.md](file:///Users/berkcalisir/dev/field-kit/AGENTS.md):
1. **The Attention Budget Rule**: Every character of description text in an enabled plugin competes for attention in every session.
2. **The Explicit-Only Conversion**: Any skill that does not require proactive model routing must have `disable-model-invocation: true` added to its YAML frontmatter. This drops its router character cost to **0**.
3. **The Deletion Bar**:
   > *"A skill is deleted the first time it routes you wrong, or the first time you reach for it and find it broken. Not filed, not disabled — deleted, in that session, by whoever hit it."*
4. **The Shelving Protocol**: Skills that represent valid methodology but are not part of current daily life pursuits (`00_Life_Atlas.md`) must be moved to `plugins/shelf/`.

### 4.2 Lean-Up Audit Targets for Tomorrow

1. **`pstack` Audit**:
   - `pstack` currently consumes **1,044 routed characters** across 43 skills.
   - Many of these are highly specialized TypeScript/Next.js/React best practices that should only be invoked by name or when working in web repositories.
   - Convert non-core `pstack` skills to `disable-model-invocation: true`.
2. **`core` Audit**:
   - `core` currently consumes **674 routed characters** across 21 skills.
   - Keep only the essential meta-router: `flow`.
   - Ensure execution skills like `writing-plans`, `subagent-driven-development`, and `verification-before-completion` are routed through `flow` or reached explicitly.
3. **`ondrej` Audit**:
   - Verify that all dangerous command guardrails remain deterministic and zero-token.

---

## 5. Implementation Roadmap

### Phase 1: Staging to Shelf (Tomorrow Morning)
1. Add the 10 candidate entries to `plugins/ingest/skills/book-to-skill/reading-list.md` under `[ ] Queued`.
2. Generate Topology C skeletons in `plugins/shelf/skills/<slug>/` using `book-to-skill` Research Synthesis (Mode B).
3. Ensure all staged skills include `disable-model-invocation: true` to incur zero router cost.

### Phase 2: Skill Lean-Up Pass (Tomorrow Afternoon)
1. Run `python3 plugins/core/skills/flow/scripts/inventory --cost` before edits.
2. Sweep `plugins/pstack/skills/` and apply `disable-model-invocation: true` to specialized framework skills.
3. Run `bin/check-manifests` and `bin/check-agent-rules` to guarantee zero regressions.
4. Verify router character reduction (target: cut loaded router characters from 3,093 to $<1,500$).

### Phase 3: Targeted Promotion
* Promote skills from `plugins/shelf/` to active plugins (`core`, `vault`, `craft`) only when an active pursuit in `00_Life_Atlas.md` reaches for them.

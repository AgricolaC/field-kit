# PRD: GRE Adaptive Prep Kit & Dual-Resolution FSRS / Rasch-MST Engine

**Document Status:** Approved  
**Author:** Field-Kit Core / Operator  
**Date:** 2026-09-17 (Amended — Psychometric & Statistical Hardening)  
**Companion ADR:** [ADR 0016: GRE Dual-Resolution Adaptive Engine](../adr/0016-gre-dual-resolution-adaptive-engine.md)  
**Parent Contract:** `30_Academic Operations/GRE/PURSUIT.md` (Target: 337+ / 170Q Zero-Defect)

---

## 1. Problem Statement & Operational Stakes

The operator is executing an accelerated ultralearning campaign targeting:
- **Quantitative Reasoning: 170** (~91st–96th percentile; top of curve heavily compressed by STEM pools / zero margin of error across 27 questions).
- **Verbal Reasoning: 167+** (~98th percentile / max $\le 1$–2 misses across 27 questions).
- **Analytical Writing: $\ge 4.5$** (Evaluated independently via `awa.html` under the official 6.0 scoring rubric; decoupled from the adaptive multi-stage testing engine).

### The Core Failure Modes of Prior Systems
1. **Manual Prose Error Tracking Decay**: Qualitative error narratives in markdown files introduce cognitive friction and decay rapidly. Subjective prose cannot be queried algorithmically to select daily drills.
2. **Commercial Test Prep Vendor Lock-in & Synthetic Drift**: Commercial platforms (e.g. ETS Total Access at $100+) gate review screens behind expiring 90-day vouchers, burn tests after a single adaptive run, and obfuscate difficulty parameters. Third-party prep banks introduce synthetic drift, violating ETS axiomatic invariants.
3. **The Psychometric Split (Memory Decay vs. Instant Ability)**: Spaced repetition systems (FSRS) track memory decay over elapsed time but cannot measure instant latent ability $\theta$ or govern section-adaptive Multi-Stage Testing (MST). Standard IRT / psychometrics calculates ability but ignores forgetting curves.
4. **Cognitive Atrophy via AI Over-Assistance**: When an AI assistant directly derives or solves problems, the learner's working memory remains passive (strictly forbidden by ADR 0015 / `vault:vygotsky-scaffolding`).

### The Objective
Deliver a **zero-maintenance, zero-external-cost, dual-interface GRE training kit** that couples:
- **FSRS-5** for memory decay & daily weakness retrieval.
- **Rasch (1-PL IRT) / EAP** for item difficulty seeding, mock section dynamic allocation, and authentic scaled score estimation ($130 - 170$).
- **Vygotsky Scaffolding** for titrated anti-atrophy tutoring in chat.
- **Standalone HTML Simulator** for realistic 12Q/15Q timed sections with zero API dependencies.

---

## 2. Invariants & Operating Philosophy

1. **The Anti-Atrophy Invariant (Vygotsky Scaffolding)**:
   The system shall NEVER reveal the solution or full derivation to a target problem upon failure. Incorrect responses trigger the 5-tier assistance ladder (Tier 0 Mirror $\to$ Tier 1 Socratic Cue $\to$ Tier 2 Method Anchor $\to$ Tier 3 Partial Setup $\to$ Tier 4 Isomorphic Clone).
2. **The Anti-Prose Invariant (Objective Automated Telemetry)**:
   Zero prose journals for tracking errors. Every question interaction automatically logs objective numerical metrics (latency, outcome, scaffold tier, pacing flag) to root `.understory/gre_telemetry.sqlite`. FSRS ratings (`AGAIN`, `HARD`, `GOOD`, `EASY`) are deterministically derived by rule.
3. **Dual-Resolution Memory Scheduling (FSRS-5)**:
   - **Item Instances**: FSRS-5 models memory retention $R(t, S)$ and spaced re-encounter intervals for specific authentic questions.
   - **Archetypes (Skill Categories)**: Act as retrievability aggregators and selection weights for daily weakness drills, avoiding conflicting duplicate FSRS memory traces.
4. **Multi-Stage Testing (MST) & EAP Psychometric Alignment**:
   Mock exams simulate authentic ETS section adaptivity. Section 1 performance dynamically routes Section 2 (Easy, Medium, Hard) while preserving content domain quotas and stimulus-set integrity. Final scores are estimated via Expected A Posteriori (EAP) IRT cross-form equating under the calibrated Rasch scale ($S = 21.0$).
5. **Zero-Defect Ceiling Invariant**:
   A perfect reported score of 170 requires answering all 27 questions correctly ($27/27$) on a Hard-routed form. Any single miss ($26/27$) strictly yields $\le 169$, directly enforcing the parent contract (`PURSUIT.md §2`).
6. **Zero External API Cost**:
   All interactive tutoring, question indexing, and evaluations execute inside local compute and existing IDE subscription credits. Zero external pay-per-token API keys.
7. **Vault Contract Rule 4 (Clean Machine Seam)**:
   Dynamic attempt logs, FSRS parameters, and telemetry state reside exclusively in root `.understory/gre_telemetry.sqlite`. Markdown notes remain pristine human prose.
8. **Axiomatic Ground Truth & Item Provenance**:
   All Quant and Verbal items adhere strictly to `vault:ets-math-invariants` and `vault:ets-verbal-invariants`. Items carry an enforced provenance enum (`ets_published`, `derived`, `excluded`). Items with `provenance = excluded` (e.g. unverified test-room recollections) are strictly unloadable by the engine. Practice items draw exclusively from legitimate official publications owned by the operator.

---

## 3. Domain Glossary & Anti-Synonyms

- **Archetype**: An abstract mathematical or verbal failure pattern (e.g., `QC_Quadratic_Signs`, `SE_Contrast_Signpost`).
  - *_Avoid_*: tag, topic, category, label.
- **Item**: A concrete, authentic GRE practice problem with a unique identifier and formal question schema.
  - *_Avoid_*: card, task, prompt.
- **Stimulus**: A shared reading passage or data interpretation chart/figure that anchors 2–4 associated questions.
  - *_Avoid_*: context, text, prompt block.
- **Latent Ability ($\theta$)**: The user's estimated instantaneous skill rating on the $130 - 170$ GRE scale.
  - *_Avoid_*: IQ, rank, level.
- **Item Difficulty ($b_i$)**: The calibrated difficulty parameter of a question on the $130 - 170$ GRE scale.
  - *_Avoid_*: weight, complexity.
- **Smart Sprint**: An adaptive drill session that queries the FSRS telemetry database to surface items from the most lapsed Archetypes.
  - *_Avoid_*: quiz, test, practice set.
- **Mock Section**: A timed 12-question or 15-question test block adhering to the ETS Multi-Stage Testing allocation blueprint.
  - *_Avoid_*: exam, mock test, practice exam.

---

## 4. System Architecture & Modular Seams

```
+---------------------------------------------------------------------------------+
|                              Dual-Interface Layer                               |
|                                                                                 |
|   In-Chat Session Runner (Antigravity)        Standalone Exam Runner (HTML)     |
|   - Interactive Micro-drills (3-5 Qs)        - 12Q/15Q Timed Mock Sections      |
|   - Inline KaTeX & Socratic Dialogue         - Fullscreen Multi-Stage Simulator |
|   - Live Vygotsky Titration                  - Stimulus-Aware Layout (RC/DI)    |
+---------------------------------------+-----------------------------------------+
                                        |
                                        v
+---------------------------------------------------------------------------------+
|                                Execution Engine                                 |
|                                                                                 |
|   - Behavioral Pacing Protocols (60s flag-and-advance / 120s max)                |
|   - Vygotsky Scaffolding Controller (Tiers 0 to 4)                              |
|   - Total Deterministic Rating Mapper (Zero undefined intervals)                |
|   - MST Section Generator & Bin-Packing Stimulus Allocator                      |
|   - Exposure Tracker & Pool Exhaustion Refusal Guard                            |
+--------------------+------------------------------------+-----------------------+
                     |                                    |
                     v                                    v
+----------------------------------------+ +--------------------------------------+
|          FSRS-5 Retention Kernel       | |        Rasch (1-PL) / EAP Engine     |
|  - Manages Memory Decay over Time (t)  | |  - Calibrated Scale Constant (S=21.0) |
|  - Item-Level States (S_item, D_item)  | |  - Frozen Item Seed Difficulties (b) |
|  - Archetype Priority Aggregator       | |  - Cross-Form EAP IRT Equating       |
|  - Exam Horizon Interval Clamping      | |  - Non-linear 170 Ceiling Guard      |
+--------------------+-------------------+ +------------------+-------------------+
                     |                                        |
                     +-------------------+--------------------+
                                         |
                                         v
+---------------------------------------------------------------------------------+
|               Vault-Root Telemetry (.understory/gre_telemetry.sqlite)           |
|  - PRAGMA foreign_keys = ON; Performance Indexes                                |
|  - Tables: stimuli, archetypes, items, attempts, ability_history, section_runs  |
+---------------------------------------------------------------------------------+
```

---

## 5. Psychometric & Allocation Specifications

### 5.1 Item Difficulty Seeding ($b_i$) & Psychometric Scale

The probability of answering question $i$ correctly given ability $\theta$ and difficulty $b_i$ is governed by the 1-Parameter Logistic (Rasch) function scaled to the GRE score distribution.

#### Derivation of the Scale Constant ($S = 21.0$):
The standard Elo scaling constant of $400$ assumes ratings spanning thousands of points. For the 40-point GRE scale ($130 - 170$) with section standard deviation $\sigma \approx 9.1$, the logistic scaling constant is:
$$S = \sigma \cdot \ln(10) \approx 9.1 \times 2.3026 \approx 21.0$$

The Rasch response probability is therefore:
$$P(\text{correct} \mid \theta, b_i) = \frac{1}{1 + 10^{(b_i - \theta) / 21.0}}$$

#### Realistic Psychometric Discrimination Check:
- $\theta = 170, b = 134$ (Level 1): $P = 0.980$ (Consistent mastery)
- $\theta = 170, b = 150$ (Level 3): $P = 0.898$ (High reliability)
- $\theta = 170, b = 166$ (Level 5): $P = 0.607$ (Authentic stretch discrimination)
- $\theta = 150, b = 150$ (Medium router): $P = 0.500$ (Fair benchmark)
- $\theta = 130, b = 170$ (Hard stretch): $P = 0.012$ (Near-zero chance)

#### Item Difficulty Seeding vs. Population Calibration:
Under a single examinee ($n = 1$), ability $\theta$ and item difficulty $b_i$ are mathematically not jointly identifiable. Items receive fixed seed difficulties mapped from official ETS tiers and are **frozen** to prevent synthetic drift:

| Official ETS Tier | Derived Level | Seed Difficulty ($b_i$) | Psychometric Benchmark |
| :--- | :--- | :--- | :--- |
| **Easy** | **Level 1** | **134** | Direct calculation ($>90\%$ accuracy) |
| **Easy** | **Level 2** | **142** | Single-formula application, straightforward TC |
| **Medium** | **Level 3** | **150** | Standard benchmark; typical Section 1 router problem |
| **Hard** | **Level 4** | **158** | Multi-step algebra, geometry with hidden bounds, 3-blank TC |
| **Hard** | **Level 5** | **166** | Extreme QC sign traps, subtle distractor SE, dense 3D geometry |

#### Ability Update Decoupling:
- **Daily Weakness Drills**: FSRS-only. $\theta$ does NOT update during spaced retrieval practice on previously seen items to prevent memory-contaminated inflation.
- **First Exposures & Mock Exams**: $\theta$ is estimated via Expected A Posteriori (EAP) across the complete response vector.

---

### 5.2 Multi-Stage Testing (MST) Dynamic Section Allocation

The Shorter GRE implements section-level adaptivity:

```
                         [ Section 1: Medium Router ]
                       (12 Questions, Target Mean b = 150.0)
                                     │
           ┌─────────────────────────┼─────────────────────────┐
           ▼                         ▼                         ▼
   Section 1 Score:          Section 1 Score:          Section 1 Score:
     0 – 4 Correct             5 – 8 Correct            9 – 12 Correct
           │                         │                         │
           ▼                         ▼                         ▼
   [ Section 2: Easy ]      [ Section 2: Medium ]     [ Section 2: Hard ]
     (15 Qs, Mean b = 141.5)   (15 Qs, Mean b = 150.0)   (15 Qs, Mean b = 159.6)
     Score Ceiling: <= 153     Score Ceiling: <= 162     Score Ceiling: 170
```

#### Complete Content & Type Allocation Blueprint:

1. **Quant Section 1 (Router — 12 Qs, 21 min, Target Mean $b = 150.0$)**:
   - Types: 4 Quantitative Comparison, 5 Multiple Choice (Single/Multi), 3 Numeric Entry.
   - Domains: 3 Arithmetic, 3 Algebra, 3 Geometry, 3 Data Analysis (includes 1 indivisible 3-question DI stimulus set).
   - Difficulty: 2 Level-2 ($b = 142$), 8 Level-3 ($b = 150$), 2 Level-4 ($b = 158$) $\to$ Mean $b = 150.0$.
2. **Quant Section 2 (Adaptive — 15 Qs, 26 min)**:
   - Types: 5 Quantitative Comparison, 7 Multiple Choice, 3 Numeric Entry.
   - Domains: 4 Arithmetic, 4 Algebra, 3 Geometry, 4 Data Analysis (includes 1 indivisible 3-question DI stimulus set).
   - Pools:
     - **Easy Pool**: 4 Level-1, 8 Level-2, 3 Level-3 $\to$ Mean $b = 141.5$.
     - **Medium Pool**: 3 Level-2, 9 Level-3, 3 Level-4 $\to$ Mean $b = 150.0$.
     - **Hard Pool**: 2 Level-3, 8 Level-4, 5 Level-5 $\to$ Mean $b = 159.6 \approx 160.0$.
3. **Verbal Section 1 (Router — 12 Qs, 18 min, Target Mean $b = 150.0$)**:
   - Types: 2 TC 1-blank, 1 TC 2-blank, 1 TC 3-blank (4 TC total); 3 Sentence Equivalence; 5 Reading Comprehension (1 Short passage with 2 Qs, 1 Medium passage with 3 Qs).
   - Difficulty: 2 Level-2, 8 Level-3, 2 Level-4 $\to$ Mean $b = 150.0$.
4. **Verbal Section 2 (Adaptive — 15 Qs, 23 min)**:
   - Types: 2 TC 1-blank, 2 TC 2-blank, 2 TC 3-blank (6 TC total); 4 Sentence Equivalence; 5 Reading Comprehension (1 Long passage with 3 Qs, 1 Critical Reasoning passage with 1 Q, 1 Short passage with 1 Q).
   - Easy / Medium / Hard difficulty pool mixes mirror Quant specifications.

#### Stimulus-Set Integrity Pass:
RC passages and Data Interpretation figures must be allocated as indivisible clusters. The generator bin-packs stimulus clusters into section quotas; questions sharing a `stimulus_id` are never separated or pulled in isolation.

#### Exposure Tracking & Pool Exhaustion Refusal:
Items maintain a `seen_count`. The generator asserts: $\text{unseen items} \ge \text{blueprint quota}$ across all required (domain, type, difficulty) buckets. If unseen pool depth is insufficient, the engine refuses generation with an `InsufficientPoolDepthError` rather than silently repeating questions.

---

### 5.3 Scaled Score Calculation: Cross-Form EAP Equating & Monotonic Ceiling

Raw scoring with linear modifiers is discarded. Under the 1-Parameter Logistic (Rasch) formulation, the raw test score $S_{\text{raw}} = \sum u_i$ is a sufficient statistic for latent ability $\theta$ within any fixed test form. The response pattern carries zero within-form information about ability $\theta$: missing an easy item versus missing a hard item within the same 27-item section yields mathematically identical likelihoods up to an item-dependent multiplicative constant that cancels in the posterior distribution. Scoring within a single form is strictly monotonic in raw score.

The genuine psychometric function of Expected A Posteriori (EAP) IRT is **cross-form equating** across adaptive multi-stage test paths (Section 2 Easy, Medium, Hard). Because Section 2 difficulty varies substantially based on Section 1 routing ($b \approx 141.5$ vs $150.0$ vs $159.6$), an examinee achieving 20/27 on a Hard-routed section faces a far more difficult pool than one achieving 20/27 on a Medium section. EAP numerical quadrature evaluates the complete item difficulty parameter vector $\mathbf{b}$ of the routed form, replacing ad-hoc additive score modifiers ($\pm 2.5$) with principled psychometric equating.

Latent ability $\hat{\theta}$ is estimated from the response vector $\mathbf{u} = (u_1, u_2, \dots, u_{27})$:

$$\hat{\theta} = \frac{\int_{130}^{170} \theta \, L(\theta \mid \mathbf{u}) \, p(\theta) \, d\theta}{\int_{130}^{170} L(\theta \mid \mathbf{u}) \, p(\theta) \, d\theta}$$

where:
$$L(\theta \mid \mathbf{u}) = \prod_{i=1}^{27} P(\text{correct} \mid \theta, b_i)^{u_i} \left(1 - P(\text{correct} \mid \theta, b_i)\right)^{1 - u_i}$$
and $p(\theta) = \mathcal{N}(\mu_0 = 150.0, \sigma_0^2 = 9.0^2)$ is a weakly informative Gaussian prior. Numerical integration uses 41-point quadrature over $\theta \in [130, 170]$.

#### Monotonic Ceiling Invariant & Score Equating (-1 Rule):
Because Gaussian prior shrinkage ($\sigma_0 = 9.0$) pulls extreme estimates toward the prior mean ($150.0$), the raw EAP estimate $\hat{\theta}$ saturates at $\approx 168.12$ for a perfect $27/27$ paper.

To eliminate ceiling compression and strictly enforce the zero-defect protocol from `PURSUIT.md §2`, reported scaled scores are derived via a single equating function $f_{\text{pool}}(\hat{\theta})$ applied **identically to all three routes**. This function is estimated from routed-form EAP under the pool calibration of §5.2; **it is not an ETS-published conversion.** ETS publishes no raw-to-scaled table for the Shorter GRE, so none is claimed here.

$f_{\text{pool}}$ is anchored on the Hard form at one scaled point per raw point, and extended below $\hat{\theta}_{\text{hard}}(0) = 134.22$ by linear continuation of the anchor slope ($0.875$ scaled points per $\theta$ point):

$$f_{\text{pool}}\left(\hat{\theta}_{\text{hard}}(r)\right) = 143 + r, \qquad r = 0, 1, \dots, 27$$

Because one function serves every route, cross-form ordering is a *consequence* of the $\hat{\theta}$ estimates rather than a per-route adjustment, and no additive modifiers or hardcoded caps appear anywhere in the scoring path.

**Reachable raw ranges follow from the §5.2 routing cutoffs; they are not stipulated caps.** A route is entered only via its Section 1 band, and Section 1 contributes to the 27-item total, so each route's attainable total is bounded on both ends:

| Route | Section 1 band | Reachable raw | Reported range |
| :--- | :--- | :--- | :--- |
| Easy | $0-4$ | $0-19$ | $141-156$ |
| Medium | $5-8$ | $5-23$ | $146-163$ |
| Hard | $9-12$ | $9-27$ | $152-170$ |

The Easy ceiling of $156$ and Medium ceiling of $163$ are therefore **derived**, replacing the previously asserted $\le 153$ / $\le 162$ caps. Full conversion, every reachable pair:

**Hard-routed Section 2** (raw 9–27):

| Raw | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Scaled** | 152 | 153 | 154 | 155 | 156 | 157 | 158 | 159 | 160 | 161 | 162 | 163 | 164 | 165 | 166 | 167 | 168 | 169 | 170 |

**Medium-routed Section 2** (raw 5–23):

| Raw | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Scaled** | 146 | 147 | 148 | 148 | 149 | 150 | 151 | 152 | 153 | 154 | 155 | 156 | 156 | 157 | 159 | 160 | 161 | 162 | 163 |

**Easy-routed Section 2** (raw 0–19):

| Raw | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Scaled** | 141 | 141 | 142 | 142 | 143 | 144 | 145 | 145 | 146 | 147 | 148 | 148 | 149 | 150 | 151 | 152 | 153 | 154 | 155 | 156 |

**Monotonicity Invariants:**
1. **Strict Monotonicity (Hard route)**: for every $r \in [9, 26]$, $\text{Score}(r + 1) > \text{Score}(r)$. Zero ceiling collapse and zero floor collapse across the entire reachable range: all $19$ reachable raw scores map to $19$ distinct scaled scores ($152$ through $170$).
2. **Zero-Defect Ceiling**: $\text{Score} = 170$ if and only if $S_{\text{raw}} = 27/27$ on a Hard-routed section. Any single omission or error strictly yields $\le 169$, and $26/27 \implies 169$, $25/27 \implies 168$.
3. **Non-Decreasing (all routes)**: for every route and every reachable $r$, $\text{Score}(r + 1) \ge \text{Score}(r)$. Ties occur on the Easy and Medium routes only, and are *psychometric rather than artifactual*: at the bottom of the Easy form all items sit at $b \le 150$, so raw $0$ through $4$ span just $2.15$ $\theta$ points ($131.98 \to 134.13$) and the posterior cannot resolve them to distinct scaled points. No tie run exceeds two raw scores on any route.
4. **Cross-Form Ordering**: at equal raw score, $\text{Score}_{\text{easy}}(r) < \text{Score}_{\text{medium}}(r) < \text{Score}_{\text{hard}}(r)$ for every $r$ reachable on all three routes ($9 \le r \le 19$). Harder routed forms are strictly rewarded.
5. **Reported Floor**: the lowest attainable report is $141$ (Easy route, $0/27$). This floor is a consequence of the $\mathcal{N}(150.0, 9.0^2)$ prior and the pool's difficulty span, **not** a property of the ETS scale; the engine makes no claim to resolve ability below it.

---

### 5.4 FSRS-5 Scheduling & Exam Horizon Clamping

| Dimension | **FSRS-5 Memory Kernel** | **Rasch EAP / MST Engine** |
| :--- | :--- | :--- |
| **Primary State** | Elapsed time $t$, Stability $S$, Retrievability $R(t, S)$ | Latent ability $\theta$, Item difficulty $b_i$ |
| **Operational Scope** | **Daily Weakness Drills (`/drill smart N`)** | **Mock Exams (`/mock [quant\|verbal]`)** |
| **Primary Goal** | Minimize forgetting decay across item instances | Realistic multi-stage routing & scaled score prediction |
| **State Output** | Next review timestamp, Stability $S$, Difficulty $D$ | Scaled score ($130-170$), ability $\theta$ trajectory |

#### Exam Horizon Clamp (Target Date: 2026-10-31):
Standard FSRS grows stability indefinitely. With an active exam target date, scheduled intervals are clamped:
$$I_{\text{scheduled}} = \min\left(I_{\text{fsrs}}, \max\left(1, \left\lfloor 0.5 \times \text{days\_to\_exam} \right\rfloor\right)\right)$$
No review interval is ever scheduled past test day.

#### Archetype Selection Weights:
Archetypes do not carry independent FSRS memory traces. They aggregate item retrievability to weight drill selection:
$$\text{Weight}(\text{Archetype}) = \frac{\sum_{i \in \text{Archetype}} (1 - R_i) \cdot (1 + \text{lapses}_i)}{N_{\text{items}}}$$

---

### 5.5 Total Deterministic Rating Mapper

Pacing behavior is separated from rating thresholds:
- **Behavioral Circuit Breaker**: If no solution path is mapped by second 60, flag and advance (PURSUIT §2).
- **Latency Telemetry Benchmarks**: Quant benchmark $80\text{s}$ (16m / 12Q pace); Verbal benchmark $60\text{s}$. Hard ceiling timeout: Quant $120\text{s}$, Verbal $90\text{s}$.

Every interaction tuple $(result, scaffold\_tier, latency)$ maps deterministically to a rating with **zero undefined intervals**:

| Outcome | Scaffold Tier | Quant Latency | Verbal Latency | Derived Rating |
| :--- | :---: | :---: | :---: | :---: |
| **Incorrect ($0$)** | Any ($0-4$) | Any | Any | **AGAIN (1)** |
| **Correct ($1$)** | Tier $\ge 2$ | Any | Any | **AGAIN (1)** |
| **Correct ($1$)** | Any ($0-4$) | $> 120\text{s}$ | $> 90\text{s}$ | **AGAIN (1)** |
| **Correct ($1$)** | Tier $1$ (Socratic) | $\le 120\text{s}$ | $\le 90\text{s}$ | **HARD (2)** |
| **Correct ($1$)** | Tier $0$ (Unassisted) | $(80\text{s}, 120\text{s}]$ | $(60\text{s}, 90\text{s}]$ | **HARD (2)** |
| **Correct ($1$)** | Tier $0$ (Unassisted) | $[40\text{s}, 80\text{s}]$ | $[25\text{s}, 60\text{s}]$ | **GOOD (3)** |
| **Correct ($1$)** | Tier $0$ (Unassisted) | $< 40\text{s}$ | $< 25\text{s}$ | **EASY (4)** |

---

## 6. Telemetry Store Schema (`.understory/gre_telemetry.sqlite`)

Location: Root `.understory/gre_telemetry.sqlite` (vault root, git-ignored).

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stimuli (
    id TEXT PRIMARY KEY,               -- e.g. rc_passage_2014_v1_p3
    type TEXT NOT NULL CHECK(type IN ('rc_passage', 'di_chart', 'di_table')),
    provenance TEXT NOT NULL CHECK(provenance IN ('ets_published', 'derived', 'excluded')),
    body TEXT NOT NULL,                -- Passage text or chart markdown description
    figure_asset TEXT,                 -- Local path to diagram/SVG/PNG asset
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS archetypes (
    id TEXT PRIMARY KEY,               -- e.g. quant:qc:quadratic_signs
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    measure TEXT NOT NULL CHECK(measure IN ('QC', 'MC', 'Numeric', 'TC', 'SE', 'RC')),
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,               -- e.g. ets_quant_review_q42
    stimulus_id TEXT REFERENCES stimuli(id) ON DELETE SET NULL,
    archetype_id TEXT NOT NULL REFERENCES archetypes(id),
    provenance TEXT NOT NULL CHECK(provenance IN ('ets_published', 'derived', 'excluded')),
    source TEXT NOT NULL,              -- e.g. gre-math-review.pdf:p42
    question_type TEXT NOT NULL CHECK(question_type IN (
        'QC', 'MC_SINGLE', 'MC_MULTI', 'NUMERIC',
        'TC_1', 'TC_2', 'TC_3', 'SE', 'RC_SINGLE', 'RC_MULTI', 'RC_SELECT'
    )),
    question_data JSON NOT NULL,       -- KaTeX stem, choices, answer key, distractor notes
    b_difficulty REAL NOT NULL CHECK(b_difficulty BETWEEN 130.0 AND 170.0),
    fsrs_stability REAL NOT NULL,
    fsrs_difficulty REAL NOT NULL CHECK(fsrs_difficulty BETWEEN 1.0 AND 10.0),
    due_timestamp INTEGER NOT NULL,
    last_review_timestamp INTEGER,
    reps INTEGER DEFAULT 0,
    lapses INTEGER DEFAULT 0,
    seen_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS section_runs (
    id TEXT PRIMARY KEY,               -- UUID
    timestamp INTEGER NOT NULL,
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    s1_raw INTEGER NOT NULL CHECK(s1_raw BETWEEN 0 AND 12),
    s2_routed_pool TEXT NOT NULL CHECK(s2_routed_pool IN ('easy', 'medium', 'hard')),
    s2_raw INTEGER NOT NULL CHECK(s2_raw BETWEEN 0 AND 15),
    total_raw INTEGER NOT NULL CHECK(total_raw BETWEEN 0 AND 27),
    estimated_theta REAL NOT NULL,
    scaled_score INTEGER NOT NULL CHECK(scaled_score BETWEEN 130 AND 170),
    response_vector JSON NOT NULL      -- Array of {item_id, b_i, u_i, latency}
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id TEXT NOT NULL REFERENCES items(id),
    section_run_id TEXT REFERENCES section_runs(id) ON DELETE SET NULL,
    timestamp INTEGER NOT NULL,
    latency_seconds REAL NOT NULL CHECK(latency_seconds >= 0.0),
    result INTEGER NOT NULL CHECK(result IN (0, 1)),
    scaffold_tier INTEGER NOT NULL CHECK(scaffold_tier BETWEEN 0 AND 4),
    pacing_flag TEXT NOT NULL CHECK(pacing_flag IN ('fast', 'on_pace', 'slow', 'timeout', 'aborted')),
    derived_rating INTEGER NOT NULL CHECK(derived_rating BETWEEN 1 AND 4),
    context TEXT NOT NULL CHECK(context IN ('drill', 'mock_s1', 'mock_s2'))
);

CREATE TABLE IF NOT EXISTS ability_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    domain TEXT NOT NULL CHECK(domain IN ('quant', 'verbal')),
    theta REAL NOT NULL CHECK(theta BETWEEN 130.0 AND 170.0),
    standard_error REAL NOT NULL,
    source_event TEXT NOT NULL CHECK(source_event IN ('mock_exam', 'diagnostic_sprint')),
    section_run_id TEXT REFERENCES section_runs(id) ON DELETE SET NULL
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_items_due ON items(due_timestamp, provenance);
CREATE INDEX IF NOT EXISTS idx_items_archetype ON items(archetype_id);
CREATE INDEX IF NOT EXISTS idx_attempts_item ON attempts(item_id);
CREATE INDEX IF NOT EXISTS idx_attempts_section ON attempts(section_run_id);
CREATE INDEX IF NOT EXISTS idx_stimuli_type ON stimuli(type);
```

---

## 7. Functional Requirements & Checkable Acceptance Criteria

### In Scope
- [ ] **Dual Psychometric Kernel (`gre_engine.py`)**: Couples pure-Python FSRS-5 (`plugins/vault/scripts/srs/fsrs.py`) with calibrated Rasch EAP ability estimation ($S = 21.0$).
- [ ] **Root SQLite Telemetry Store**: Embedded zero-dependency database at `.understory/gre_telemetry.sqlite` with strict CHECK constraints and PRAGMA foreign keys enabled.
- [ ] **MST Section Generator**: Dynamic 12Q/15Q section allocation honoring domain quotas, stimulus-set integrity, and adaptive cutoffs ($0-4, 5-8, 9-12$).
- [ ] **EAP Scaled Score Calculator**: Numerical quadrature over response vectors with monotonic ceiling equating ($27/27 \implies 170$, $26/27 \implies 169$, $25/27 \implies 168$).
- [ ] **Antigravity In-Chat Socratic Runner**: Interactive session loop enforcing Vygotsky Tiers 0–4 and formatting equations with KaTeX.
- [ ] **Standalone HTML Mock Section Simulator**: Single-file runner (`gre_section_runner.html`) with countdown timers, mark-for-review screen, ETS 4-function calculator, and JSON export.
- [ ] **CLI / Agent Command Interface**: Commands for `/drill smart [N]`, `/drill [archetype] [N]`, `/mock [quant|verbal]`, and `/gre-stats`.

### Checkable Acceptance Criteria
1. **Score Map Totality & Zero-Defect Ceiling**: A property test enumerates **every** reachable $(\text{route}, r)$ pair — Easy $r \in [0, 19]$, Medium $r \in [5, 23]$, Hard $r \in [9, 27]$, $58$ pairs in total — and asserts, with no pair excluded: (a) a score of $170$ is reported IF AND ONLY IF $S_{\text{raw}} = 27/27$ on a Hard-routed section, with $26/27 \implies 169$ and $25/27 \implies 168$; (b) on the Hard route, $\text{Score}(r + 1) > \text{Score}(r)$ **strictly** for all $r \in [9, 26]$, so all $19$ reachable raw scores yield $19$ distinct scaled scores (no ceiling *or* floor collapse); (c) on the Easy and Medium routes, $\text{Score}(r + 1) \ge \text{Score}(r)$, with no run of equal scores longer than two raw points; (d) $\text{Score}_{\text{easy}}(r) < \text{Score}_{\text{medium}}(r) < \text{Score}_{\text{hard}}(r)$ for all $r \in [9, 19]$; and (e) the reported range per route matches $141–156$ / $146–163$ / $152–170$, values **derived** from the §5.2 routing cutoffs rather than read from any hardcoded cap. The test must fail if a cap constant or per-route score adjustment is reintroduced into the scoring path.
2. **Rasch Sufficiency & Invariance**: A property test verifies that any permutation of responses yielding the same raw score $S_{\text{raw}}$ on a given form produces identical EAP estimate $\hat{\theta}$ within numerical tolerance ($|\hat{\theta}_1 - \hat{\theta}_2| < 10^{-10}$), confirming that within-form scoring depends strictly on raw count.
3. **Total Rating Mapping**: A property-based test over all combinations of $\{0, 1\} \times [0, 4] \times [0, 300\text{s}]$ returns a rating $\in \{1, 2, 3, 4\}$ with zero undefined intervals or exceptions.
4. **Stimulus Cluster Indivisibility**: Across 1,000 randomized section generations, zero RC passages or DI chart clusters are partitioned across sections or pulled as partial question sets.
5. **Pool Exhaustion Refusal**: The generator raises `InsufficientPoolDepthError` when unseen item depth falls below blueprint quota, verified via unit test.
6. **Item Sourcing Isolation**: All drill and mock queries enforce `WHERE provenance != 'excluded'`; zero excluded items are ever served to the examinee.
7. **Exam Horizon Clamping**: A property test over review dates proves no FSRS interval schedules a review past `2026-10-31`.

### Non-Goals
- Full-stack Node.js / React / Next.js web application server (explicitly rejected per ADR 0014).
- Pay-per-token external LLM API integrations (all AI logic stays inside Antigravity subscription credits).
- Narrative markdown error ledgers (superseded by SQLite telemetry).
- Analytical Writing auto-grading inside the adaptive engine (decoupled to `awa.html` and the 6.0 scoring rubric).

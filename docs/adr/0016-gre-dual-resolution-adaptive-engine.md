# 0016 — GRE Dual-Resolution Adaptive Engine, Rasch/MST Psychometrics & Zero-Maintenance Telemetry

**Status:** Accepted  
**Date:** 2026-09-17 (Amended — Psychometric & Statistical Hardening)  
**Companion PRD:** [docs/prd/gre-adaptive-prep-kit.md](../prd/gre-adaptive-prep-kit.md)  
**Companion ADRs:** [ADR 0011](0011-pursuit-drill-retirement.md), [ADR 0014](0014-learning-cockpit-architecture.md), [ADR 0015](0015-cognitive-architecture-and-skill-pruning.md)

---

## Context

The operator is executing an accelerated ultralearning pursuit (`30_Academic Operations/GRE/PURSUIT.md`) targeting an elite score profile: **Quant 170 (~91st–96th percentile zero-defect execution)**, **Verbal 167+** (98th+ percentile, $\le 1$–2 misses max), and **AWA $\ge 4.5$** (Total: **337+**) for top-tier US Ph.D. admissions (target sitting window: late 2026).

Prior prep operations relied on manual prose error ledgers (`Diagnostic_Error_Autopsy_*.md`) and static PDF reviews. This setup revealed structural failures:
1. **Prose Maintenance Decay**: Maintaining qualitative prose autopsies creates high cognitive overhead and gets stale quickly. Subjective narratives do not easily compose into algorithmic drill selection.
2. **Binary Choice Between SaaS Drag and Manual Guesswork**: Commercial prep platforms (e.g. ETS Total Access Bundle at $100+) use dated, single-use adaptive engines that lock question banks, burn tests after one attempt, and obscure scoring mechanics. Building a full-stack Next.js/React web app steals critical study runway from mathematics (forbidden by ADR 0014).
3. **The Psychometric Split (Memory Decay vs. Instantaneous Ability)**: 
   - Flashcard schedulers (FSRS) model memory retention $R(t, S)$ over elapsed time $t$, but cannot measure exam-day latent ability $\theta$ or govern section-adaptive exam routing.
   - Traditional psychometric Item Response Theory (IRT) models estimate latent ability $\theta$ and item difficulty $b_i$, but know nothing about forgetting curves or spaced intervals.
   - A complete architecture requires coupling both: **FSRS-5** for daily weakness drills, and **Rasch (1-PL IRT) / EAP** for mock exam section routing and cross-form equated scaled score conversion ($130 - 170$).

Furthermore, all operations must strictly respect:
- **Zero External API Cost**: Execution must run 100% inside local compute and existing Antigravity subscription credits without external pay-per-token API endpoints.
- **The Anti-Atrophy Invariant (`vault:vygotsky-scaffolding`)**: The system must never solve target problems for the operator; cognitive struggle inside the Zone of Proximal Development (ZPD) is the sole mechanism of skill acquisition.
- **Vault Contract Rule 4 (Clean Machine Seam)**: Dynamic scheduling logs, item difficulty parameters, and attempt telemetry must live exclusively in root `.understory/gre_telemetry.sqlite`, never polluting markdown notes with timestamps or review counters.
- **Test Security & Provenance**: Sourcing from unverified test-room recollections is strictly forbidden; items and stimuli carry an enforced provenance flag (`ets_published`, `derived`, `excluded`) and draw exclusively from legitimate official publications.

---

## Decision Drivers

1. **Anti-Prose Telemetry**: Replace subjective error prose with structured, machine-readable telemetry (`.understory/gre_telemetry.sqlite`). Every drill attempt logs question type, failure archetype, latency, pacing status, and scaffolding tier reached.
2. **Dual-Engine Psychometric Separation**:
   - **FSRS-5 Kernel (`plugins/vault/scripts/srs/fsrs.py`)**: Models memory stability $S$, difficulty $D$, and retrievability $R(t, S)$. Drives daily `/drill smart N` sprints at the item level, with archetypes acting as retrievability aggregators. Clamped to the 2026-10-31 exam horizon.
   - **Rasch 1-PL / EAP Engine**: Calibrates item difficulty $b_i \in [130, 170]$ under the calibrated scale constant $S = 21.0$. Drives Multi-Stage Testing (MST) section routing and Expected A Posteriori (EAP) cross-form equating.
3. **Multi-Stage Testing (MST) Dynamic Allocation & Stimulus Integrity**:
   - Section 1 serves as a balanced Medium router (12 questions, mean difficulty $b \approx 150.0$).
   - Section 2 dynamically pulls 15 questions from the Easy ($b \approx 141.5$), Medium ($b \approx 150.0$), or Hard ($b \approx 159.6$) pools based on empirical Section 1 cutoffs ($0-4$, $5-8$, $9-12$), while preserving domain quotas.
   - Stimulus clusters (RC reading passages and DI figures) allocate as indivisible atomic sets with provenance verification.
4. **Automated Objective Rating Derivation**: Eliminate subjective *Again/Hard/Good/Easy* button clicks. Ratings are derived deterministically across a total, closed matrix covering all $(result, tier, latency)$ combinations.
5. **Rasch Sufficiency & Monotonic Ceiling Enforcement**:
   - Under 1-PL Rasch, raw score is a sufficient statistic for $\theta$ within a form; response pattern is uninformative within-form, but EAP provides principled cross-form equating across Easy/Medium/Hard routes.
   - A single equating function $f_{\text{pool}}(\hat{\theta})$, anchored on the Hard form at one scaled point per raw point ($f_{\text{pool}}(\hat{\theta}_{\text{hard}}(r)) = 143 + r$), is applied identically to all three routes. On the Hard form it is strictly monotonic across the **entire** reachable range $[9, 27] \to [152, 170]$, mapping $27/27 \implies 170, 26/27 \implies 169, 25/27 \implies 168, \dots, 9/27 \implies 152$. This eliminates collapse at both the ceiling and the floor, and enforces `PURSUIT.md §2`.
6. **Hybrid Delivery (Option C)**:
   - **In-Chat Micro-Drills**: 3–5 question targeted sprints with Socratic scaffolding and inline KaTeX inside Antigravity sessions.
   - **Standalone Local HTML Simulator**: Single-file, zero-dependency browser artifact (`gre_section_runner.html`) for full 12Q/15Q timed sections under realistic exam conditions with exportable attempt payloads.
7. **Axiomatic Ground Truth**: Zero synthetic drift. Question banks and verification routines must adhere strictly to `vault:ets-math-invariants` and `vault:ets-verbal-invariants`.

---

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Full Web Application — Next.js/Vite)** | Polished unified UI, rich dashboard visualizations. | Violates ADR 0014; introduces npm build drag (15–20h); requires external API server or complex backend glue. |
| **Option B (Pure FSRS without Rasch/MST)** | Simple single-algorithm codebase. | Cannot simulate ETS Multi-Stage Testing routing; cannot calculate authentic 130–170 scaled scores. |
| **Option C (Coupled FSRS + Rasch/EAP Hybrid Runner — CHOSEN)** | Zero build drag on main pursuit; 100% local and subscription-credit native; authentic section adaptivity; automated telemetry; Vault Contract Rule 4 compliant. | Chat UI is linear; full-section simulation runs in a local standalone HTML file. |

---

## Decision

**Chosen: Option C — Coupled FSRS + Rasch/EAP Hybrid Runner.**

1. **Substrate & Storage**:
   - Engine scripts reside in `plugins/vault/scripts/gre/` and integrate with `plugins/vault/scripts/srs/fsrs.py`.
   - All runtime state, attempt logs, FSRS parameters, and Rasch psychometric parameters persist in root `.understory/gre_telemetry.sqlite` (git-ignored). Markdown notes remain pristine per Vault Contract Rule 4.
2. **Psychometric Formulation**:
   - Item Response Probability:
     $$P(\text{correct} \mid \theta, b_i) = \frac{1}{1 + 10^{(b_i - \theta) / 21.0}}$$
   - Item difficulty initialization: Seeded from official ETS tiers (Easy $\approx 140$, Medium $\approx 150$, Hard $\approx 162$) across 5 derived levels ($134, 142, 150, 158, 166$) and frozen for $n=1$.
   - Ability update decoupling: Spaced drills update FSRS only (zero $\theta$ drift on repeated items); mock sections estimate $\theta$ via EAP over the 27-item section run.
   - Rasch Sufficiency: In a 1-PL model, raw score $S_{\text{raw}} = \sum u_i$ is a sufficient statistic for $\theta$ within any fixed form. EAP's role is principled cross-form equating between Easy, Medium, and Hard section routes.
3. **Multi-Stage Testing (MST) Routing & Scoring**:
   - Section 1 (12 Qs): Score $0-4 \to$ Easy Section 2; Score $5-8 \to$ Medium Section 2; Score $9-12 \to$ Hard Section 2. Each route's score range is **derived** from its Section 1 band rather than capped: because Section 1 contributes to the 27-item total, the reachable raw ranges are Easy $[0, 19] \to [141, 156]$, Medium $[5, 23] \to [146, 163]$, Hard $[9, 27] \to [152, 170]$. No cap constant exists in the scoring path.
   - Scaled Score: EAP numerical quadrature with Gaussian prior $p(\theta) = \mathcal{N}(150.0, 9.0^2)$, whose sole role is **cross-form equating** across the three routed forms, followed by the single mapping $f_{\text{pool}}(\hat{\theta})$. On the Hard form scoring is strictly monotonic over all $19$ reachable raw scores: $27/27 \implies 170$; $26/27 \implies 169$; $25/27 \implies 168$; down to $9/27 \implies 152$. On the Easy and Medium routes it is non-decreasing, with ties no longer than two raw points arising where the routed form genuinely lacks resolving power. At equal raw score $f_{\text{pool}}$ strictly rewards the harder route. $f_{\text{pool}}$ is estimated from routed-form EAP under this pool calibration; it is **not** an ETS-published conversion.
4. **Automated Total Rating Derivation Matrix (FSRS)**:
   - **AGAIN (1)**: Incorrect answer ($result = 0$), OR Vygotsky scaffolding Tier $\ge 2$ reached, OR timeout ($>120\text{s}$ Quant, $>90\text{s}$ Verbal).
   - **HARD (2)**: Correct answer with Tier 1 Socratic cue, OR correct unassisted with latency in $(80\text{s}, 120\text{s}]$ Quant / $(60\text{s}, 90\text{s}]$ Verbal.
   - **GOOD (3)**: Correct answer, unassisted (Tier 0), completed within normal pacing window ($[40\text{s}, 80\text{s}]$ Quant, $[25\text{s}, 60\text{s}]$ Verbal).
   - **EASY (4)**: Correct answer, unassisted (Tier 0), rapid execution ($<40\text{s}$ Quant, $<25\text{s}$ Verbal).
   *(Zero undefined latency intervals).*
5. **Execution Loop**:
   - Smart Sprints (`/drill smart N`) query `gre_telemetry.sqlite` using FSRS retrievability ($R < 0.90$) to target decayed archetypes and due items.
   - Mock Sections (`/mock [quant|verbal]`) query `gre_telemetry.sqlite` using the MST allocation matrix to construct balanced sections, calculate EAP ability $\theta$, and output scaled scores.

---

## Consequences

### Positive
- Delivers 100% authentic ETS section adaptivity and realistic 130–170 scoring without paying commercial prep fees.
- Eliminates psychometric scale collapse by using calibrated $S = 21.0$.
- Enforces the zero-defect protocol: rewards perfect execution ($27/27 \implies 170$) while ensuring any mistake strictly drops the score ($\le 169$), with distinct resolution at every one of the $19$ raw scores reachable on the Hard route (no collapse at the ceiling, and none at the floor either).
- Disentangles memory decay from ability estimation, eliminating artificial ability inflation.
- Eliminates stale prose tracking with automated SQLite telemetry.
- Strictly adheres to the Vault Contract Clean Machine Seam.

### Negative
- Question bank items and stimuli must be tagged with content domain, question type, stimulus ID, provenance, and initial seed difficulty.
- Full section simulations require launching `gre_section_runner.html` locally.

### Neutral
- Analytical Writing remains anchored in `awa.html` and evaluates against the 6.0 rubric.

# 0014 — GRE Practice Surface: Zero-Build Baseline & Static AWA Runner

**Status:** Accepted

## Context

The user is pursuing an elite GRE General score profile (**Quant 170, Verbal 167+, AWA $\ge 4.5$**) for top-tier US Ph.D. admissions. The active pursuit (`30_Academic Operations/GRE/PURSUIT.md`) sets an aspirational test target of `2026-10-31`, though no sitting is yet booked. Seat registration is the binding operational constraint under ETS's 21-day retake and 4-day reschedule rules.

The baseline diagnostic (2026-09-15) established the actual score gaps:
- **Quantitative Reasoning**: **15 / 20 (75.0%)**, scaled **157–160**. Target: **170 (zero-defect)**. A critical 10–13 point deficit where missing even 1 question on test day drops the score to 168–169. Data Analysis was 4/6 (66.7%), with algebra time-sinks (270s on cross-multiplication) and missed negative roots.
- **Verbal Reasoning**: **16 / 20 (80.0%)**, scaled **158–161**. Target: **167+**. Sentence Equivalence was 100% (4/4); Text Completion was 83.3% (5/6); Reading Comprehension was 70.0% (7/10), losing points to closed-world real-world assumption leakage.
- **Analytical Writing (AWA)**: Unpracticed Issue Task (30 minutes).

Initially, a monolithic web application ("Learning Cockpit") was proposed to build a custom test runner and automated AI evaluation engine.

## Decision Drivers

- **Direct Allocation to the Primary Deficit (H5)**: The 10–13 point gap in Quant (157–160 vs. 170) demands daily timed sets and zero-defect error analysis. Every hour spent configuring web frameworks, build tools, or API contracts steals runway from mathematics drills.
- **Reconciliation with Unified Life OS (ADR 0012 / M12)**: ADR 0012 strictly limits active pursuits to 3–5 to prevent vitality depletion. Spawning a new software repository (`~/dev/learning-cockpit`) introduces infrastructure maintenance drag that competes with the GRE pursuit itself.
- **Authentic Test Conditioning Without Software Overhead**: AWA requires conditioning under test-day constraints: a 30:00 hard stop and a bare text editor with **zero spellcheck, zero autocorrect, and zero grammar assistance**. This does not require a web application; a single static HTML file provides 100% of the behavioral constraint.
- **Degraded Mode & Vendor Risk (M14)**: Reliance on complex API seams or custom agent command pipelines creates failure modes when sessions or network states shift. Essay evaluation must degrade gracefully to manual rubric self-audit or direct chat pasting. "e-rater" in our tooling refers solely to local heuristic lexical metrics (word count, sentence length variance, transition marker density) and carries zero official affiliation with ETS.
- **Data Boundary**: Official ETS materials in `resources/` must remain strictly local for private study.

## Considered Options

| Option | Pros | Cons |
|---|---|---|
| **Option A (Full Web Application — Next.js/React)**: Build a dedicated multi-pursuit web app in `~/dev/learning-cockpit` with split-screen RC reader and automated evaluation bridge. | Modern, polished UI; potential future home for other pursuits. | High engineering drag (15–20 hours); steals critical study runway from Quant; creates vendor and maintenance dependencies. |
| **Option B (Pure Paper & Word Processor Baseline)**: Complete all drills on paper; write essays in Word/Obsidian with a phone timer. | Zero build time. | Word processors provide automatic spellcheck and grammar correction, severely degrading test-day typing conditioning. |
| **Option C (Zero-Build Baseline + Static `awa.html` Runner — CHOSEN)**: Complete Quant and Verbal drills directly in canonical ETS PDFs (`resources/`) with a kitchen timer and Markdown error ledgers; execute timed 30:00 essays in a single static `awa.html` file (`spellcheck="false"`); evaluate essays by pasting directly into whatever agent session is open. | **Zero engineering drag**; 100% of study time stays on Quant and Verbal; delivers exact test-day textarea conditioning; zero npm dependencies; completely robust. | Lacks split-screen web ergonomics for RC (remains side-by-side PDF/editor). |

## Decision

**Chosen: Option C — Zero-Build Baseline + Static `awa.html` Runner.**

1. **Study Runway Protection**: All 10 hours/week allocated to GRE preparation are directed exclusively at:
   - Quant Zero-Defect timed sets (resolving the 157 $\to$ 170 gap in Data Analysis, Algebra roots, and Geometry).
   - Canonical Verbal RC/TC drills using [`vault:powerscore-verbal-logic`](../../plugins/vault/skills/powerscore-verbal-logic/SKILL.md) and [`vault:ets-verbal-invariants`](../../plugins/vault/skills/ets-verbal-invariants/SKILL.md).
   - Vocabulary retention via existing `agent_grill.py --deck Theory::GRE-Vocab`.
2. **The AWA Practice Surface**: A single, static, zero-dependency file (`30_Academic Operations/GRE/awa.html`) deployed directly in the vault:
   - 30:00 countdown timer with audio chime and hard stop.
   - Textarea strictly configured with `spellcheck="false" autocorrect="off" autocapitalize="off"`.
   - On submit / timer expiration: copies text to clipboard and downloads a local `session_<timestamp>.json` record.
3. **Evaluation Path**: Grade essays by pasting the essay text directly into an open agent chat session, or applying the ETS 6.0 rubric manually in Markdown. If and only if copy-pasting proves genuinely burdensome across 5+ essays will automation earn a script.
4. **Hard Gating**: Target date `2026-10-31` remains aspirational until an official ETS registration confirmation number is entered in Task 1 of `PURSUIT.md`.

## Consequences

**Positive:**
- 100% of study hours preserved for closing the 10-point Quant deficit.
- Zero npm dependencies, zero build scripts, zero node_modules.
- Completely aligned with ADR 0012 (Life Operating System) and the Vault Contract (`AGENTS.md`).
- Exact physical simulation of ETS essay typing without spellcheck.

**Negative:**
- No split-screen automated runner for RC; user must arrange PDF and scratchpad windows manually.

**Neutral:**
- Essays are evaluated interactively in chat without automated file-watcher hooks.

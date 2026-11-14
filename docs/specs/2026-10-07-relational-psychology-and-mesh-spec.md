# Spec: Relational Mesh & Dimensional Psychology Profiler (CARM)

**Status:** Draft (Pre-Implementation Alignment)  
**Date:** 2026-10-07  
**Surface:** 
- `plugins/vault/skills/relational-mesh/`
- `plugins/vault/skills/dimensional-profiler/`
- `90_Meta/templates/person.md` (Obsidian Vault)
- `50_Personal/People/` (Obsidian Vault)  
**Related ADRs:** 
- [ADR-0016: Relational People & Meeting Backlink Mesh](../../../Documents/Obsidian%20Vault/docs/adr/0016-relational-people-and-meeting-backlink-mesh.md)
- [Vault Operating System (VOS)](../../../Documents/Obsidian%20Vault/90_Meta/Vault%20Operating%20System.md)

---

## 1. Problem & Motivation

Tracking interpersonal relationships, psychological traits, and contact cadences in a lifelong learning vault often suffers from two opposing failure modes:
1. **Mechanical Friction Decay:** Over-engineered CRM workflows demand tedious manual logging of every conversation date, causing the system to be abandoned within weeks.
2. **Epistemic Overextension & Pseudo-Analysis:** Attempting to apply cutting-edge neuroscience (fMRI circuits, cellular RDoC) or clinical psychiatry (HiTOP, $p$-factor) creates an imaginary "internal fMRI scanner" or pathologizes ordinary friends and family as clinical cases. Conversely, pop-psychology typologies (MBTI, Enneagram) lack empirical validity and force fluid human behavior into arbitrary binary buckets.

This specification unifies **ADR-0016's zero-friction backlink mesh** with the **Cybernetic-Allostatic Relational Model (CARM)**—translating 2020s neuro-computational science into directly observable behavioral primitives while strictly separating daily relational stewardship from threat triage.

---

## 2. Invariants

1. **Stripped Mereological Fallacy (Observable Primitives Only):** Zero claims about unobservable internal neural circuits (e.g., insular activation, DMN/CEN switching). Every construct must translate to a naked-eye sensory or behavioral marker:
   - *Predictive Allostasis* $\to$ **The Resource Check** (metabolic depletion, sleep/hunger/overstimulation, decreased linguistic nuance).
   - *Triple Network* $\to$ **Attentional Stickiness** (ability to shift context cleanly vs. carrying rumination).
   - *Dual-Hub Social Cognition* $\to$ **The Execution Gap** (cognitive perspective-taking vs. visceral affective resonance).
   - *Predictive Processing* $\to$ **Update Speed** (speed of updating hypotheses when presented with disconfirming evidence/boundaries).
2. **Two-Mode Protocol Fork:**
   - **Mode 1: Relational Stewardship (95% Base Rate):** Non-clinical community baseline focusing on allostatic budgeting, theory-of-mind tuning, communicative cadence, and epistemic trust.
   - **Mode 2: Risk & Threat Failover (5% Base Rate):** Isolated failover routine for persistent boundary violations, manipulation, or exploitation. Evaluates volatility, antagonism, and reality anchoring; outputs boundary posture (exposure capping, contract formalization, relational severance).
3. **Orthogonal 2D Relational Matrix:**
   - **Relational Orbit (Proximity / Social Stakes):** Tier 0 (Public/Parasocial), Tier 1 (Functional/Transactional), Tier 2 (Peer/Circle), Tier 3 (Core/Domestic).
   - **Epistemic Resolution (Observational Depth):** Level $\alpha$ (Surface/Heuristic), Level $\beta$ (Behavioral Sample), Level $\gamma$ (Stress-Tested/Longitudinal).
   - *Profiling Depth Gate:* Profiling detail is strictly gated by **Epistemic Resolution**, never by Orbit.
4. **The Relational Covenant & Allostatic Firebreak Schema:** Capturing or updating an interaction baseline in `50_Personal/People/<Name>.md` produces a de-escalation firebreak and relational covenant:
   - `🛡️ The Allostatic Firebreak (De-Escalation Scaffolding)`: Resource Baseline, Prefrontal Firebreak (Cognitive Reframe), Interface & De-Escalation Code.
   - `🤝 Domestic & Collaborative Invariants`: Operational Boundaries, Shared Strengths (The Alliance), Anti-Fixer Anchor.
   - `🧠 Dimensional Profile (Resolution ≥ β)`: Cybernetic Stability, Cybernetic Plasticity, Key Generative Priors.
5. **Clean Machine Seam & Dynamic Rollup (ADR-0016):** Interaction history, dates, and project contexts are derived dynamically via Dataview queries rolling up `people: [ [[Name]] ]` in `40_Journal/`, `30_Academic Operations/`, and `60_Projects/`. Never manually copy interaction logs into note markdown.
6. **No Pseudoscience & No Amateur Diagnoses:** Categorical typing systems (MBTI, Enneagram) are strictly banned. Clinical labels ("Narcissist", "BPD", "Psychopath") are forbidden in Mode 1; all observations must describe concrete behaviors.
7. **The Dignity Invariant (Zero Clinical Condescension):** Write uncompromising structural truth with zero malice, zero moral superiority, and zero clinical pity (*Mitleid*). Person notes are living, subjective compasses to navigate mutual respect and prevent knee-jerk amygdala irritation—never an asymmetric Stasi intelligence dossier.
8. **The Anti-Fixer Anchor (The Brother vs. The Doctor / Razor 11):** Peer, not savior/father. Preserves the other person's moral agency and adult dignity; rejects therapeutic condescension and patronizing optimization. Never attempt to "fix", heal, or steer an adult peer without an explicit contract. Let them own their consequences with dignity.
9. **The Allostatic Firebreak (Cognitive Reframe):** Biological, pharmacological, and metabolic primitives serve as causal mechanics to prevent knee-jerk fundamental attribution errors (e.g. recognizing interoceptive blunting or metabolic fatigue rather than interpreting friction as personal malice, hostility, or disrespect).

---

## 3. Architecture & Subsystems

```
                                [ VAULT INTERFACE ]
                                         │
             ┌───────────────────────────┴───────────────────────────┐
             ▼                                                       ▼
   vault:relational-mesh                               vault:dimensional-profiler
   (Operational CRM & Cadence)                         (Cognitive & Behavioral Engine)
   • 90_Meta/templates/person.md                       • Mode 1: Relational Stewardship
   • ADR-0016 Dataview Rollup                          • Mode 2: Risk / Threat Failover
   • Cadence & horizon.py tracking                     • 2D Matrix (Orbit × Resolution)
   • #discuss/<person> agenda queries                  • 3-Field Fast Field Note
```

### Subsystem A: `vault:relational-mesh`
- **Location:** `plugins/vault/skills/relational-mesh/SKILL.md`
- **Template:** Upgraded `90_Meta/templates/person.md`
- **Responsibilities:**
  - Instantiating person notes under `50_Personal/People/<Name>.md`.
  - Managing frontmatter: `type: person`, `name`, `orbit`, `resolution`, `relationship-type`, `cadence`, `last-contact`, `phone`, `email`, `role`, `organization`.
  - Linking interaction history via ADR-0016 Dataview table.
  - Surfacing open tasks matching `this.file.name` or `#discuss/<person-slug>`.

### Subsystem B: `vault:dimensional-profiler`
- **Location:** `plugins/vault/skills/dimensional-profiler/SKILL.md`
- **Intake & Interview Modalities (The 3 Modes):**
  1. **Mode A/C: Progressive Modal Engine (`ask_question` / Interactive):**
     - **Gear 1: Context & Behavioral Anchor (5 questions, ~2 min):** Orbit (0–3), stakes, allostatic baseline, communicative cadence.
     - **Gear 2: Observer-Bias & Fog-of-War Mirror (5 questions, ~3 min):** Probes Halo/Horns valence, Fundamental Attribution, Projection, and Somatic Resonance in observer's own nervous system.
     - **Gear 3: Deep Cybernetic & Defense Architecture (6–8 questions, ~5 min):** Unlocked for Resolution $\ge \beta$. Probes stress state (Sympathetic debate vs. Dorsal withdrawal), Cybernetic Stability/Plasticity, and mutual friction points.
  2. **Mode B: Socratic Dump & Grill (`--grill` / Adversarial Audit):**
     - Parses unvarnished free-form brain dumps or stream-of-consciousness text.
     - Audits text for emotional adjectives vs. concrete behavioral verbs, attribution errors, and contradictions.
     - Cross-examines the observer with 8–10 targeted Socratic questions before generating the profile.
  3. **Mode Fast: 90-Second Direct Field Note (`--fast` / Direct Template):**
     - Instant generation of the 3-field operational baseline without interview overhead.
- **Playbooks:**
  1. `playbook-modal-interview.md`: Progressive 3-Gear modal question bank with 6–8 empirical multiple-choice options + write-in.
  2. `playbook-dump-and-grill.md`: Socratic cross-examination engine for unstructured prose.
  3. `playbook-stewardship.md`: Mode 1 profiling (Resource Check, Theory-of-Mind cadence, Update Speed, 3-Field format).
  4. `playbook-cybernetic-ocean.md`: Deep dimensional assessment (Resolution $\ge \beta$: Cybernetic Big Five Aspects).
  5. `playbook-debrief.md`: Post-interaction reflection: extracting prediction errors and Bayesian updates.
  6. `playbook-risk-threat.md`: Mode 2 failover (HiTOP Antagonistic/Disinhibited Externalizing check, Boundary Posture).

---

## 4. Frontmatter & Note Schema (`90_Meta/templates/person.md`)

```markdown
---
type: person
tags:
  - person
  - orbit/<% tp.frontmatter.orbit || 2 %>
name: <% tp.file.title %>
orbit: 2 # 0: Public/Parasocial, 1: Functional, 2: Peer/Circle, 3: Core/Domestic
resolution: beta # alpha: Surface, beta: Behavioral Sample, gamma: Longitudinal
relationship-type: academic-peer # partner, immediate-family, close-friend, academic-peer, faculty-advisor, extended-network
cadence: 14 # Target touchpoint interval in days (monitored via horizon.py)
last-contact: <% tp.date.now("YYYY-MM-DD") %>
birthday: ""
phone: ""
email: ""
role: ""
organization: ""
status: active
---

# <% tp.file.title %>

> [!NOTE] Relational Covenant & Allostatic Baseline
> **Orbit:** `<% tp.frontmatter.orbit || 2 %>` | **Resolution:** `<% tp.frontmatter.resolution || "beta" %>` | **Cadence:** `<% tp.frontmatter.cadence || 14 %>` days
> *A subjective, living compass to navigate mutual respect, prevent knee-jerk attribution errors, and honor shared ground truth under the Dignity Invariant (zero clinical condescension).*

## 🛡️ The Allostatic Firebreak (De-Escalation Scaffolding)
- **Resource Baseline & Depletion Triggers:**
  - *Depletion triggers:* (e.g. sensory overload, acute hunger, administrative scrutiny, unexpected social pressure)
  - *Observable low-battery signals:* (e.g. curt language, rapid physical retreat, decision fatigue)
- **The Prefrontal Firebreak (Cognitive Reframe):**
  - *De-escalation reframe:* (e.g. withdrawal is metabolic fatigue or interoceptive dampening, not disrespect; avoid knee-jerk attribution errors)
- **Interaction Interface & De-Escalation Code:**
  - *Communicative frequency that works:* [Direct unvarnished humor | Low-Context Structural | Gentle unhurried silence; zero corporate therapy-speak]
  - *Update speed & trust:* [High Epistemic Trust | Guarded / Needs Safety Cues]

## 🤝 Domestic & Collaborative Invariants
- **Operational Boundaries:** [Clear transactional/hygiene agreements; non-interference in personal trajectories]
- **Shared Strengths (The Alliance):** [Complementary superpowers, intellectual sparring, mutual loyalty]
- **The Anti-Fixer Anchor:** [Peer, not savior. Let them own their consequences with dignity.]

## 🧠 Dimensional Profile (Resolution ≥ β)
- **Cybernetic Stability:** [Conscientiousness / Agreeableness / Emotional Volatility anchors]
- **Cybernetic Plasticity:** [Intellectual exploration / Social reward assertiveness]
- **Key Generative Priors & Worldview:** [Core recurring narratives or worldviews they hold]

## 🏛️ Interaction History & Meeting Notes
```dataview
TABLE date AS "Date", project AS "Project", summary AS "Summary"
FROM "40_Journal" OR "30_Academic Operations" OR "60_Projects"
WHERE (contains(people, this.file.link) OR contains(attendees, this.file.link) OR contains(file.outlinks, this.file.link)) AND file.name != this.file.name
SORT date DESC
LIMIT 15
```

## ⚡ Open Agendas & Collaborative Actions
```dataview
TASK
WHERE (contains(text, this.file.name) OR contains(tags, "#discuss/" + lower(replace(this.file.name, " ", "-")))) AND !completed
SORT due ASC
```
```

---

## 5. Verification & Testing

Per **`meta:writing-skills`**, the skills will be verified via pressure test scenarios:
1. **Scenario 1 (Red Check - Mereological Fallacy & Jargon Elimination):** Prompting an intake for an academic advisor without the skill vs with the skill. The baseline agent will try to speculate on "amygdala hijack" or "MBTI INTJ"; the skilled agent must produce the clean 3-field behavioral format with zero unobservable fMRI jargon.
2. **Scenario 2 (Red Check - Fog of War Gating):** Prompting a deep psych profile on an Orbit 3 enigma (e.g. distant roommate, Resolution $\alpha$). The skilled agent must refuse deep psychological modeling, logging only Resolution $\alpha$ behavioral cues and raising an epistemic boundary warning.
3. **Scenario 3 (Red Check - Mode 2 Failover):** Introducing a high-conflict scenario with predatory financial manipulation. The skilled agent must cleanly fork to Mode 2, bypass pleasant relational stewardship, evaluate Antagonistic Externalizing, and emit a concrete boundary posture.
4. **Mechanical Parity:** Run `bin/sync-vault-scripts --check` and `bin/check-vault` to ensure no drift in vault gates.

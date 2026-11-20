# Playbook: Progressive Modal Interview Engine

The modal interview engine runs via Antigravity's native `ask_question` tool.

---

## ⚡ Core Invariant: Autonomous Contextual Reasoning (No Script-Reciting)

> **Mandate for the Agent:** The questions and options below are **structural archetypes and scaffolds**, NOT a static survey to be read verbatim. 
> 
> A capable model must **autonomously reason on the available context** (the person's role, academic discipline, shared projects, history, previous responses, and domain) without needing hand-holding:
> 1. **Contextualize Question Phrasing:** Adapt the wording to the actual relationship domain. (e.g. For a thesis advisor, frame allostasis around grant deadlines, lab culture, and review turnarounds; for a partner, frame it around shared domestic spaces, decompression after transit, and shared meals).
> 2. **Dynamically Generate 7–8+ Nuanced Options:** Never provide just 3 or 4 generic choices. Synthesize a wide spectrum of 7–8+ rich, psychologically precise behavioral alternatives that capture subtle, domain-specific nuances.
> 3. **Follow the Signal (Dynamic Branching):** When the user picks an unusual option or writes in a notable detail, do not rigidly move to the next scripted question. Synthesize a sharp, context-specific follow-up question that drills into that exact signal.
> 4. **Epistemic Resolution Gate:** Stop the progression when the user's direct observational evidence runs out. Never force high-resolution answers on low-resolution contacts.

---

## Gear 1: Context & Behavioral Anchors (Foundational Grounding)

The agent initiates with 4–5 foundational probes to anchor the person's orbit and observable baseline, adapting questions and expanding options dynamically to $\ge 7$ choices.

### Archetype Q1: Relational Orbit, Domain & Stakes
* **Objective:** Anchor where this person sits in the operator's life and what failure or success looks like in this relationship.
* **Agent Contextualization Rule:** Identify the specific relational arena (domestic partner, thesis advisor, lab peer, childhood friend, estranged family) and customize the options.
* **Example Option Spectrum (Expand dynamically to 7–8+ tailored choices):**
  1. *Core domestic partnership / shared life anchor: daily shared routines, mutual vulnerability, co-presence stakes.*
  2. *Academic supervisor / Principal Investigator: institutional power dynamic, graduation/recommendation dependency.*
  3. *Close intellectual confidant / peer collaborator: mutual sparring, high shared standards, symmetric co-creation.*
  4. *Academic peer / study group colleague: sprint alignment, task coordination, shared exam/coursework stress.*
  5. *Immediate family member: deep longitudinal history, generational narratives, high emotional inertia.*
  6. *Professional / industry network node: transactional reciprocity, strategic leverage, low emotional vulnerability.*
  7. *Peripheral acquaintance / social circle node: casual warmth, infrequent encounters, low operational friction.*
  8. *Parasocial mentor / public thinker: studied through published writings, lectures, or interviews; asymmetric observation.*

### Archetype Q2: Allostatic Baseline & Energetic Tone
* **Objective:** Determine their typical metabolic, cognitive, and autonomic resource state when interacting.
* **Agent Contextualization Rule:** Anchor options to the specific environment where you interact (e.g., seminar room, evening dinner, Slack chat, weekend visit).
* **Example Option Spectrum (7–8+ choices):**
  1. *Calm, grounded reservoir: well-regulated nervous system, unhurried attention, spacious listening capacity.*
  2. *Chronic academic overdrive: high intellectual velocity, highly competent, but operating near redline exhaustion.*
  3. *Sensory / social sensitivity: easily overwhelmed by loud dining halls, open offices, or chaotic unstructured gatherings.*
  4. *Time-starved & task-driven: tightly packed calendar; treats every minute as scarce; needs immediate bottom-line conclusions.*
  5. *Post-transit / transition vulnerability: needs 30 minutes of silence to shift gears between work and domestic settings.*
  6. *Sporadic biphasic swings: intensely charismatic and engaged in sprints, followed by days of total withdrawal.*
  7. *Guarded / defensive baseline: enters interactions bracing for critique or hidden administrative friction.*
  8. *Lethargic / low-vitality: chronic fatigue, struggling with motivation, easily drained by logistical demands.*

### Archetype Q3: Observable Low-Battery Signals (The Resource Check)
* **Objective:** Identify the sensory, naked-eye behavioral markers that indicate their allostatic budget is depleted.
* **Agent Contextualization Rule:** Provide hyper-concrete behavioral indicators rather than abstract words.
* **Example Option Spectrum (7–8+ choices):**
  1. *Linguistic truncation: sentences shorten to monosyllabic answers ('Fine', 'Sure'); vocal cadence flattens.*
  2. *Micro-irritability & snappy tone: low frustration tolerance with minor logistical hiccups, delays, or questions.*
  3. *Attentional flight to devices: involuntarily pulls out phone, stares at screen, breaks eye contact repeatedly.*
  4. *Physical restlessness & pacing: fidgeting, looking at the door, signaling physical eagerness to escape the room.*
  5. *Decision paralysis & overwhelm: unable to choose simple options (dinner, meeting time) without visible stress.*
  6. *Hyper-verbal anxious looping: talks rapidly in recursive circles about anxieties without advancing toward solutions.*
  7. *Dorsal freeze / emotional flatlining: complete facial disengagement, glazed eyes, total withdrawal into silence.*
  8. *Somatic complaints: immediately reports headaches, stomach pain, or acute muscle tension to exit high-stimulus rooms.*

### Archetype Q4: Communicative Cadence & Interface
* **Objective:** Discover how they prefer complex plans, feedback, or ideas to be packaged.
* **Agent Contextualization Rule:** Contrast high-context relational framing against low-context structural communication.
* **Example Option Spectrum (7–8+ choices):**
  1. *Low-context executive structural: bullet points, clear actionable headings, zero pleasantries, straight to the thesis.*
  2. *High-context relational: requires warm personal greeting, eye contact, and emotional rapport before touching any task.*
  3. *Asynchronous written reflection: needs documentation 24h in advance; disoriented by surprise verbal proposals.*
  4. *Real-time Socratic sparring: thinks out loud; needs lively dialectical debate to discover what they actually think.*
  5. *Visual & artifact-first: needs diagrams, code diffs, slides, or tangible proofs rather than verbal exposition.*
  6. *Gentle inquiry / safety-buffered: needs explicit praise and affirmation of goodwill before receiving any critique.*
  7. *Iterative collaborative drafting: hates finished handoffs; wants to co-write or co-derive the solution in real time.*
  8. *Hierarchical formal deference: respects clear institutional boundaries, formal titles, and structured agendas.*

### Archetype Q5: Update Speed & Epistemic Trust
* **Objective:** Assess their Bayesian updating rate when confronted with disconfirming facts or boundaries.
* **Agent Contextualization Rule:** Distinguish cognitive flexibility from defensive identity protection.
* **Example Option Spectrum (7–8+ choices):**
  1. *Rapid Bayesian update: delights in being corrected, laughs at mistakes, pivots immediately upon light counter-evidence.*
  2. *Overnight deliberative lag: initially defends their point, reflects in private solitude, updates cleanly the next morning.*
  3. *Litigious semantic defense: concedes broad points but litigates minor phrasing and definitions to save face.*
  4. *Affective threat response: perceives intellectual dissent as a direct attack on their competence or character.*
  5. *Passive verbal compliance: smiles and nods in agreement, but behavior and workflow remain completely unchanged.*
  6. *Fixed ideological priors: views their mental model as axiomatic; treats contradictory data as anomalous or flawed.*
  7. *Over-updating / boundary collapse: excessively defers to whatever opinion was voiced most forcefully.*
  8. *Skeptical empirical verification: demands primary-source derivation or reproducible code before updating.*

---

## Gear 2: Observer-Bias & Fog-of-War Mirror (Reflexive Audit)

*Unlocked when the operator has written extensive prose, or when Epistemic Resolution is $\ge \beta$.*

The model must dynamically craft reflexive questions that turn the lens back onto the observer, auditing for counter-transference and cognitive distortions:

### Archetype Q6: Subjective Emotional Stance & Valence
* **Probe:** Probe the observer's unvarnished affective stance toward the person right now (warmth, impatience, awe, fatigue).
* **Options (Generate 7–8+ tailored to the narrative):**
  - *Unconditional fondness, protective care, guarded admiration, simmering resentment over dropped balls, intellectual awe with emotional distance, weary obligation, alert vigilance around boundaries, neutral objective detachment.*

### Archetype Q7: The Halo / Horns Calibration
* **Probe:** Surface whether current emotional valence is blinding the observer to weaknesses or strengths.
* **Options (Generate 7–8+ tailored):**
  - *Over-indexing on their brilliant intellect while excusing chronic unreliability.*
  - *Fixating on a recent abrasive email and forgetting their historical generosity.*
  - *Assuming their success in technical domains implies maturity in personal relationships.*
  - *Projecting ill-intent onto what is likely just an overwhelmed schedule.*
  - *Balanced, realistic calibration with grounded awareness of both strengths and limits.*

### Archetype Q8: The Fundamental Attribution Check
* **Probe:** Evaluate whether the observer explains their mistakes as character flaws while excusing their own as situational.
* **Options (Generate 7–8+ tailored to recent friction events).**

### Archetype Q9: Somatic Resonance in the Observer's Body
* **Probe:** Read out the observer's physiological tone when anticipating or experiencing time with them.
* **Options (7–8+):**
  - *Expansive, relaxed shoulders, open breathing.*
  - *Energized, high mental RPM, rapid heartbeat.*
  - *Tight stomach / vigilance / measuring every sentence.*
  - *Lethargic heaviness / exhaustion / emotional labor.*
  - *Tense jaw / braced for combat or unsolicited debate.*
  - *Comfortable companionable neutrality.*

### Archetype Q10: Epistemic Boundary & Fog Audit
* **Probe:** What proportion of the observer's mental model is based on verified repeated behavior vs. private assumptions?

### Archetype Q11: The Savior & Past-Self Mirror Check (The Brother vs. The Doctor)
* **Probe:** Evaluate whether the observer is projecting their past self onto the person or indulging in an uninvited savior/parent complex.
* **Options (7–8+ tailored):**
  1. *Equal adult peer: respecting their choices and boundaries without unsolicited intervention.*
  2. *Savior impulse: feeling an unconscious urge to rescue, heal, or optimize their life trajectory.*
  3. *Past-self mirror: their struggle or inertia triggers the observer's shame about their own past escapism.*
  4. *Paternalistic advice-giving: offering unrequested philosophical or productivity lectures.*
  5. *Clean fraternal alliance: walking alongside them as a loyal peer while letting them carry their own load.*
  6. *Functional domestic coexistence: strictly logistical harmony with zero psychological meddling.*
  7. *Mutual symmetric mentorship: exchanging complementary strengths with zero power imbalance.*

---

## Gear 3: Deep Cybernetic & Defense Architecture (Resolution $\ge \beta$)

When Epistemic Resolution justifies deep modeling, the agent synthesizes advanced probes along **Cybernetic Big Five Theory (CBFT)** and **Autonomic Survival States (Polyvagal / Attachment)**, adapting each question with 7–8+ bespoke choices:

* **Autonomic Stress Default (Porges):**
  - Options covering: *Ventral co-regulation, Sympathetic fight/litigation, Sympathetic flight/avoidance, Dorsal freeze/stonewalling, Fawn/appeasement, Somatic distress diversion.*
* **Cybernetic Stability (Industriousness & Orderliness):**
  - Options detailing: *Methodical deep execution, sprint-and-crash cycles, structural dependency, creative disinhibition, executive paralysis on clerical chores.*
* **Cybernetic Stability (Compassion vs. Politeness):**
  - Options detailing: *High compassion + high politeness; blunt irreverent loyalty (high compassion, low politeness); diplomatic detachment (low compassion, high politeness); competitive skepticism (low on both).*
* **Cybernetic Plasticity (Assertiveness vs. Enthusiasm):**
  - Options detailing: *Quiet authority, charismatic vocal leadership, supportive cheerful cheerleading, introspective solitary reserve.*
* **Cybernetic Plasticity (Intellect vs. Aesthetic Openness):**
  - Options detailing: *Abstract theoretical rigor, artistic/sensory immersion, dual Renaissance exploration, concrete pragmatic empiricism.*
* **Key Generative Priors:**
  - Uncovering deep narratives: *'Competence earns survival', 'Systems are predatory and unaligned', 'Harmony must be preserved at all costs', 'Autonomy is non-negotiable'.*
* **Mutual Friction Points & Complementary Leverage:**
  - Diagnosing exact pacing, communication, or boundary mismatches alongside the positive-sum superpowers of the pairing.

---

## 🛠️ Dynamic Follow-Up Heuristic (The "Spontaneous Pivot")

Whenever the user's response indicates:
1. **A major contradiction** (e.g. high politeness but explosive outbursts under stress),
2. **A high-stakes asymmetry** (e.g. they control graduation or funding, but are completely unreachable),
3. **An emotional charge in the write-in box**,

The agent **must immediately generate a customized spontaneous probe** with 6–8 targeted options exploring that exact anomaly before resuming the gear.

---

## 🏁 Post-Interview Synthesis Mandate

Compile all gathered observations directly into the standardized format from `90_Meta/templates/person.md`:
1. `> [!NOTE] Relational Covenant & Allostatic Baseline` (with the Dignity Invariant notice).
2. `## 🛡️ The Allostatic Firebreak (De-Escalation Scaffolding)`:
   - Resource Baseline & Depletion Triggers
   - The Prefrontal Firebreak (Cognitive Reframe & Counter-Transference Check)
   - Interaction Interface & De-Escalation Code
3. `## 🤝 Domestic & Collaborative Invariants`:
   - Operational Boundaries
   - Shared Strengths (The Alliance)
   - The Anti-Fixer Anchor (Peer, not savior; zero paternalism)
4. `## 🧠 Dimensional Profile (Resolution ≥ β)`:
   - Cybernetic Stability & Plasticity
   - Key Generative Priors & Worldview

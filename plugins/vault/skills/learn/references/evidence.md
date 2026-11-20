# Evidence Ledger

The current, graded state of knowledge `vault:learn` teaches from (vault ADR-0027). It wins any conflict with the lens folders, which are ungrounded book syntheses. Provenance: the dated reports in the vault's `docs/research/`, starting with `2026-11-03-learning-optimization-evidence.md`. Update this file whenever a research pass lands; keep entries short and graded.

The adaptive tutoring revision is documented in [the 2026-11-11 decision report](../../../../../docs/research/2026-11-11_adaptive-tutoring.md). The applications below are design choices, not protocols directly validated by those papers. Study-strength grades below differ from the report’s source-access grades.

Grades: **A** replicated RCTs or meta-analysis · **B** a solid RCT or large study · **C** small study, simulation, or theory · **D** expert opinion or documentation.

## What to do, and how sure we are

| Guidance | Grade | Basis | How the system applies it |
|---|---|---|---|
| Retrieval beats re-reading; test early and often | A | Dunlosky et al. 2013; Agarwal 2019 | Use retrieval to practice and assess learned material; initial instruction can include explanation and worked examples |
| Practice testing can support transfer; outcomes depend on task and retrieval conditions | A | Pan & Rickard 2018 (d ≈ 0.40) | Use changed application/inference probes; do not infer far transfer from recall |
| Successive relearning: a missed item is retrieved again correctly before the session ends | A | Rawson et al. 2022 | Missed cards return within `review`; missed concepts are re-asked at session end (first verdict stands) |
| Interleaving helps when the mixed items are confusable | A | Brunmair & Richter 2019 | Meaning groups for vocabulary; confusable concept pairs (MLE vs MAP, PAC vs VC) side by side |
| Mixing unrelated domains gives no interleaving benefit | A (as a negative) | Brunmair & Richter 2019 | Cross-domain nested tasks are justified by efficiency and transfer, not interleaving; build them only from stable concepts |
| Complex tasks overload working memory when the components are not yet automatic | A | Sweller et al. 2019 | Gate nested or multi-field tasks on component stability |
| Pretesting before study helps later learning, given feedback | A | Richland, Kornell & Kao 2009 | Optional preparatory attempt with feedback and subsequent instruction; not a universal prerequisite |
| People overrate their understanding until they must explain the mechanism | A | Rozenblit & Keil 2002 | Own explanation can expose gaps; confidence is calibration data, not proof |
| Graders (human or LLM) are lenient without explicit criteria; LLM graders reach moderate-to-high agreement under strict rubrics | B | Zheng et al. 2023; ASAG GPT-4 2025 | Verdicts instead of model-picked ratings; step-by-step check before any verdict |
| Single-learner weak-point estimation needs explicit prerequisite structure, not neural knowledge tracing | B | Kunina-Habenicht et al. 2018 | Radar suspects from one-hop links between concept notes |
| FSRS default parameters beat fitted ones with few hundred reviews | D | FSRS benchmark docs | Defaults only; revisit after ~1,000 reviews |

## Open or contested

- **Near-deadline review boost.** The report's claim that optimal control "proves" a recency cluster before exams overreaches (Tabibian 2019 and Ye 2022 are not exam-date results) and its numbers were invented. Test with the radar's simulation before changing scoring.
- **Fresh probes vs FSRS stability.** FSRS assumes a repeated stimulus; varying probes add noise of unknown size.
- **Latency thresholds for derivations** have no psychometric baseline; treat as provisional.

## AI as a learning partner

Provenance: §6 of the vault report. Citations checked against Crossref and arXiv on 2026-11-03; the Tang et al. 2025 DOI did not resolve and is treated as unverified.

| Guidance | Grade | Basis | How the system applies it |
|---|---|---|---|
| In one high-school math experiment, unrestricted GPT access improved practice performance but reduced later unassisted performance; tutor safeguards largely mitigated that harm | B | Bastani et al. 2025, PNAS (high-school math field experiment) | Distinguish supported work from unassisted checks; this experiment does not establish a universal no-explanation rule |
| An AI tutor built on pedagogical best practice can beat in-class active learning | B | Kestin et al. 2025, Scientific Reports (physics RCT) | Evidence for the studied tutor and physics lessons; not validation of this playbook or delayed retention |
| AI help in programming courses can raise task performance while lowering retention | C (preprint) | Bergh et al. 2026, arXiv:2609.21194 | Build work may use AI output; Practice of coding skills needs learner production and independent checks; initial demonstrations remain allowed |
| Experienced developers were slower with AI assistants while believing they were faster | B (productivity, not learning) | METR 2025, arXiv:2507.09089 | Perceived speed is not evidence; sourced actuals measure real time |
| Cognitive forcing (commit before seeing the AI's answer) reduces overreliance | B | Buçinca, Malaya & Gajos 2021, CSCW | Consider commit-before-reveal in decision practice; not a universal rule for first instruction |
| Heavy assistant use while writing is associated with weaker engagement and recall | C (preprint, small sample) | Kosmyna et al. 2025, arXiv:2506.08872 | Supporting signal only; do not cite its neural numbers as established |

## Adaptive instruction and measurement

| Guidance | Grade | Basis | How the system applies it |
|---|---|---|---|
| Benefits of worked examples can change with domain experience | B (bounded study; abstract checked) | Kalyuga, Chandler & Sweller 2001, DOI 10.1080/01443410124681 | Adjust guidance to demonstrated prerequisites and progress; no universal novice threshold |
| Problem solving before instruction can help when designed to prepare subsequent learning | A (meta-analysis) | Sinha & Kapur 2021, DOI 10.3102/00346543211019105 | Allow a bounded attempt followed by explicit consolidation; do not equate repeated hints with productive failure |
| Effective spacing depends on the intended retention interval | B (fact-learning experiment; abstract checked) | Cepeda et al. 2008, DOI 10.1111/j.1467-9280.2008.02209.x | Use the engine and retention goal; no fixed delay for every topic |

**Design choices:** distinguish instruction, practice, retrieval, and assessment; preserve learner production where it is the target; adapt feedback to prerequisites, error, request, and time. Batch independent generative prompts without answer leakage. Mark changed assumptions. Assess explanation, application, and delayed retention separately. These choices are evidence-informed and preference-informed; their combined effectiveness has not been measured. Elite biographies do not establish a universal learning method or general cognitive enhancement.

## Lens folders and their status

`references/lenses/` (Make It Stick, Ultralearning, scaffolding, tools for thought, smart notes) carry `grounded: false`: written from model knowledge of the books, not checked against them. Where a lens and this ledger disagree, follow the ledger (example: Make It Stick recommends interleaving broadly; the meta-analysis restricts the benefit to confusable items).

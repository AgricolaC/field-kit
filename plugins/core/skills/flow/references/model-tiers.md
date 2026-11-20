# Model tiers

Defaults for each delegation role. Set on 2026-11-16 from public benchmarks and user experience; rewritten on 2026-11-20 against the 2026-11-19 Artificial Analysis charts and the Gemini 4 Neon model card. Plan roles use this file unless the user names another model or effort; the user's word in conversation wins. Benchmarks test single tasks; user experience in long sessions is evidence they lack and explains where defaults differ from the top benchmark pick.

**Available (2026-11-20).** Claude Code: Fable, Opus, Sonnet, Haiku (low to max). Antigravity: Neon, Hydrogen (low to xhigh); Argon (low to high); Gemini 3.8 Flash; Opus, Sonnet (up to xhigh). Carbon, OpenAI and Grok are not available. For months with only the Gemini plan, see [Gemini-only months](#gemini-only-months). Costs are Artificial Analysis cost per Intelligence Index task unless a row names another benchmark, and proxy quota ([Subscription quotas](#subscription-quotas)).

## Defaults by role

| Role | Default | Step up or alternative | Why |
|---|---|---|---|
| Reviewer | Fable medium or high; Opus high | Fable xhigh or Opus xhigh (extremely important review only); Neon high cross-family candidate for Claude-written work (untested) | Different model from author, fresh context. Fable leads reasoning at every price; Opus high from user experience; Neon lacks slop and transparency data. |
| Implementer, small test-checked tasks (few turns) | Haiku xhigh | Neon low (Gemini quota) | Index 35 at $0.25; Terminal-Bench 4.0 about 29 (matches Neon low at a third of the cost). Full agentic harness: Haiku max 30 at $2.25 vs Fable medium 53 at about $2.89, so longer loops use standard code. |
| Implementer, standard code | Neon medium | | Index 55 at $1.90; beats Hydrogen high (51 at $1.87), Opus medium (48 at $2.45), Sonnet high (42 at $1.64) for the same or less. |
| Implementer, critical or tricky code | Neon xhigh or Fable high (family opposite reviewer) | Fable medium (when cost matters) | Coding Agent Index: Antigravity + Neon xhigh 59 at $6.86; Claude Code + Fable high 58 at about $7.51, + Fable medium 53 at about $2.89. Fable xhigh and max add nothing. |
| Implementer, long terminal work | Opus high | Opus xhigh or Neon xhigh; Neon high (when cost matters) | Terminal-Bench 4.0: Opus high 56.6, Opus xhigh 59.6, Hydrogen high 54.0; Neon high about 62, xhigh about 64 (overlapping scatter). User experience favours Opus in long sessions. Contested ([Open questions](#open-questions)). |
| Researcher, source mapping and evidence | Hydrogen high (extracts and quotes) | Neon medium or high first finds and ranks sources when selection needs judgment | Hallucination 8.6% at $1.87 per agentic task. Neon medium scores higher at the same cost (index 55 vs 51) but hallucinates twice as often (16.3%); Sonnet 43% to 64%. Argon high (4.3%) costs $4.97 per agentic task. |
| Researcher, reasoning over evidence | Fable medium | Fable high (proofs, physics, research maths); Fable low (quick knowledge questions) | HLE-Diamond: every level above about $0.13 per question scores below a Fable level costing the same or less. CritPt: Fable high 73.0, Opus xhigh 67.5, Hydrogen xhigh 66.0, Neon 59 to 62. |
| Checker for science and maths, cross-family | Hydrogen xhigh | Carbon medium (if access arrives) | CritPt 66.0 (best available Gemini level); hallucination 8.5%. |
| Fact-checking a claim against its source | Argon high (one call per claim) | Hydrogen high (when Argon quota runs low) | Hallucination: Argon high 4.3%, Hydrogen high 8.6%. Argon high costs $0.009 per Omniscience question (cheap single calls, expensive agentic loops). |
| Ingester | Haiku high or xhigh (script-checked output) | Hydrogen medium or high (messy tables, large files, or one made-up value is costly) | Hallucination: Haiku 34% to 41%, Hydrogen medium 12.6%, Hydrogen high 8.6%. Neon is not an ingester. Run `bin/extract-media` first. |
| Scribe | Haiku max or xhigh | | PersonalityBench measured only Haiku max (slop 11, transparency 77). Quotes the user's words. |
| Human-facing writing from checked material: plans, reports | Sonnet xhigh or Opus high | Sonnet max (documents that matter most); Opus max (when text needs knowledge or reasoning) | Only max levels are measured (plus Sonnet medium): Sonnet max organization 85, transparency 100 (both first); Opus max 79 and 90, Omniscience net 48 vs Sonnet 31. Sonnet medium drops to 52 and 83, so high and xhigh likely sit between. Max costs about 2.5x xhigh per index task, but one document takes little quota. |
| Documents and deliverables | Neon high | Opus xhigh (Claude side) | GDP.pdf all-pass: Neon high 33.4 (first); Neon xhigh drops to 28.0. GDPval: Opus xhigh 1836 at $6.05; Neon unmeasured. Contested. |
| Reading images, slides and screenshots | Argon medium (single calls) | Opus (any level) | MMMU-Pro: Argon medium 88, Opus max 88, Opus low 85. Neon and Hydrogen unmeasured; Google's table puts Neon above Opus on charts (73.5 vs 66.3) and video (89.0 vs 83.7). |
| Long context, over 256k tokens | Neon high | | GraphWalks 256k to 1M: Neon 95.2, Opus 66.8 (Google's table; effort not stated). |
| Video or 3D built in code | Opus max (video); Fable max (3D) | | Code2Video: Opus max 1536 (first). AA-3D: Fable max 1271 (first available). Rare. |
| Coordinator | User's choice; Opus (Claude), Neon high (Gemini) | | Neon high: index 60, top four in all six AA capability domains. Hydrogen high (earlier Gemini choice) scores 51. |

## Gemini-only months

Fable, Haiku and every max level are unavailable. Opus and Sonnet still run in Antigravity up to xhigh on non-trial Pro and on Ultra, on the Claude and GPT meter (separate from Gemini quota). Swap Claude defaults below; Gemini defaults stay.

| Claude default | Gemini-only substitute | Why |
|---|---|---|
| Fable: reasoning, knowledge questions, tutoring | Neon high; Neon xhigh (hardest) | Best available HLE-Diamond (about 68, 71.5) and Omniscience net (54 to 55) |
| Fable: proofs, physics, research maths | Hydrogen xhigh; Opus xhigh in Antigravity if the plan has it | Higher CritPt than Neon (role table) |
| Fable: critical code | Neon xhigh | Leads Coding Agent (role table) |
| Fable or Opus: reviewer | Opus high in Antigravity; else Hydrogen xhigh (Neon-written work) | Different model; lowest hallucination among capable Gemini levels (8.5%) |
| Opus: long terminal work, deliverables, grading, language, life interview | Opus at same level in Antigravity; else Neon high | Neon high leads index and GDP.pdf |
| Sonnet or Opus: human-facing writing | Sonnet xhigh or Opus high in Antigravity; else Neon high, then `bin/check-prose` | No Gemini prose data except Argon (worst measured) |
| Opus low: images | Argon medium | Tied first on MMMU-Pro |
| Haiku: small code | Neon low | Matches Haiku xhigh on Terminal-Bench 4.0 |
| Haiku: script-checked ingesting, metadata, journaling | Hydrogen medium | Lower hallucination than Neon low at similar cost |
| Haiku: card review with a literal answer | Hydrogen low | Cheapest measured Gemini level; card holds the answer |
| Haiku: scribe | Hydrogen high, then `bin/check-prose` | Prose unmeasured; lowest hallucination for quoting user |

- **Cross-family checks.** Use Opus or Sonnet in Antigravity (separate Claude and GPT meter). When empty, use another Gemini model and note in the plan that the check is same-family.
- **Spend weekly quota bottom-up.** Bulk: Hydrogen medium ($0.80), Neon low ($0.75). Standard: Neon medium ($1.90), Hydrogen high ($1.87). Critical code only: Neon xhigh ($6.44). Single calls only: Argon.
- **Gemini 3.8 Flash.** Untested; may suit Haiku's mechanical jobs. Trial before giving it a row.

## Learning tasks

Vault defaults, keyed by `vault:learn` playbook. Pick Primary when starting the session (sessions cannot switch models); run Checker as a delegated task on another family over the finished output. In Gemini-only months, swap Claude models via [Gemini-only months](#gemini-only-months). Every row was a guess on 2026-11-16, when two reviewers rejected an earlier version; a row becomes tested once `evals/model-trials/trial report` shows at least 10 planted trials for its canary task on that model and effort ([harness README](../../../../../evals/model-trials/README.md)).

| Task | Stays with the user | Primary | Checker | Canary task | Evidence |
|---|---|---|---|---|---|
| `session`: card review with a literal answer | Recall | Haiku high | None; card holds the answer | | Guess |
| `session`, `grill`, `exam-campaign`: grading a derivation or exam answer | The attempt | Opus medium or high (same for drills and exams) | Hydrogen high regrades a sample of "correct" verdicts | `grading` | Guess |
| `tutor`: a new topic | Writing the concept note | Fable low or medium, or Opus high (one model per session) | Argon or Hydrogen checks note against source | `misconception` | Guess |
| `formulate`, `harvest`: concept notes and cards | Writing or approving every note and card | Opus or Fable medium, reviewing draft | Argon or Hydrogen checks draft against source | `source-check` | Guess |
| `decompose`, `onboard`: slides and past exams into items | Approving items | Hydrogen high; Haiku high when a script checks output | Sampled locators | `source-check` | Transfer from Ingester |
| `gre`, `language` | The attempt | Opus medium | None named; learner cannot catch grammar errors, so sample against a reference | | Guess |
| `visual` | The idea | Implementer, code row | Rendering output | | Transfer |
| Research handed to `research` plugin | Question and conclusion | Both Researcher rows | Argon or Hydrogen on each cited claim | | Transfer |
| Reasoning over checked evidence, checking a proof | The proof | Fable low, medium or high (start at medium) | Second read by Opus; Hydrogen xhigh for science and maths | `grading` | Guess |
| `vault:life-interview` | Scores and record | Opus medium | None | | Guess |
| Journaling, capture, metadata | Content | Haiku high | Script or diff | | Transfer from Ingester |

- **Effort is unsettled for knowledge work.** Anthropic's cost guide reports `medium` matched `high` on research and knowledge tasks; Fable 5.2 migration notes report `medium` to `high` raised most knowledge-work scores. Start at `medium` and let trials decide.
- **Do not rely on feeling stuck.** A learner misses a hypothesis the tutor dropped; the check on the finished note catches it.
- **Switch models between sessions, not inside one.** Mid-conversation switches lose the cache and earlier reasoning.
- **Proof escalation.** A proof still failing at `high` goes to Fable `max`, within the once-a-quarter limit. Skip `xhigh`: it adds little over `high` on reasoning (Fable CritPt +0.5).
- **Gemini 3.8 Flash.** No evidence in any source read here; no row.

## How the families split

- **Claude vs Gemini.** Claude's larger models know more (Omniscience net: Opus 39 to 48, Fable 63 to 67) but every Claude level guesses when unsure (hallucination 34% to 67%). Gemini knows a little less, says so (hallucination 4% to 19%). Claude reasons and writes; Gemini executes and checks, and Neon's coding lead makes Gemini the execution default too.
- **Deep thought or broad knowledge: Fable.** More effort helps (CritPt rises 11.5 points from medium to high). Leads HLE-Diamond at every price and Omniscience net (63 to 67 vs Neon's 49 to 55). Avoid for routine or bulk work, and code at xhigh or max (adds nothing).
- **Lots to do: Neon.** Execution across code, terminal and tool loops, documents, long context, finance and legal analysis, Gemini-side coordination, and anywhere a confident wrong answer is costly. Leads Intelligence Index at every price and Coding Agent Index. CritPt stays flat with effort (62 at low to 60.5 at xhigh; 59 to 62). Avoid for extraction or fact-checking (hallucination 14% to 19%) and hard physics or maths. On critical code, Neon xhigh and Fable high tie; pick opposite the reviewer.
- **Human-judged deliverables or long sessions with the user: Opus.** Leads GDPval (max 1866, xhigh 1836) and PersonalityBench expressiveness and transparency (90 at max), plus user long-session experience. Rests on two benchmarks without Neon. Where both are measured, Opus ties Neon (Terminal-Bench 4.1, FrontierCode), wins CritPt (xhigh 67.5 vs 59 to 62), and loses the index, HLE-Diamond and the Coding Agent Index. Expect this territory to shrink once Neon enters GDPval and PersonalityBench. Avoid for reasoning (Fable wins at every price) and capability per dollar (Neon wins). Three boundaries are contested ([Open questions](#open-questions)).
- **Other families (avoid-for).** Sonnet: avoid at low, medium, high, and never as an Opus fallback (shared quota). Haiku: avoid for knowledge questions, long agentic loops, documents. Hydrogen: avoid for general capability (Neon wins at every price). Argon: avoid for agentic loops (drains quota) and writing or reviewing (slop 68, transparency 22, both worst measured). Carbon: not available.

## Every model and level

"Beaten by" names a level scoring higher for the same or less on relevant benchmarks. Each "None" names what to use instead.

| Model and level | Role | Evidence | Beaten by |
|---|---|---|---|
| Fable low | Knowledge questions, tutoring (with checker) | Omniscience net 63.6 at $0.015/question (near Fable max 66.8); hallucination about 59%; index 54 at $3.10 | Neon medium (index); Fable medium (rest, +23% cost) |
| Fable medium | Reasoning over evidence; reviewer; critical code (Claude) | HLE-Diamond about 66 at $0.18 (Pareto line); CritPt 61.5; index 56 at $3.80; Coding Agent (role table) | |
| Fable high | Proofs, physics, research maths; critical code; important reviews | HLE-Diamond about 74 at $0.47; index 62 at $9.08; Terminal-Bench-Science 2nd of 30; CritPt, Coding Agent (role table) | |
| Fable xhigh | Extremely important review only | Index 62, Coding Agent 58 (equal to high); CritPt +0.5, HLE-Diamond about +2 at 1.6 to 2x cost | Fable high |
| Fable max | Once a quarter (problem nothing else solves); 3D in code; not for code otherwise | 1st on index (65), CritPt (76.5), HLE-Diamond (about 80), Omniscience (66.8); slop 7 (lowest); Coding Agent drops to 56 at about $44; AA-3D (role table) | Fable high (code) |
| Opus low | Reading images (Claude) | Index 35 at $0.98; MMMU-Pro 85 (3 under Opus max) | Haiku xhigh (text); Neon low (index) |
| Opus medium | No benchmark-backed role; keep learning-task uses until trials decide | Index 48 at $2.45; hallucination 67% (highest); GDPval 1590; HLE-Diamond about 52 | Neon medium (index); Fable medium (HLE-Diamond) |
| Opus high | Long terminal work; reviewer; coordinator | GDPval 1709; GDP.pdf 28.8 (best Claude); $3.46; Terminal-Bench 4.0 (role table) | Neon medium, Neon high (index) |
| Opus xhigh | Deliverables (Claude); long terminal step-up | GDPval 1836 matches Fable max (1831) at 1/4 cost; index 57 at $6.05; Terminal-Bench 4.0, CritPt (role table) | Neon high (index) |
| Opus max | Video in code; writing needing knowledge | GDPval 1866 (1st); expressiveness 90 (1st); $10.04; Code2Video, MMMU-Pro, transparency (role table) | Opus xhigh (most deliverables) |
| Sonnet low | None; use Haiku xhigh | Index 26 at $0.51; CritPt 26 | Haiku xhigh |
| Sonnet medium | None; use Haiku xhigh or Neon low | Index 31 at $0.78; slop 28 (worst Claude); organization, transparency (role table) | Haiku xhigh; Neon low |
| Sonnet high | None; use Neon low | Index 42 at $1.64; CritPt 51.5; hallucination 63.6% | Neon low |
| Sonnet xhigh | Human-facing writing (default) | GDPval 1743, $4.09 (between Opus high and xhigh); prose unmeasured | Neon medium (index); shares Opus quota (no fallback) |
| Sonnet max | Human-facing writing that matters most | GDPval 1838 (2nd); slop 18; $10.02; organization, transparency, Omniscience (role table) | Sonnet xhigh (routine docs); Opus max (same cost when knowledge matters) |
| Haiku low | Never | Index 19 | Haiku high |
| Haiku medium | None; use Haiku high | Index 25 at $0.09; CritPt 30.5 | Haiku high |
| Haiku high | Journaling, metadata, card review, script-checked ingesting | Index 30 at $0.16; CritPt 45 | |
| Haiku xhigh | Small test-checked code (few turns); script-checked ingesting | FrontierCode 30; CritPt 47.5; index, Terminal-Bench 4.0 (role table) | Fable medium (long agentic loops; role table) |
| Haiku max | Scribe | Expressiveness 77; hallucination 34% (lowest Claude); index 36 at $0.41; slop, transparency (role table) | Haiku xhigh (non-prose) |
| Neon low | Cheap Gemini worker: small code, document first drafts | Index 44 at $0.75; GDP.pdf 31.4; CritPt 62.0; hallucination 18.8% | Hydrogen medium (extraction) |
| Neon medium | Standard code; finding and ranking sources | GDP.pdf 32.8; Terminal-Bench 4.0 about 54; Terminal-Bench-Science 9th of 30; index, hallucination (role table) | |
| Neon high | Documents, deliverables; long context; long terminal (cost-sensitive); finance, legal, domain analysis; Gemini coordinator | Index 60 at $3.74; Terminal-Bench 4.0 about 62 (label uncertain); GDP.pdf, domains (role table) | |
| Neon xhigh | Critical code; long terminal step-up | Index 61 at $6.44; 1st Finance and Legal; Terminal-Bench-Science 3rd of 30; Coding Agent, GDP.pdf (role table) | Neon high (documents) |
| Hydrogen low | Card review (Gemini-only); else none, use Haiku xhigh | Index 27 at $0.29; Terminal-Bench 4.0 about 7 | Haiku xhigh |
| Hydrogen medium | Ingester (costly errors); Haiku mechanical jobs (Gemini-only) | $0.80; GDP.pdf 32.8; CritPt 61.0; hallucination (role table) | |
| Hydrogen high | Source mapping and evidence; fact-checking (low Argon quota); scribe (Gemini-only) | Hallucination, index, Terminal-Bench 4.0 (role table) | Neon medium (index) |
| Hydrogen xhigh | Cross-family science and maths checker; Fable hard reasoning (Gemini-only) | CritPt 66.0 (above all Neon levels and Opus high); hallucination (role table) | Hydrogen high (source mapping: same hallucination at 1/10 Omniscience cost) |
| Argon low | None until measured | No data in any chart | |
| Argon medium | Reading images (single calls) | $0.022/HLE-Diamond question; index 48 at $4.31; MMMU-Pro (role table; tied 1st available) | Neon medium (index) |
| Argon high | Fact-checking single claims | Hallucination 4.3% (lowest); costs (role table) | Never writer or reviewer (slop 68, transparency 22, both worst) |
| Carbon low | Not available. None | Costs more than Carbon medium (about $7.2 vs $6.5), scores lower | Carbon medium |
| Carbon medium | Not available. If access arrives: fact-checker that also reasons | Hallucination 4.3% (tied Argon high); CritPt 69 | |
| Carbon high | Not available. None | Index about 60 at about $7.8; Coding Agent 55 at $9.75 | Neon xhigh |
| Gemini 3.8 Flash | None until measured | No data in any chart | |

## Subscription quotas

Checked on 2026-11-20 against vendor pages; neither publishes a per-model ratio.

- **Claude plan (one shared pool).** Opus, Sonnet and Haiku share the same five-hour and weekly limits; when Opus runs out, Sonnet does too (user experience).
- **Fable drains faster.** On Max, Ultra and premium seats, Fable "use[s] them faster than other Claude models" and takes at most 50% of the weekly limit; past that it needs usage credits at API rates or another model. On Pro and standard Team seats, Fable is not in the plan and runs on credits. Max subscribers got one to three Fable limit resets at the 5.2 launch, valid until 2027-03-08. ([Fable on your plan](https://support.claude.com/en/articles/15424964-claude-fable-models-on-your-plan), [launch offers](https://support.claude.com/en/articles/17506494-claude-fable-5-2-launch-offers))
- **Antigravity (two meters).** Separate five-hour and weekly meters for Gemini models vs Claude and GPT models, so Opus or Sonnet in Antigravity do not spend Gemini quota. Pro refreshes every five hours up to a weekly cap; Ultra states no weekly cap. ([models](https://antigravity.google/docs/models/), [plans](https://antigravity.google/docs/plans/))
- **Gemini quota tracks work done.** "The rate limits correlate with the amount of work done by the agent", and overage credits charge API prices. Google's Neon launch post says Neon high costs "about 32% lower" per task than Carbon, "so your quota goes further". Cost per task therefore proxies Gemini quota; Argon's $4.97 per agentic task is why it drains the week. ([Google One help](https://support.google.com/googleone/answer/14534406?hl=en), [Neon in Antigravity](https://discuss.ai.google.dev/t/gemini-4-neon-and-orchestrator-neon-are-now-available-in-google-antigravity/202301))
- **Short tasks cost little at any level.** Index costs are dominated by long agentic loops. One document uses a small share of quota even at max, so effort matters most in long loops.
- **API prices per million tokens (input / output).** Haiku 0.10 / 0.50; Hydrogen 1.50 / 7.50; Sonnet, Argon, Carbon 2 / 10; Neon 3 / 15; Opus 4 / 20; Fable 8 / 40. Cost per task differs from price per token: Fable low costs $3.10 per index task vs Opus high's $3.46 because it uses fewer tokens.

## Open questions

Settle each by running the same real tasks both ways and recording the result here.

1. **Long terminal work: Neon high vs Opus high.** Benchmark favours Neon (from a cluttered scatter); user experience favours Opus.
2. **Deliverables: Neon high vs Opus xhigh.** Neon leads GDP.pdf and Opus leads GDPval; no benchmark measures both.
3. **Neon as a reviewer.** Slop and transparency are unmeasured.
4. **Opus and Sonnet in Antigravity.** Whether Antigravity thinking levels match Claude Code effort levels, and the size of the Claude and GPT meter on the user's plan.
5. **Fable's real drain rate.** Anthropic says only "faster than other Claude models". Record the weekly percentage a typical Fable task uses vs an Opus high task of the same size.
6. **Gemini 3.8 Flash** on Haiku's mechanical jobs in Gemini-only months.
7. **Re-read the charts** when Artificial Analysis adds Neon to GDPval or PersonalityBench; Opus territory depends on them.

## Reading the numbers

- **Scatter-plot readings are approximate.** HLE-Diamond is within about 2 points; Terminal-Bench 4.0 for Neon, Argon and Carbon is within about 3 points, and some labels may be swapped. The 2026-11-16 Terminal-Bench numbers for Opus and Hydrogen came from exact labels.
- **Inferred labels.** The Coding Agent Index cost chart truncates Fable labels (costs matched assuming they rise with effort); Hydrogen's level there is unlabelled.
- **Carbon.** Missing from the 2026-11-19 index bar chart; index scores and costs come from the 2026-11-18 Pareto chart and match its Omniscience heatmap order.
- **Argon's two costs.** Cheap per single question, $4.31 to $4.97 per agentic index task, matching the user's report that Argon drains weekly quota.
- **Hallucination rate.** Counts wrong answers among questions not answered right. AA-Omniscience asks without sources, measuring whether a model admits not knowing rather than document faithfulness; extraction rows assume the first carries over.
- **Sonnet transparency vs hallucination.** Sonnet max scores 100 on PersonalityBench transparency (conversational tone) and 43% on Omniscience hallucination (factual restraint). Extraction rows follow Omniscience.
- **PersonalityBench and GDPval coverage.** PersonalityBench measured only max levels, plus Sonnet medium and Argon high. Neon, Hydrogen and Carbon are in neither PersonalityBench nor GDPval.
- **Haiku costs.** Carry an asterisk in the cost chart without explanation.

## Sources

- **Artificial Analysis (2026-11-15, 2026-11-16 screenshots).** Intelligence Index v5.0.1 and evaluation charts (Terminal-Bench 4.0, FrontierCode-AA 2.0, AA-Omniscience, CritPt, GDP.pdf, AA-Briefcase, PersonalityBench). AA forbids automated scraping; refresh manually or via its API.
- **Artificial Analysis (2026-11-19 screenshots).** Intelligence Index and cost/task; Coding Agent Index v2.1 and cost/task; Capability Index Comparison; PersonalityBench (slop, organization, transparency, expressiveness); MMMU-Pro; AA-3D; Code2Video-AA; GDPval-AA v2.1; CritPt v2; Terminal-Bench 4.0; HLE-Diamond; GDP.pdf; Terminal-Bench-Science 0.1; AA-Omniscience (net score, hallucination rate, public/private sets, domain and language heatmaps). Decision Index in that set covers no available models. Carbon index scores from the 2026-11-18 Pareto chart.
- **Gemini 4 Neon model card (November 2026) and launch post (2026-11-18).** Price, Opus 5.5 comparison table (Terminal-Bench 4.1, GraphWalks, multimodal), and Neon's lineage from Carbon.
- **Model availability.** T3 Code provider list on 2026-11-20.
- **`bin/fetch-benchmarks`.** Epoch AI (CC BY) and BenchLM (CC BY-NC) data in `~/.local/state/field-kit/benchmarks/scores.csv`.

Revisit when a model is released or retired, or when user experience contradicts a row.

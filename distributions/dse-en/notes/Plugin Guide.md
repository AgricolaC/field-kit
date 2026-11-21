# Plugin Guide

field-kit is a set of plugins. Each plugin holds skills: Markdown instructions that an agent loads when a task matches. This note says what each plugin does, how they fit together, which skills matter most for data science and engineering work, and which skills are weak, redundant or broken.

The verdicts come from a triage on 2026-11-19. Four extraction workers quoted every skill with file:line, and the coordinator wrote the verdicts from those quotes. Nobody ran the skills on real tasks. A "broken" verdict means the instructions and the code disagree, which was checked by reading. It does not mean the skill was run and failed.

## How the pieces fit

```
rules/global.md          loaded every session, every harness
   │
core:flow                routes a task to skills, or to plain work
   ├─ core:brainstorming → core:writing-plans → craft:tdd / implementer workers
   ├─ core:grilling      stress-tests a plan
   ├─ core:delegate      plans sub-agents; the gate hook enforces the plan
   └─ domain plugins     craft, research, science-*, design, web …
                            │
                       vault plugin  ← most science and research skills end
                                       by filing results into the vault
```

- **Two kinds of skill.** A *routed* skill's description is visible to the agent, which loads it when the task matches. An *explicit-only* skill (`disable-model-invocation: true`) costs nothing until you call it by name, for example `/science-math:pymc`. Most science and vault skills are explicit-only, so they do not crowd the router.
- **The vault hand-off.** Almost every research and science skill ends with a block that files results into `10_Literature/` or `20_Concepts/` through `vault:ingest-deep` or `vault:learn`. Your vault has the same folders, so the block works as written.
- **Guards.** `plugins/core/hooks/deny-dangerous.sh` blocks catastrophic shell commands. `ask-subagent.sh` stops sub-agent spawns that no approved plan covers. Both are installed for Claude Code and Antigravity by `bin/setup-global`.
- **Checking your changes.** `bin/check-manifests`, `bin/check-agent-rules`, `bin/check-hooks`, `bin/check-core` and `bin/check-prose`. Run the smallest one that covers what you changed.

To see what you have and what it costs the router: `plugins/core/skills/flow/scripts/inventory` (add `--full` or `--cost`).

## Start with these

For data science and engineering work, these are the skills worth learning first.

| Skill | Use it when |
|---|---|
| `core:flow` | You are not sure where to start. It picks the route. |
| `core:brainstorming` | A change has no shape yet. It ends in a spec. |
| `core:writing-plans` | The spec is settled and you need tasks with checkpoints. |
| `core:grilling` | You want a plan attacked before you build it. |
| `core:delegate` | Work should be split across sub-agents with write scopes. |
| `craft:tdd`, `craft:bug-fix` | Implementing or fixing with red-green tests. |
| `craft:code-review` | Reviewing a diff against a base commit and a spec. |
| `craft:research` | A factual or API question needs primary sources. |
| `research:paper-lookup` | Finding papers through arXiv, OpenAlex, PubMed, Crossref. |
| `research:experimental-design`, `science-math:statistical-power` | Before you collect data. |
| `science-data:exploratory-data-analysis` | First look at a dataset. Note the broken flags below. |
| `science-math:pymc`, `science-math:shap` | Bayesian models; model explanations. |
| `vault:learn` | Anything done to learn: courses, a tutor session, review. |
| `vault:ingest-deep`, `vault:vault-search` | Getting papers into the vault and finding them again. |

## Verdicts

Verdicts: **keep** (works and earns its place), **trim** (useful, but much of it restates what the model knows), **merge** (overlaps another skill enough to combine), **fix** (the instructions disagree with the code or with another skill), **off** (ships switched off; unrelated to DSE work).

### core: planning, routing, delegation

The center of field-kit. Most of its value is procedure a model would not invent: approval gates, plan files the sub-agent hook checks, evidence rules.

| Skill | Verdict | Note |
|---|---|---|
| flow | keep | `references/routing-guide.md` and `model-tiers.md` describe the original owner's vault and model choices. Rewrite them for yours. |
| brainstorming | fix | `references/prior-art.md:39` links to `meta:cannibalize` with one `../` too few. |
| writing-plans | keep | |
| grilling | keep | |
| delegate | keep | The plan-file format is what the sub-agent gate reads. |
| domain-modeling | keep | Explicit-only. For `CONTEXT.md` and ADRs. |
| wait-what | keep | Plain-language "what actually changed in git". |
| to-tickets | merge | Overlaps `writing-plans`; both turn a spec into steps. |
| wayfinder | keep | For multi-session initiatives. Overlaps `brainstorming` at the start. |
| to-questionnaire | keep | Small and rarely needed. |
| action-first | keep | Explicit-only output-shaping mode. |

### craft: software engineering

| Skill | Verdict | Note |
|---|---|---|
| tdd | trim | Mostly restates red-green-refactor the model already knows. |
| bug-fix | keep | |
| code-review | fix | Names subagent types that do not exist (`code-reviewer.md:8`) and cites ADR-0010 for a tier model the ADR does not contain. |
| codebase-design | keep | |
| how | keep | |
| research | keep | Graded evidence ledger. Overlaps `research:paper-lookup` for papers; use this for API and standards questions. |
| prototype | keep | |
| unslop | keep | Pairs with `bin/check-prose`. |
| code-archaeology | keep | Explicit-only. |
| markdown-mermaid-writing | fix | Names `bin/agy`, which does not exist; three internal links are dead; it bans `mindmap` and then uses one in a template. |

### research: literature and scientific method

Strong on procedure, weak on its scripts. Several command lines in the SKILL.md files do not match the scripts' arguments.

| Skill | Verdict | Note |
|---|---|---|
| paper-lookup | keep | Records each query so a search can be repeated. |
| peer-review | keep | Manuscripts and protocols; `craft:code-review` is for code. |
| experimental-design | keep | |
| citation-management | fix | Calls a `parallel-web` skill and a `pyzotero` skill, neither shipped. |
| literature-review | fix | Says the `parallel-cli` dependency was removed, then still uses it; `search_databases.py` example omits its required argument. |
| database-lookup | fix | Prefers a `gget` skill that is not shipped. |
| hypothesis-generation | merge | Overlaps `scientific-brainstorming` and `experimental-design`. |
| scientific-brainstorming | fix | Two script examples omit required arguments. Overlaps `core:brainstorming` in name only. |
| scientific-critical-thinking | trim | Mostly general knowledge. |
| scientific-writing | fix | All four script examples at `SKILL.md:40-44` disagree with the scripts. |

### science-data, science-math, science-sim: libraries

Most of these are library cheat sheets. The model already knows scikit-learn, Lightning, Transformers, Polars and NetworkX well. What these skills add is the vault hand-off and a few verification rules. Treat them as optional.

| Skill | Verdict | Note |
|---|---|---|
| exploratory-data-analysis | fix | Passes `--input` and `-o` to scripts that take neither (`SKILL.md:36-41`). |
| datalad | keep | Provenance rules the model does not volunteer. |
| polars | fix | Uses `.collect(streaming=True)` while its own reference says that API is deprecated. |
| dask | trim | Points to a `vaex` skill that does not exist. |
| zarr-python | fix | Teaches Zarr v2 names its own reference calls removed in v3. |
| pymc | fix | `az.compare(..., ic="loo")` contradicts the bundled script's note on the ArviZ API. |
| shap | keep | |
| statistical-power | fix | Documented CLI flags do not match `power.py`. |
| statistical-analysis | trim | Overlaps `statsmodels` and `pymc`. |
| statsmodels | trim | |
| uncertainty-and-units | fix | Every CLI example uses flags the scripts do not define. |
| timesfm-forecasting | fix | `forecast_csv.py` flags do not match. |
| optimize-for-gpu | keep | Verifies speed-ups instead of assuming them. |
| scikit-learn, pytorch-lightning, transformers, torch-geometric, stable-baselines3, umap-learn, sympy | trim | Mostly general knowledge. `umap-learn` fits a fresh scaler on test data at `SKILL.md:56`, which is a leakage bug. |
| simpy | fix | Four of six commands use flags the scripts lack. |
| fluidsim | fix | All six commands disagree with the scripts. |
| networkx, qiskit, pennylane | trim | |
| cantera, pybamm | keep | Off-topic for most DSE work, but carefully written. |
| what-if-oracle | merge | Overlaps `core:grilling`. |

### science-viz: figures, posters, slides

| Skill | Verdict | Note |
|---|---|---|
| scientific-visualization | fix | `--journal` flag does not exist in `style_preview.py` or `figure_export.py`. |
| matplotlib, seaborn | trim | Mostly general knowledge. |
| scientific-schematics | fix | `--prompt` and `--type` do not exist; the AI path needs an OpenRouter key. |
| scientific-slides | fix | Three of its commands disagree with the scripts. |
| latex-posters | keep | `-dEmbedAllFonts` advice is unverified. |
| venue-templates | fix | `--venue` and the positional path do not exist in the scripts. |

### vault: the knowledge base

| Skill | Verdict | Note |
|---|---|---|
| learn | keep | The main entry for study. Mentions a Turkish profile and a `PURSUIT.md` you create on first use. |
| ingest-deep | fix | Names tools (`read_file`, `ingest_document`, `update_frontmatter`) that no shipped MCP server defines; the host's own file tools work instead. |
| vault-search | keep | Run from the vault root or pass `--vault`. First use downloads an embedding model. |
| knowledge-batch-ingest | fix | Same undefined tool names; says never change notes without confirmation, which `vault-health` contradicts. |
| knowledge-rename | keep | |
| media-transcript | keep | Assumes macOS and Homebrew. |
| meeting-summary | fix | Reads a setting key that nothing defines. |
| relational-mesh | fix | Cites an ADR that is not shipped and a `person.md` template that does not exist. |
| vault-graph | fix | Says "100% offline" but the HTML loads d3 from `d3js.org`. |
| vault-health | fix | Description promises backlinks and tags; the body covers neither. Repairs without asking. |
| vault-principles | fix | Points to `vault/scripts/`, which does not exist. |

`vault:life-interview` is not shipped. It was written around one person's daily telemetry.

### meta and factory: building field-kit itself

| Skill | Verdict | Note |
|---|---|---|
| writing-skills | keep | Use it before you add or edit a skill. |
| plugin-review | keep | Audit a foreign plugin before adopting it. |
| cannibalize | keep | |
| onboard | keep | Picks which plugins a project needs. |
| wizard | keep | |
| interview | keep | Interviews you into a new repo's `AGENTS.md`. |
| compression-stack | keep | |

### Switched off: design, studio, web, mobile, seo

These ship with `enabled: false` in the marketplace. Switch one on when a project needs it.

- **design**: UI critique and audits. `design`, `audit` and `agent-browser` are the useful ones. `overdrive` promises WebGL and shaders it does not cover. `presentation-design` names tools (`create_pptx`) that do not exist.
- **studio**: art direction, image and video production. Unrelated to DSE work.
- **web**: React, Next.js, Zod, security. `nextjs` and `react-best-practices` point at eight skills that are not shipped. `local-first-storage`, `schema-validation-zod` and `web-security-hardening` carry examples from one music app.
- **mobile**: PWA and Tauri. `tauri-v2` sets `"csp": null`, which `web-security-hardening` forbids.
- **seo**: local-business SEO with a Turkish-market focus.

## The pattern behind most "fix" verdicts

Most broken skills share one defect: the SKILL.md shows a command line that the bundled script's `argparse` does not accept. This can be checked by a script. If you maintain these skills, a checker that parses every `python3 scripts/X.py …` line and compares it with `X.py`'s parser would catch all of them.

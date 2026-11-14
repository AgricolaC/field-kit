# Phase 1 Findings — Cognitive-Augmentation Plugin Adoption

**Date:** 2026-08-25 | **Phase:** 1 of 4 (Deepen Research) — complete
**Parent handoff:** `docs/handoffs/2026-08-25_cognitive_augmentation_plugin_adoption_handoff.md`
**Method:** every claim below comes from reading source in a local clone, not from a README, `plugin.json`, or a search snippet. Where a project's own prose disagrees with its code, the code is recorded and the discrepancy named.

Clones live in `/Users/berkcalisir/.claude/jobs/05a5ef38/tmp/` (job-scoped; reclone if the job is deleted).

---

## 0. Verdict Summary

| Candidate | License | Blocking issue found | Phase 1 disposition |
|---|---|---|---|
| `cc-thinking-skills` | MIT | None mechanical. But its own evidence file records **zero** measured efficacy. | Adoptable; adopt on design merit, never on "eval-backed" |
| `learning-opportunities` (+ `orient`, + `learning-goal`) | CC-BY-4.0 | None. Hook is already Claude Code-native. | Adoptable, cheapest of the five |
| `aio-advisor` | MIT | Real embedding infra + silent `npm install` on first use | Adoptable only with the Phase 2 infra decision made first |
| `private-journal-mcp` | MIT | Live stdio process; two separate network fetches; fail-open path resolution | Adoptable only with explicit sign-off (handoff §4) |
| `second-brain-skills` | **NONE** | **No LICENSE file → all rights reserved. Not adoptable.** | **Rejected on license, independent of merit** |
| `claude-youtube` (new) | MIT | None | Strictly dominates `second-brain-skills` on the creator axis |

---

## 1. `cc-thinking-skills` — the audit says the opposite of what it looks like

`github.com/tjboudreaux/cc-thinking-skills` · MIT (TJ Boudreaux, 2025) · 28 skills, 28 `SKILL.md`

**Confirmed by reading all 28 frontmatter blocks:** every skill carries `disable-model-invocation: true`. Deliberate-invoke only, so ambient context cost is the ~33 tokens/skill the harness loads for discovery, not the skill body. Descriptions are uniformly high quality — each states a *triggering condition* rather than a topic ("Use when search or investigation could run forever…", "When a claim, doc, test, metric, or assumption conflicts with observed behavior…").

**The important correction.** The parent handoff describes `analysis/AUDIT.md` as "an eval-backed claims audit." Read end to end with its machine-readable authority `analysis/evidence.json`, it is the reverse: an honest ledger of the *absence* of evidence.

```
summary.portfolio_run_status      = "no_run"
summary.portfolio_model_calls     = 0
summary.workflow_run_status       = "no_run"
summary.workflow_model_calls      = 0
summary.elevate_count             = 0
summary.auto_retain_count         = 0
summary.manual_only_count         = 28
summary.evidence_validity         = "provisional"
summary.product_disposition_global= "no_automatic_elevation"

summary.historical_statistical_status_counts_active =
  { unmeasured: 14, null_or_no_lift: 6, ceiling_or_near_ceiling: 4,
    directional_not_significant: 1, negative_or_adverse: 1,
    null_not_significant: 1, significant_below_utility_margin: 1 }
```

All 28 survivors are `manual_only_quarantine`. The single best directional row is `thinking-scientific-method` at **+4.0pp** fault-localization accuracy (n_scored=426, McNemar cc p≈0.00048) — which the repo itself rules **below** its own +5pp utility margin and therefore explicitly *not* elevate-worthy. Its own README-level claims are gated: *"No public 'proven / validated / improves / eval-informed / auto-invoke' claim is authorized."*

It also records an unrecoverable incident: 14 frozen historical result artifacts deleted contrary to their preservation disposition, with paths, byte counts and SHA-256s pinned in a recovery ledger so the loss stays visible.

**What this means for us.** This is the same discipline field-kit exercised in `85e2e1d` when it retracted 21 unearned review verdicts — an upstream that retracts its own claims is a *culture* signal worth weighting heavily. But it is not an *efficacy* signal. Adopt these skills because the prompts are well-written and cheap, if we adopt them. Never cite "eval-backed" as the reason; the evals never ran.

**Overlap with field-kit's existing 77 skills** (assessed by description, not by full-body diff):

| Collision class | `thinking-*` | field-kit already has |
|---|---|---|
| Near-collision, different scope | `thinking-socratic` | `rigor:socratic` (math/ML-scoped; `thinking-socratic` is requirements elicitation) |
| Overlapping | `scientific-method`, `five-whys-plus`, `map-territory` | `core:systematic-debugging`, `craft:diagnosing-bugs` |
| Overlapping | `pre-mortem`, `steel-manning`, `red-team` | `core:grilling`, `forge:grill`, `craft:code-review`, `web:web-security-hardening` |
| Overlapping | `first-principles`, `jobs-to-be-done` | `core:brainstorming`, `core:prd-writer` |
| Direct function collision | `thinking-model-router` | `core:flow` — field-kit already owns the routing seam |

That leaves **~18 with no field-kit counterpart**: cynefin, effectuation, bounded-rationality, circle-of-competence, kepner-tregoe, lindy-effect, margin-of-safety, model-combination, ooda, opportunity-cost, probabilistic, reversibility, second-order, systems, theory-of-constraints, thought-experiment, triz, via-negativa.

---

## 2. `learning-opportunities` — cheapest adoption, and the hook question is settled

`github.com/DrCatHicks/learning-opportunities` · CC-BY-4.0 (Dr. Cat Hicks) — one marketplace repo shipping **three** plugins, not one:

| Plugin | What it is |
|---|---|
| `learning-opportunities` | The core skill + `resources/PRINCIPLES.md` |
| `learning-opportunities-auto` | The PostToolUse hook |
| `orient` | Generates a repo-specific `orientation.md` into the core skill's `resources/` |

Plus a **separate repo**, now cloned: `github.com/DrCatHicks/learning-goal` · CC-BY-4.0 (Dr. Michael Mullarkey / Dr. Cat Hicks) — SMART + Mental Contrasting with Implementation Intentions, one skill, one `PRINCIPLES.md`.

*Handoff correction:* §2 predicted the companion was a goal-setting skill inside the same repo. It is not — `orient` (repo onboarding) is in-repo; `learning-goal` (MCII goal-setting) is the separate repo.

**The hook portability question is answered: it is already Claude Code-native.** The repo ships *both* variants, and the handoff only saw the Codex one:

- `learning-opportunities-auto/hooks/hooks.json` — native Claude Code: `PostToolUse`, `"matcher": "Bash"`, `command` type.
- `learning-opportunities-auto/hooks.codex.json` — the Codex variant.

`hooks/post-tool-use.sh` is 60 lines of `bash` with **zero dependencies beyond standard Unix tools**. It greps the tool payload for a `git commit`, extracts `session_id`, rate-limits to **2 offers per session** via a `$TMPDIR` state file, and emits `hookSpecificOutput.additionalContext` nudging Claude to *offer* (never start) a 10–15 minute exercise. It fails open harmlessly by design — the source comments its own false-positive tolerance.

Against idea #87 §1.2 Grill Point 6 ("a new hook layer must reduce sediment, not add to it"): this is about as small as a hook gets — one matcher, one event, self-limiting, no state outside `$TMPDIR`.

**`PRINCIPLES.md` is real learning science, not vibes.** ~19 primary citations (Bjork, Dunlosky, Roediger & Karpicke, Sweller & Cooper, Kalyuga, Soderstrom & Bjork, Tankelevitch et al. CHI 2024, Giebl et al. 2021). It names a specific risk profile for AI-assisted development — generation effect undermined, fluency illusion amplified, spacing eliminated, metacognition suppressed, retrieval underused — and each technique in `SKILL.md` maps to counteracting one of those.

This is also the candidate that most directly answers the user's stated goal ("bootstrap my learning process and my brainpower"). The others augment *reasoning during a task*; this one is the only one that targets *the user's retained skill after the task*.

---

## 3. `aio-advisor` — the "semantic search" claim is TRUE, which is the expensive answer

`github.com/aiocean/claude-plugins`, subfolder `plugins/aio-advisor` · MIT · 4 skills, 223 markdown files, 5.0 MB

The handoff flagged this as the most important unknown, framed as: real index (expensive) vs. prompt-routing over markdown (cheap). **It is a real index.** From `scripts/build-embeddings.ts` and `scripts/search-patterns.ts`:

- Model: `Snowflake/snowflake-arctic-embed-xs`, 384-dim, `dtype: "fp32"`, loaded via `@huggingface/transformers` ^3.4.1.
- Cosine similarity computed in-process over a `vector: number[]` per document.
- Prebuilt `embeddings.json` ships for **two** of the three corpora: `skills/aio-mental-models/scripts/embeddings.json` (591 KB) and `skills/aio-threat-models/scripts/embeddings.json` (296 KB).
- **No prebuilt `embeddings.json` for the 137 architecture patterns.** `aio-architect-advisor`'s Step 2 names `npx tsx search-patterns.ts` as its *primary* method — so on a clean install that path requires running `build-embeddings.ts` and pulling model weights first.

**The undisclosed side effect.** Every entry point calls `ensureDeps()`:

```ts
async function ensureDeps() {
  try { await import("@huggingface/transformers"); }
  catch { console.error("Installing dependencies (first run only)...");
          execSync("npm install", { cwd: __dirname, stdio: "inherit" }); }
}
```

A skill invocation silently shells out to `npm install` and then downloads model weights. That is a network call the plugin's own description never mentions, and it directly contradicts handoff §6's bar of "no new network dependency introduced silently."

**The infra collision is real and it is three-way.** Verified `plugins/vault/scripts/semantic_engine.py:27,64,298` — field-kit's `vault:vault-search` is not prose, it is a working implementation: `fastembed` `TextEmbedding` with `BAAI/bge-small-en-v1.5` + SQLite-vec into `.understory/vectors.sqlite`. Adopting both new candidates as-is means:

| Stack | Runtime | Library | Model | Store |
|---|---|---|---|---|
| field-kit `vault-search` | Python | `fastembed` (ONNX) | `BAAI/bge-small-en-v1.5` | `.understory/vectors.sqlite` (SQLite-vec) |
| `aio-advisor` | Node + npx tsx | `@huggingface/transformers` | `Snowflake/arctic-embed-xs` | `embeddings.json` per corpus |
| `private-journal-mcp` | Node (MCP server) | `@xenova/transformers` | `Xenova/all-MiniLM-L6-v2` | sidecar `.embedding` JSON per entry |

Three embedding libraries, three models, three stores, two language runtimes.

**Cheap path that survives all of this:** the non-semantic entry points are dependency-free bash over the markdown corpus — `list-patterns.sh` (filter by volume/keyword), `compare-patterns.sh` (side-by-side section extraction), plus a hand-written 15-row routing table inside `aio-architect-advisor/SKILL.md` that maps context → pattern names with no index at all. The 223-file reference corpus is usable via that table and plain `Grep` with zero new infra.

---

## 4. `private-journal-mcp` — mechanics fully resolved

`github.com/obra/private-journal-mcp` v2.0.1 · MIT · Jesse Vincent — **the same author as `superpowers`, field-kit's own upstream.**

| Question from handoff §2 | Answer (source) |
|---|---|
| Local stdio, zero network? | stdio: **yes** — `StdioServerTransport` (`src/server.ts:5,334`). Zero network: **no**, see below. |
| Which embedding model? | `Xenova/all-MiniLM-L6-v2` via `@xenova/transformers` ^2.17.2, `pooling: 'mean', normalize: true`, 30 s init timeout (`src/embeddings.ts`). |
| Plain files or binary index? | **Plain files.** `.private-journal/YYYY-MM-DD/HH-MM-SS-microseconds.md` with YAML frontmatter, plus a sibling `.embedding` JSON per entry. Fully greppable, diffable, no opaque index. |
| Overlap with `vault-search`? | Real, but see the table in §3 — a third distinct stack. |

Five MCP tools: `process_thoughts`, `search_journal`, `read_journal_entry`, `list_recent_entries`, `read_recent_entries`.

**Two network fetches the README's "no external API calls required" does not cover.** That claim is true of *inference* only.
1. Model weights are pulled from the HuggingFace CDN into `~/.cache/huggingface/hub/` on first run — the timeout error text (`Try: rm -rf ~/.cache/huggingface/hub/.locks/`) confirms the cache path.
2. The documented install is `claude mcp add-json private-journal '{"type":"stdio","command":"npx","args":["github:obra/private-journal-mcp"]}'` — `npx github:…` resolves against GitHub **on every launch**, not once.

Journal *content* genuinely never leaves the machine. The process is not network-isolated.

**Invariant to inject at Phase 4 step 4 (fail-open path resolution).** `src/paths.ts::resolveJournalPath` walks a fallback chain `cwd → $HOME → $USERPROFILE → /tmp → $TEMP → $TMP` and returns the first non-empty candidate — it never checks writability, and with `HOME` unset the user's private journal silently lands in `/tmp/.private-journal`. Under field-kit's own Foreign Root Verification invariant (`env HOME=$(mktemp -d)`), that is exactly the case we test for. A graft must fail closed instead.

---

## 5. `second-brain-skills` — rejected on license, before merit is even reached

`github.com/coleam00/second-brain-skills`

**There is no LICENSE file in the repository.** No SPDX identifier, no license field. Under default copyright that is all-rights-reserved, and `meta:cannibalize` step 5 requires recording a license in every grafted file's provenance header — there is nothing to record. **This is a hard blocker independent of quality.**

For completeness, the merit case was weak anyway. Five skills, not a suite: `sop-creator`, `skill-creator`, `brand-voice-generator`, `pptx-generator`, `mcp-client`. Two duplicate capabilities field-kit already ships — `pptx-generator` against `vault:office-workflow` + `vault:presentation-design`, `skill-creator` against `meta:writing-skills`. The Remotion video work is a `rules/` directory, not a skill. Net new for a creator use case: `brand-voice-generator` and `sop-creator`.

### Stronger alternative found (handoff §3 Phase 1 Task 5)

`github.com/AgriciDaniel/claude-youtube` · **MIT** · 334 stars, 68 forks · beta, actively developed · 5,300+ lines markdown, 1,300+ lines Python, 39 files.

One orchestrator skill with 14 sub-skills: `audit`, `seo`, `script`, `hook`, `thumbnail`, `strategy`, `calendar`, `shorts`, `analyze`, `repurpose`, `monetize`, `competitor`, `metadata`, `ideate`.

Critically, **it functions with zero API credentials** by accepting manual data input. Optional integrations (YouTube Data API key, DataForSEO MCP at ~$0.002–0.04/command, NanoBanana MCP + Gemini key) are opt-in, not required. It dominates `second-brain-skills` on license, scope, specificity to the YouTube case the user actually named, and dependency posture.

It has *not* been cloned or source-read — that would be Phase 1 work only if Phase 2 says the creator axis is a real near-term plan rather than a hypothetical.

---

## 6. Addendum candidates (handoff §7)

### 6.1 Tonone — `github.com/tonone-ai/tonone` v1.13.0 · MIT

Counts verified directly: **100** agents (`agents/*.md`), **449** `SKILL.md` files. *(Handoff §7.1 said ~421 skills / 449 subdirectories — the SKILL.md count is 449.)*

The four leads, each now verified in source rather than inferred:

**(a) XS–XXL depth/cost ritual** — `agents/apex.md:81–112`, verbatim. Six tiers from `XS — (sonnet × 1, no review)` through `XXL — (all relevant specialists in parallel + adversarial review pass)`, each carrying `Est. tokens / Est. cost / Time`, plus a separate `+ Apex overhead (opus)` line and a mandatory `My recommendation: [tier] because [reason].` The file guards against its own ritualization: *"Only show tiers that make sense… Don't use it as a ritual for every task."* This is a direct, concrete complement to the swarm-cost-model memory (cheap workers / top-tier coordinator) — it makes that cost model *visible to the operator before dispatch* instead of implicit.

**(b) `Finding` dataclass** — `team/shared/report_schema.py`. Confirmed richer than field-kit's `{rule, file, line, snippet, message}` in `plugins/forge/dag/review.py`:

```python
@dataclass
class Finding:
    severity: str     # CRITICAL | HIGH | MEDIUM | LOW | INFO
    title: str
    detail: str
    location: str     # file:line, table.column, resource type, etc.
    recommendation: str
    effort: str       # S | M | L
    id: Optional[str] = None   # CVE-ID, rule ID, etc.
    def __post_init__(self):   # rejects invalid severity/effort at construction
```

Plus `Summary` (per-severity counters + `total`) and `AgentReport` (agent/skill/target/findings/timestamp/metadata, `SCHEMA_VERSION = "1.0"`). The load-bearing parts field-kit lacks: **`recommendation`** and **`effort`** (a finding you can triage, not just read), and **validation in `__post_init__`** (an invalid severity cannot be constructed). Note field-kit's `GapAuditor` and `idea_linter` already have their own separate severity notions — grafting this means unifying three, not adding a fourth.

**(c) Compliance suites** — `tests/test_skill_compliance.py` (12 checks), `tests/test_agent_compliance.py` (11 checks). Delta against field-kit's `SkillAuditor` (9 rules: `frontmatter_length`, `discipline_binding`, `shallow_stub`, `missing_frontmatter`, `name_mismatch`, `broken_link`, `banned_pattern`, `ghost_skill_reference`, `absolute_path`):

*Tonone checks field-kit does not:* `test_description_has_trigger_phrases` (≥2 trigger phrases — field-kit has a `trigger:` field but never audits description quality); `test_skills_have_structured_workflow` (≥2 numbered steps — field-kit's `shallow_stub` is a byte-length check, not a structure check); `test_skill_name_is_kebab_case`; `test_no_emoji_in_skills`; `test_frontmatter_marketplace_metadata` (non-empty `tags`); `test_skills_have_identity_or_title`.

*Field-kit checks Tonone does not:* `broken_link`, `ghost_skill_reference`, `absolute_path`, `discipline_binding`, redundancy detection. Field-kit audits **referential integrity**; Tonone audits **authoring quality**. They are complements, not competitors.

*The genuinely novel primitive:* the **drift ratchet** — `test_known_severity_drift_still_exists` and `test_known_emoji_drift_still_exists`. Known violations are pinned in the test suite so that (i) any *new* violation fails the build and (ii) the pinned list cannot be quietly cleaned up without the test that asserts its existence also failing. This is a mechanical way to accept existing debt without letting it grow — the same fail-closed spirit as field-kit's `chmod 444` contract locks, applied to lint debt. Worth a closer look on its own merits.

**(d) 6-field Helm→Apex product-brief schema** — `problem` / `target_user` / `success_criteria` / `constraints` / `feasibility_ask` / `out_of_scope`. Not yet read in source; deferred, since it competes with `core:handoff` and `core:prd-writer` shapes field-kit has already iterated on.

Handoff §7.1's structural conclusion holds and is reconfirmed: Tonone has no deterministic control plane, no Gate 2 equivalent, no locked contract oracle, no ledger. It does not compete with field-kit's governance layer.

### 6.2 jeremylongshore — `github.com/jeremylongshore/claude-code-plugins-plus-skills`

Counts confirmed from the repo itself, not a cached snippet: **471 plugins, 3,069 skills, 347 agents**, self-described as reproducible per-cohort. First-party tooling is MIT; **mirrored external plugins retain their upstream licenses verbatim** — so it is substantially an aggregator, and license diligence falls per-plugin, not once at the marketplace level. CLI is `ccpi`, published as `@intentsolutionsio/ccpi` on npm; catalog browsable at `tonsofskills.com`.

**On vetting, its own docs are the argument against treating scale as quality:** it describes submission intake standards, external PR review standards, and CI gates — but the certification program (tiers T0–T4 with evidence hashing) is **planned and not yet implemented**. Per handoff §7.4, nothing here is pre-vetted. Any single plugin pulled from it needs the same source-read as everything above, and its license checked individually.

---

## 7. What Phase 1 changed about the decision

1. **One candidate is out on a hard blocker** (`second-brain-skills`, no license), and a strictly better MIT replacement exists if the creator axis is real at all.
2. **The expensive branch of the `aio-advisor` question resolved to "expensive"** — real embeddings, plus an undisclosed `npm install` side effect. The infra question the handoff said to ask "only if Phase 1 confirms real infra" is now live, and it is three-way, not two-way.
3. **`private-journal-mcp` is not zero-network**, though its journal content genuinely stays local. The handoff's §4 sign-off requirement stands, now with specific costs to sign off on.
4. **The `learning-opportunities` hook needs no translation work at all** — the Claude Code variant already ships. That removes the main cost objection to the only candidate that targets the user's actual stated goal.
5. **`cc-thinking-skills` must not be adopted on evidence grounds.** Its own ledger says zero elevate, zero model calls, 14/28 unmeasured. Adopt on prompt quality and cost, or not at all.
6. **Tonone's drift-ratchet is a better find than any of its four flagged leads** — a mechanical debt ceiling that composes with field-kit's fail-closed philosophy rather than duplicating anything it has.

Nothing here has been graft-tested, benchmarked, or run. No `PASS` / `VERIFIED` / `shipped` verdict is asserted anywhere in this document.

---

## 8. Phase 2 outcome — the candidate question turned into a tooling question

Grill answers on record (2026-08-25): creator axis **deferred until the cognition work ships**; `private-journal-mcp` **deferred to its own tracer**; topology **deferred to Phase 3**. On the candidate set the user declined to hand-evaluate and named the actual need: *"I need a plugin-reviewer… the reviewer itself could be cannibalized from an established design. Even some of our current skills are trying to somewhat achieve this."*

Both halves of that are correct and are recorded below with evidence.

### 8.1 field-kit already tries at this from four directions, and each stops short

| Component | Reviews | Why it does not close the gap |
|---|---|---|
| `SkillAuditor` (9 rules, <35 ms) | our own 77 skills | `plugins/forge/dag/context/skill_auditor.py:73` — *"Ignore upstream/vendored snapshots."* Structurally incapable of auditing a candidate. |
| `TwoAxisReviewer` (`plugins/forge/dag/review.py`) | a git diff against a PRD | reviews code we wrote, not artifacts we are considering adopting |
| `meta:cannibalize` | — | a 5-step prose recipe with per-step completion criteria and **no mechanical gate**; every step resolves to "trust the agent" |
| `meta:triage` | issues and external PRs | a state machine for *inbound requests*, not for *foreign artifacts* |

The union of these leaves one uncovered case, and it is the one that matters here: **audit a foreign artifact before adopting it.**

### 8.2 The established design is official tooling already installed on this machine

Verified by running it locally, not by reading docs.

`claude plugin eval` ships the arm structure `cc-thinking-skills` preregistered and never executed:

```
--ablation <mode>   Run a no-plugin baseline arm and report the score delta
                    (none | with-without; graders marked with-only, incl.
                    `tool_used: Skill`, are a plugin-fired indicator)
--threshold <0..1>  Exit 1 if any case score is below this threshold
--max-cost-usd      Hard cost ceiling; abort and report partial (exit 2)
--runs <n>          Override per-case runs (default: case.runs ?? 3)
--json [path]       Full run result (prompts, graders, per-run scores)
```

A no-plugin baseline with a score delta, a plugin-fired indicator, and an **exit-1 threshold gate** — which is field-kit's binary-gate idiom exactly. Cases are `evals/**/case.yaml` (or `prompt.md` + `graders/*.md`); `claude plugin eval init` authors a suite by interview.

`claude plugin details <name>` supplies the cost half, e.g. for `core@field-kit`: `Always-on: ~712 tok`, per-component always-on ~30–40 tok and on-invoke up to ~11.6k (`subagent-driven-development`). This independently corroborates the harness's ~33 tok/component discovery cost.

**field-kit has zero evals infrastructure** — verified: no `evals/` directory anywhere in the repo, and no `experimental.evals` key in any `plugin.json` or `marketplace.json`. This is the single hole that cannot be filled by writing more prose.

### 8.3 Recommended three-layer design (field-kit authors only Layer 3)

**Layer 1 — Structure. Take, do not build.** `plugin-dev:plugin-validator` and `plugin-dev:skill-reviewer` (official, on disk at `~/.claude/plugins/marketplaces/claude-plugins-official/plugins/plugin-dev/agents/`) check manifest correctness, directory structure, component frontmatter, description-triggering quality, and progressive disclosure. `SkillAuditor` checks referential integrity (`broken_link`, `ghost_skill_reference`, `absolute_path`, `discipline_binding`, redundancy). Union the rule sets; rewrite neither. Tonone's 12 skill / 11 agent compliance checks (§6.1c) fill the remaining authoring-quality gaps.

**Layer 2 — Cost. Wrap, zero authoring.** `claude plugin details`. Field-kit's Context Token Budget Ceiling invariant currently binds only subagent prompts (`SubagentSynthesizer`, <1,000 tok) and nothing on skills; wrapping this closes the asymmetry for free.

**Layer 3 — Provenance & claims. The part that exists nowhere.** The five checks Phase 1 performed by hand, each of which caught something real:

| Check | What it caught in Phase 1 |
|---|---|
| License presence / SPDX | `second-brain-skills` — no LICENSE file, hard blocker, 1 s instead of a full merit review |
| Description-vs-source drift | `aio-advisor`'s undisclosed `execSync("npm install")`; `private-journal-mcp`'s "no external API calls required" |
| Dependency & network surface | `npx github:…` resolving on every launch; HF CDN weight fetches; a third embedding stack |
| Overlap vs the existing 77 skills | ~10 of 28 `thinking-*` collisions, incl. `thinking-model-router` vs `core:flow` |
| Evidence-pinned verdict | — (the graft target itself, below) |

**The primary graft — `cc-thinking-skills/analysis/evidence.json` + `AUDIT.md` (MIT).** Not the content, the *mechanism*: a machine-readable JSON authority carrying SHA-256 claim pins, `evidence_validity: "provisional"` and `product_disposition_global: "no_automatic_elevation"` as **defaults**, with the governing rule stated in the narrative itself — *"If this narrative disagrees with the JSON, the JSON wins."* A verdict that is not hash-backed cannot be stated.

This is a mechanical answer to the exact failure `85e2e1d` retracted 21 fabricated review verdicts for. Same fail-closed spirit as the `chmod 444` double-lock contract oracles, applied to *claims* rather than to *tests*.

**Secondary grafts, both MIT (§6.1):** Tonone's `Finding` dataclass — adds `recommendation`, `effort: S|M|L`, and `__post_init__` validation over field-kit's `{rule, file, line, snippet, message}`, and would unify the three separate severity notions currently in `SkillAuditor`, `GapAuditor`, and `idea_linter` rather than adding a fourth. And its **drift ratchet** (`test_known_severity_drift_still_exists`, `test_known_emoji_drift_still_exists`) — known violations pinned so new ones fail the build *and* the pinned list cannot be quietly deleted.

**Explicitly not worth taking:** jeremylongshore's T0–T4 certification tiers are planned and unimplemented upstream (§6.2) — a taxonomy, not a design. `/skill-doctor` is not present in this install; no claim is made about what it reports.

### 8.4 Built — `meta:plugin-review` (2026-08-25)

Layers 1 and 2 approved by the user; Layer 3 built alongside them; the eval arm deliberately
not built (see §8.5). Shipped as `plugins/meta/skills/plugin-review/`, wired as
`field-kit review <path>`.

Two corrections to §8.2/§8.3 found during the build:

- **`claude plugin validate <path> --strict` exists** and is better than wrapping the
  `plugin-validator` *agent*: deterministic, exit-1 on warnings, built for CI. The agent
  prose is kept as a reference doc, not as the mechanism.
- **`/skill-doctor` is gated off in this build** (`claude -p "/skill-doctor"` → `Unknown
  command`), so there is no code to cannibalize. Its spec, recovered from the binary's
  command table: *"Show which loaded skills are unused and costing context"* — per-skill
  listing cost, 7-day tokens/uses, never-invoked warnings, unused plugins; explicitly not a
  linter. The `usage` layer reconstructs that report from `~/.claude/projects/**/*.jsonl`.

**Defects the new tooling found immediately, both real, neither caught by `field-kit verify`:**

1. `plugins/forge/.claude-plugin/plugin.json` declared `"hooks": "./hooks.json"` against a
   file that has never existed in any commit — a runtime load failure. Fixed by removing the
   dangling key.
2. The marketplace manifest had no `description`, which `--strict` fails on. Fixed.

**field-kit has no license.** No `LICENSE`/`COPYING` at the repo root, no `license` key in
`marketplace.json`, and only 3 of 9 plugins declare one (`forge`, `rigor`, `vault`). Every
owned plugin therefore reports `CRITICAL: No license found` — a true finding, not a false
positive. field-kit publishes a marketplace it has not licensed. Choosing a license is the
owner's call and was left undecided.

**Validation.** The tool reproduces every Phase 1 hand-finding mechanically, in ~50–350 ms
per candidate with no model calls:

| Candidate | Verdict | Blocking finding |
|---|---|---|
| `second-brain-skills` | blocked | `CRITICAL` no license |
| `aio-advisor` | blocked | `HIGH` npm install in 6 executable sources |
| `private-journal-mcp` | blocked | `HIGH` npx from an unpinned remote ref; `MEDIUM` implements an MCP server |
| `cc-thinking-skills` | not blocked | `MEDIUM` only |
| `learning-opportunities` | **clean** | none |

The `learning-opportunities` result independently corroborates the §7 recommendation to adopt
it first, and `aio-advisor` correctly gets **no drift finding** — its embeddings are real, so
the "semantic search" claim is backed. The tool separates *claim true but expensive* from
*claim false*.

Three false positives surfaced by self-review and fixed before shipping: license now inherits
from ancestors up to the repo root rather than being demanded per sub-plugin; dependency
signals are severity-weighted by code-vs-prose (`meta:cannibalize` naming `npm install` as a
liability is not a call to it), with an exemption for signals like unpinned `npx` that are
actionable wherever they appear; and overlap detection excludes skills inside the target.

**Terminal proof:** `bash scripts/field-kit verify` → exit 0 (78 skills scanned, 78 clean);
`claude plugin validate . --strict` → exit 0; `claude plugin validate plugins/meta --strict`
→ exit 0. New skill costs ~40 tok always-on, ~1.8k on-invoke.

### 8.5 Open, not decided here

- Governance track: Layer 3 introduces no new runtime dependency (Layers 1–2 are wrappers over installed official tooling), which argues Mode 1. But standing up `evals/` with real ablation runs costs money per run and produces empirical verdicts — which is Gate 2 territory. Unresolved.
- Whether the reviewer gates the §7 grafts or ships after them.
- Whether Layer 3 lives in `meta` (alongside `cannibalize`, whose prose it would mechanize) or in `forge` (alongside the other binary gates).

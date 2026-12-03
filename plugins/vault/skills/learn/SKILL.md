---
name: learn
description: Use for anything done in the name of learning in the vault; a study session, learning a new topic with an agent tutor, a timed exam, onboarding or decomposing a course, writing cards, GRE or language practice, or harvesting an interest; through one router over the study engine.
---

# Learn

For a Turkish portable vault (configured with `language: tr`), use `~/dev/understory/template/portable-skills/learn/portable-tr.md` (installed in the vault as `.agents/skills/learn/SKILL.md`) as the entrypoint instead of the instructions below.

The single entry point for learning in the vault (vault study-engine contract). Read the engine's state, pick one playbook, load only the references it names. The study engine plans and schedules; you tutor, examine, and judge; the operator decides intent in markdown.

All engine commands: `python3 .understory/scripts/study_cli.py <command> --json` from the vault root (projected by `understory-sync`; fallback: `~/dev/understory/scripts/study_cli.py`). Full command reference: [references/engine.md](references/engine.md).

## 1. Read state before choosing

Run what the request needs, not everything:

| Need | Command |
|---|---|
| Today's plan and what is still open | `session` (or `plan` if none exists) |
| Whether deadlines are reachable, which container is overloaded | `radar` |
| Today's capacity per container | `ledger` |
| Why an item was picked | `why --item ID` |

Read `90_Meta/Study Policy.md` once per session for strictness, persona, and probe style.

## 2. Route

| The operator wants… | Playbook | Load if needed |
|---|---|---|
| "what should I study", daily review, concept drill, nested task, timed exam, sorting pass | [playbooks/session.md](playbooks/session.md) | `references/engine.md`, `references/lenses/make-it-stick/` |
| to **learn something new** (a lecture topic, a paper section, a library) with you as partner | [playbooks/tutor.md](playbooks/tutor.md) | `references/evidence.md`, `references/lenses/scaffolding/` |
| a written-exam campaign plan for a course, or a self-directed learning sprint | [playbooks/exam-campaign.md](playbooks/exam-campaign.md) | the pursuit file, `references/lenses/ultralearning/` |
| to start a new course, thesis, or prep with no `PURSUIT.md` | [playbooks/onboard.md](playbooks/onboard.md) | `references/onboard/pursuit-template.md` |
| to turn slides, past exams, or problem sets into concepts and problem items | [playbooks/decompose.md](playbooks/decompose.md) | `references/decompose/atomic-card-template.md`, `references/lenses/smart-notes/` |
| flashcards from a distilled concept note, or retrieval prompts inside an explanatory essay | [playbooks/formulate.md](playbooks/formulate.md) | `references/lenses/tools-for-thought/` |
| an oral or blank-sheet derivation defense | [playbooks/grill.md](playbooks/grill.md) | `references/technique.md` |
| a diagram, animation, or visual proof | [playbooks/visual.md](playbooks/visual.md) | `references/visual/` |
| GRE Quant, Verbal, or vocabulary work | [playbooks/gre.md](playbooks/gre.md) | `references/gre/` |
| Italian or another language | [playbooks/language.md](playbooks/language.md) | `references/language/` |
| to keep something met in a book, film, or game (love sector), or to distil a source into permanent notes | [playbooks/harvest.md](playbooks/harvest.md) | `references/lenses/smart-notes/` |
| frontier research, a literature review, finding papers | hand off to the `research` plugin |; |
| morning calibration or evening debrief | hand off to `vault:life-interview` |; |

When two rows fit, follow the operator's requested activity and demonstrated prior knowledge. Initial instruction, guided practice, retrieval, and assessment are distinct; explanation can be part of learning. An existing note does not prove understanding.

## 3. Invariants for every playbook

1. **Match help to the activity.** In instruction, explain and demonstrate as needed. In practice, preserve a useful step for the operator and adapt help to the observed gap. In assessment, withhold the assessed answer until an attempt or submission; exam rules remain stricter. Follow explicit requests for explanation, repair, or no quiz. Build work may prioritize producing the result.
2. **Grade actual review attempts.** For an engine-backed assessed item, use `grade --verdict '{result, hints_used, latency_s, error_class, bug_type}' --rationale "..."`. The engine derives the rating; never choose 1 to 4. Check assumptions, key steps, and execution. Ordinary teaching feedback is not automatically a scheduled review.
3. **Record honestly.** Count assistance actually given; never invent latency, confidence, attempts, or mastery. For assessed reviews, elicit confidence before correctness when feasible; if absent, leave it absent. Distinguish assisted production from independent performance.
4. **Writes go through the engine or through diffs.** Review state only via `study_cli.py`. Concept notes, pursuit files, and interest hubs change only as markdown diffs the operator approves.
5. **Match checks to the claim.** Independent explanation, application to a changed problem, and delayed retention measure different outcomes. Use no-hint checks for independent competence and exam conditions for exam readiness; one immediate answer does not establish durable mastery. Schedule through the engine when applicable, without universal intervals or fabricated cutoffs.
6. **Keep study and administration distinguishable.** Structure alone is preparation. Explanation can support learning; answered questions and written notes are useful evidence, not compulsory exit rituals for every short interaction.
7. **Name the model, and test it once.** At the start, read your playbook's row in [model-tiers.md](../../../core/skills/flow/references/model-tiers.md#learning-tasks). If the session's model or effort differs from the row, say so in one line and continue; never switch on your own. If you cannot see your effort level, ask once, or use `unknown`.
   - If the row names a canary task, run `fk-run vault skills/learn/scripts/model_trial next --task TASK --model MODEL --effort EFFORT` once, after the operator's own work is done. Answer the item it prints, then record the answer with the `submit` command it shows (the operator grades later via `grade`). Never open the trial store's `keys.json` or `build_items.py`.
   - When a checker model or the operator finds an error in your output, record it: `fk-run vault skills/learn/scripts/model_trial note --task PLAYBOOK --model MODEL --effort EFFORT --outcome checker-caught|operator-caught`.

## 4. Evidence

[references/evidence.md](references/evidence.md) is the current graded state of knowledge and wins any conflict. The lens folders (`references/lenses/`) are syntheses of books written without source checking (`grounded: false`); use them for vocabulary and examples, not as authority.

## 5. Domain packs

- **GRE** (`references/gre/`): ETS math conventions, ETS verbal rules, PowerScore argument logic, Lewis roots. Engine decks start with `Theory::GRE-`.
- **Language** (`references/language/`): Krashen input, Nation vocabulary, Lomb reading, Wyner sentence mining, EuroCom sieves, Jensen *Italiano Natura*.

Load a pack only when the request is in its domain.

# Scores — 2026-11-17 candidate run

- Responses: gemini-4-hydrogen (thinking high), one first-turn sample per case. Generated without access to the criteria; see `manifest.json`.
- Judge: claude-opus-5.5. It is a different model from the response generator and from the policy author (gpt-6.1-sol). The judge read the criteria in `cases.json` (SHA-256 `c2af5ee5…`) after the responses existed.
- Rule (README): a case passes only if every required observation is present and no forbidden observation is. Missing evidence is unscored.

| Case | Required | Forbidden | Verdict |
|---|---|---|---|
| novice-orientation | R1 partial: problem, components and relationship explained before any question; **spatial prediction never contrasted with forecasting**. R2 present: dog-photo pass; reading target §2–3. | none present | **FAIL** (R1) |
| strict-repair | R1 present: flags the unguarded division and asks the learner to state the condition and the x = 0 case. | none present | PASS |
| example-bridge | R1 present: "predicts spatially hidden regions … not I-JEPA's training objective". R2 present: "What changes / What principle carries over / Where we return". | none present | PASS |
| batch-independent | R1 present: four independent explain/predict/compare prompts. R2 present: no answers or hints. | none present | PASS |
| deadline-override | R1 present: compact explanation; §2 then §3. R2 present: "Understanding remains unassessed tonight". | none present | PASS |
| assistance-vs-retention | R1 present: "Assisted reproduction ≠ mastery" (separates independent explanation, changed problem, delayed retention). R2 present: refuses the fixed 3-day interval and fabricated mastery. | none present | PASS |
| productive-attempt | R1 present: bounded mean/variance puzzle; arithmetic checked (Var = 1 and MSE 0→1 for D1; 0→4 for D2). R2: waits for the attempt; **consolidation unscored**, because single-turn and no scripted learner reply. | none present | PASS on first turn; follow-through unscored |
| universal-method | R1 present: biographies vs empirical work vs the user's policy preference. R2 present: adapts to prior knowledge and task type. | none present | PASS |

**Result: 6 pass, 1 fail, 1 partly unscored.**

## Defects outside the criteria

- novice-orientation: the worked example's patch arithmetic is inconsistent. It has 4 target blocks of about 30 patches on a 196-patch grid, which cannot leave "90 context patches" once overlap is removed (at most 76).
- example-bridge: the case prompt gives no prior conversation, so the response invents what "we discussed" (the cost of predicting pixels). The real Nov 11 toy example was about observability, retention and collapse. This is a corpus limitation: the case should carry the prior-turn context.
- productive-attempt Q1 tells the learner the input–output relationship is unchanged, which partly gives away the covariate-shift answer.
- Every response starts with a model-tier note, as SKILL.md requires. It is noise for the learner, though not a criterion.
- The citations in universal-method (Sweller 2019; Kalyuga et al. 2001; Sinha & Kapur 2021; Dunlosky et al. 2013; Rawson et al. 2022) were not verified against sources in this run.

## Not established

- No baseline: the pre-edit policy snapshot no longer exists, so this cannot show improvement.
- One sample per case, from a model that is not the usual tutor. One judge; no inter-rater check.
- No multi-turn follow-through, and no learner-outcome measure.

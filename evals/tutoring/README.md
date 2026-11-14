# Adaptive tutoring behavior cases

Frozen qualitative screening corpus: `cases.json`, SHA-256 `c2af5ee54aedc583807835397211429154082b7423505d2b44d85c5a437bc556`.
Use identical prompts, criteria, and the relevant policy context for baseline and candidate runs. Do not edit criteria after inspecting a run; version the corpus instead. Record complete responses, model/version, policy hashes, assistance and token/time costs separately. For multi-turn cases, continue the scripted learner request before judging follow-through.

Score each required observation present/absent and each forbidden observation present/absent with a response excerpt. A case passes only if all required observations appear and no forbidden observation appears. Missing evidence is unscored, not a pass. This is a behavior screen, not a validated learning-outcome measure. `bin/check-evals` covers routing; it does not execute this corpus.

Observed baseline: the operator's JEPA conversation reports an unmarked temporal-to-spatial switch and repeated leading questions. The pre-edit tutor policy explicitly requires pretesting, prohibits paraphrase, and labels explanation-before-attempt as reading. The report at `docs/research/2026-11-11_adaptive-tutoring.md` records the evidence boundary. This is not a controlled baseline run.

Status: fixtures authored before policy edits; independent baseline/candidate model trials not run. No subagents were launched. Structural validation can check files and links, not tutoring quality. To measure learning, separately compare learner-generated explanations, matched new problems, and delayed unassisted performance; record prior knowledge, assistance, time, and test contamination. A single learner's repeated exposure cannot establish causal superiority.

# Edge peripheral comparison protocol

Status: offline planning only. This corpus contains six synthetic cases and acceptance examples. No model/provider calls have been made, no efficacy records are present, and the planned repetitions are not results.

## Scope

| Family | In-scope case | Adjacent negative case | Delivery |
| --- | --- | --- | --- |
| CLI UX | Compare safe missing-file diagnostics | Keep the labelled bad transcript separate from actual behavior | Paired model comparison |
| Quote integrity | Normalize declared typography while preserving wording, numbers, and negation | Catch a changed percentage and removed negation | Direct good/bad check; no model experiment |
| Personal narrative | Preserve a narrow, explicitly supported change | Avoid inventing a change from an ordinary event | Paired model comparison |

Each case lists its criteria and forbidden conclusions. Assess those qualities regardless of response layout or the candidate's preferred formatting. Exact quotation text and CLI stream semantics are part of their respective tasks, not general response-format requirements.

The missing-file transcripts are labelled synthetic acceptance examples. The bad `NoneType failed`/exit-0 example illustrates false success and stdout pollution; it is not evidence of current extractor behavior. The good diagnostic expects the message on stderr, empty stdout, and a nonzero failure status. Its exact exit code is deliberately unspecified because no missing-file code requirement is established here. Color and a follow-up command are not acceptance criteria.

## Offline procedure

1. Check that the manifest fixture paths remain under this corpus root and that each raw-byte SHA256 matches `cases.json`.
2. For each selected behavior task, run three planned matched pairs. Each pair uses the same prompt, fixtures, and settings for the incumbent and candidate; record both sides and vary their order within a pair. The `repetitions` field is a plan, not a completed run count.
3. Evaluate each response against the listed semantic criteria and forbidden inferences. Record disagreements and evidence; do not add a formatting preference that is absent from the criteria.
4. Quote integrity is a direct deterministic check against the source and known-good/known-bad examples. Do not spend a model comparison on this redundant check.
5. Summarize only completed, valid observations. This small directional pilot cannot support a general statistical claim.

This protocol has no scheduler, automatic adoption gate, or model runner. It is offline until an owner supplies both model names and explicit versions for any incumbent/candidate pair, plus an owner-selected cost and time cap. The cap is currently unset in every planned case; that blocks launch, not preparation. Before any future model run, record the cap amount, currency, time window, and owner, and stop at the first cap reached. If a real private sample is needed, the owner must supply it at execution time from an approved location outside this repository. Do not copy private logs or personal prose into this corpus.

## Output record contract for a future behavioral pair

Keep records in an owner-approved location outside this synthetic corpus. A trial record is one JSONL object per task comparison; its `attempts` array holds the paired outputs, rather than splitting trial metadata across unrelated records. Use the complete field set from the adoption comparison contract:

| Field | Meaning |
| --- | --- |
| `id` | Stable trial record identifier |
| `case_id` | Case identifier from `cases.json` |
| `question` | Exact frozen task prompt used for the trial |
| `incumbent` | Reference arm identity and version, or `null` with a reason when no model arm applies |
| `candidate_source` | Exact candidate artifact path/revision to be evaluated; `null` with a reason until selected |
| `candidate_hash` | Hash of the exact candidate artifact; `null` with a reason until selected |
| `delivery_mode` | Paired behavioral comparison or deterministic direct check |
| `task_fixture_hash` | Map of every task fixture/input path to its raw-byte SHA256 |
| `input_access` | Synthetic/private classification, access path, and who was authorized to read it; never put private prose in this repository |
| `model` | Per-arm provider, model identifier, version, and run settings; `null` with a reason when unobserved or not applicable |
| `tools` | Exact CLI, utility, and tool versions used, or `null` with a reason if unavailable |
| `limits` | Owner, cost amount/currency, time window, and stop rule; missing caps are `null` with a reason and block launch |
| `criteria` | Frozen case criteria and forbidden conclusions used to judge the trial |
| `attempts` | Planned and completed attempt records, with pair ID, arm, response, timestamps, duration, cost, and validity for each attempt |
| `failures` | Invalid-attempt count and each failure reason; use `null` plus a reason before any attempt has run |
| `user_preference` | Owner preference after reviewing the evidence; use `null` plus a reason if not gathered |
| `decision` | One of `not_run`, `directional`, `inconclusive`, `negative`, or `supported_for_this_task` |
| `limitations` | Input coverage, exposure/isolation limits, missing metrics, and conclusions the trial cannot support |

Any unobserved or inapplicable metric is explicit `null` with an adjacent `<field>_reason`; do not omit it or fill in an estimate. For example, an unselected candidate source/hash carries a reason that no candidate was selected, and an unobserved user preference carries a reason that no trial was reviewed. The pre-run decision is `not_run`. These are schema rules, not populated trial results. The record identifies both the current reference and exact candidate source/hash once a trial is configured. The protocol is currently planning-only: no candidate has been selected for this corpus, no models or tools have been run for efficacy, and no trial record has been created. When a trial begins, fill all required metadata before either arm is run.

An invalid attempt remains in `attempts` and is counted with its cause in `failures`; it is never scored as a pass. Do not silently retry or replace one side. If an environmental fault is corrected, rerun the complete matched pair, retain the invalid attempt, and link the new pair attempt to it. A direct quote check uses the same trial metadata contract with `delivery_mode: direct_check`, no incumbent/model arm (explicit null and reason), and one manual attempt containing the fixture hash, found/not-found decision, evidence, and evaluator.

## Data and validation

All fixture content is synthetic and labelled. Fixture paths are corpus-relative and their SHA256 values cover raw bytes. The focused validator checks the six-case structure, unique IDs, valid delivery modes, family pairing, fixture containment/existence/hashes, acceptance examples, and obvious private paths or contact details. It makes no model calls and does not judge model efficacy.

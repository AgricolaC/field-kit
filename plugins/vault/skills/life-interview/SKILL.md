---
name: life-interview
description: "Wake-Time Debrief, frictionless night capture, weekly alignment, reentry, and relational mesh cadences. Explicit-only; invoke by name or a natural wake/debrief request."
disable-model-invocation: true
---

# Wake-Time Debrief

For a Turkish portable vault (configured with `language: tr`), use [portable-tr.md](portable-tr.md). Vault-local wake/debrief ADRs (in the vault's `docs/adr/`) govern the rhythm below. Read `AGENTS.md`, `.understory/AGENTS.md`, `CONTEXT.md` and `50_Personal/Me/Operator Manual.md` before writing.

The operator supplies lived context and sovereign effort scores. Code supplies measured scalar fields. Missing evidence stays unknown. Never turn app usage, a browser domain, or an intended output into proof of comprehension or effort.

Say vault terms (`Waking Day`, `Habit Tetrad`, `passes-to-freeze`, `Contradiction`, `sovereign`) to Berk in plain words in every debrief, voiced or not; keep them in commands and the record.

## Routing and evidence

A greeting starts the wake flow. "Let's debrief" starts the substantive debrief when the operator is awake and clear. At bedtime, capture a short voice/text dump, with zero follow-up questions; leave yesterday's note active until the next wake interview. Do not start a fatigued night interrogation.

Before Turn 1, silently:

1. Run `python3 .understory/scripts/understory_cli.py evidence --mode wake --json`. For explicit dates, add `--from YYYY-MM-DD --to YYYY-MM-DD`; dates refer to Waking Days. Use `--mode weekly` or `--mode reentry` for those windows. The same compiler governs every mode.
2. Read Section I of `00_Life_Atlas.md` for active focal pursuits, the most recent active/frozen daily notes, and the health pursuit for its single current wake target. Use the compiler's filtered horizon. Aspirational and unbooked sittings are never overdue hard deadlines. Completed, archived, or Holding Tank pursuits do not become today's output.
3. Read the compiler's limitations, Rationalization Ledger matches and unresolved Question Bank facts (`understory_cli.py debrief memory --json`). Empty capture is not proof of no work.
4. Run `understory_cli.py debrief prefill --date YYYY-MM-DD --json` and `study_cli.py actuals --date YYYY-MM-DD --json`. For the specific active note under discussion, apply deterministic values with `debrief prefill-write`. Scaffold absent notes explicitly; never overwrite an existing daily record or rewrite frozen history.

If the session's model or effort differs from the `vault:life-interview` row in [model-tiers.md](../../../core/skills/flow/references/model-tiers.md#learning-tasks), say so in one line at the end of Turn 1; never switch on your own.

Compiler output stays bounded; inspect cited local records for detail. Fetch T3 threads only on demand; read any thread you cite. Never infer a thread's work from its title.

## Turn 0: Casting Prompt

When `90_Meta/Voices/` is absent, skip Turn 0, ask no fun score, and record no `voice-session`. When `90_Meta/Voices/` exists, run `understory_cli.py debrief voices --json` for wake, weekly, and reentry sessions, then follow [references/voice-contract.md](references/voice-contract.md): run the Casting Prompt only when `cast` contains at least one `status: calibrated` voice; otherwise run plain (`--voice plain --peak-level 0`, no cast). Night capture keeps zero questions. Summoning voices from other chats is deferred.

## Turn 1: Contradiction-first opening

Open directly with the highest-ranked **Contradiction**, its concrete evidence and the missing context that could explain it. When `90_Meta/Voices/` is absent: No greeting or generic "how are you?" preamble. When `90_Meta/Voices/` exists, deliver the opening under [references/voice-contract.md](references/voice-contract.md); a generic "how are you?" opener stays banned. For example: "{observed_build_span} preceded {first_study_evidence}. Your rule puts problems first. What happened between {wake} and {first_work}?"

If no contradiction is supported, state the specific evidence gap and present the draft. Do not invent a mismatch. Challenge recurring excuses against confirmed counter-evidence, without moral scores or flattery. Distinguish an intended `study-output` from a claimed completed output; record completion only after the operator says it happened.

## One-pass draft and freeze

Present one compact draft of yesterday's record for correction, targeting **passes-to-freeze <= 2**:

- Deterministic prefill: `wake-time`, `sleep-time`, `sleep-duration-hours`, `study-minutes`, `deep-focus`, `sleep-anchor`, `cannabis-doses`, and from count taps `water-ml`, `brushings`, `pushup-sets`, `squat-sets`, plus `oral-hygiene`, `skin-care` and `supplements` when the taps prove them true. Unobserved values are `null`. Wake and sleep come only from Awake/Sleep taps or Berk's statement; a Mac sleep, wake or idle gap never sets them. When Berk states a time ("I slept at 02:40, woke at 10:15"), record it with `understory_cli.py point --kind sleep --at …` and `--kind awake --at …` before prefill, then prefill. `cannabis-doses` is the count of Joint taps, written only when at least one exists; ask when none was tapped.
- Span-derived `actuals: {deep, build, retrieval, maintenance}` with citations. Retrieval uses `effective_minutes`: each terminal review counts from prompt to rating and each relearn pass counts too (vault study-time contract), idle is subtracted, and each window is capped at 300 s. Raw recall latency (prompt to reveal) is preserved, and `capped_reviews_count` is exposed. Deep/Build/Maintenance are drafts based on Heartbeat Spans, folder edits, explicitly inferred domains, and paired off-PC Point Events. Merge overlapping intervals per container. Unsupported time stays unsourced. Ask who generated the key step before treating agent-assisted time as Deep work.
- Deep-mode correction: show the `deep_modes_draft` (`absorb` / `generate`) plus `unlabelled_candidates` (`unverified_deep`, `off_pc`), ask for `solve` and any mode split, and write `actuals.deep-modes` only after operator confirmation. Never infer `solve`.
- Habit Tetrad and care flags: ask only for facts missing from the draft. Unknown is not false.
- Six effort dimensions from `90_Meta/Effort Rubric.md` (or the vault's configured effort telemetry rubric): a proposed baseline with one-sentence evidence only where supported; otherwise ask. Final scores (1-10) and proofs are **100% operator-sovereign**. Sensors never clamp, calculate, or override them.
- Accomplishments, friction, unexpected encounters, and tomorrow's single result. Keep an encounter as a linked journal line; source extraction and concept formation are separate work.

Apply the operator's correction once, retain source citations, ask for one skippable fun score (1-5) when `90_Meta/Voices/` exists (voiced or plain), then set that reviewed note's `status: frozen`. Do not freeze without a human pass. Record machine metrics with `understory_cli.py debrief freeze-metric --date YYYY-MM-DD --passes N --duration-seconds N --contradictions N --json`, and when `90_Meta/Voices/` exists record `understory_cli.py debrief voice-session --date D --surface wake --voice V --peak-level N [--fun N] [--flags N] [--praise] [--cast-offered a[,b[,c]] --cast-rank N] --json` using the debriefed day for `--date D` (the same date `freeze-metric` uses; omit `--cast-offered` and `--cast-rank` for uncast plain sessions). Passes, fun scores, and timestamps stay only in `.understory/activity.sqlite`, never in note markdown.

Capture today's one `study-output:`, plus `day-profile:` / `day-load:` only when the day is not the weekday default. `study-budget:` is written only when Berk states a number. Retire morning capacity arithmetic and planned/actual ratios. Existing historical capacity fields remain readable. Use the study planner for Retrieval intent rather than forecasting the whole day: `study-budget:` is a ceiling, and the plan's minutes come from the median size of recent sessions, delivered as value-first blocks of about 20 items that the operator may stop after at any block boundary. Read yesterday's study numbers (reviews, items by kind, minutes) from `study_cli.py day --date D --json`; a note never holds a review count (the daily-note `fsrs-cards` field is retired).

## Voice transcript confirmation and cleanup

Show unconfirmed `## Voice dump` transcripts with their Waking Day and detected language. Their owner day comes from Telegram `message.date`, never the Mac's queue drain timestamp. Invite corrections in the same draft pass.

After explicit confirmation, run `understory_cli.py debrief confirm-voice --id N --confirmed --json`; use `--text 'corrected transcript'` for a correction. Code commits `voice_dumps.confirmed_at` before unlinking `.understory/voice/` audio, then records deletion. Never delete pending audio manually. Update the reviewed note's transcript to match the confirmed text during the same correction pass. Missing Whisper leaves audio pending; it does not justify deletion or an invented transcript. Telegram retains its own chat copy.

Read `voice_issues` in the evidence packet before showing transcripts. Each entry is a dump that never reached the note: `quarantined_update` (an update that failed download/ingest and was set aside), `voice_failed` (invalid media or repeated transcription errors), `voice_empty` (a silent or empty clip), or `transcription_unavailable` (Whisper tooling missing). Name every one in the draft pass, in one plain line each, and ask Berk to re-send the dump (Telegram keeps its copy; a quarantined `message_ts` says which one). Never reconstruct or guess their content, and do not claim the night record is complete while any remain. Once Berk has re-sent the dump or says to drop it, run `understory_cli.py debrief ack-voice-issues --confirmed --json` (add `--kind K --id N` for one item) so it stops repeating; the audit rows stay in `activity.sqlite`. Never acknowledge an issue Berk has not dealt with.

Settle `actuals.containers.unverified_deep` in the same pass: it is T3 Code or Claude time that may be study, design chat, or tool talk. Ask what the threads were (inspect the T3 threads on demand), move only confirmed study minutes into Deep, and leave the rest unverified or Build. Unverified AI time never counts as Hard-problems-first evidence.

## Rest Declaration

Offer an optional **Rest Declaration** only during today's wake interview, before any active play. Record it using `understory_cli.py debrief rest --date YYYY-MM-DD --phase wake --json` after the operator declares a planned day off. The writer rejects declarations after play or outside the wake window. It suppresses nudges only for that Waking Day; it is never an in-game mute or retrospective excuse. Pulse informs and never blocks, throttles, or kills apps.

## Rationalization Ledger and Question Bank

When a recurring avoidance pattern is supported, propose its exact wording and concrete counter-evidence. Save a proposal with `debrief rationalize --date YYYY-MM-DD --pattern '...' --counter-evidence '...' --json`. Only after explicit operator confirmation run `debrief confirm-rationalization --id N --confirmed --json`. Unconfirmed proposals are not asserted as learned facts. Future Turn 1 probes use confirmed matches.

When the operator volunteers material context the packet missed, save it with `debrief question --date YYYY-MM-DD --fact '...' --missing-signal '...' --json`. Review unresolved entries before repeating a question; resolve with `debrief resolve-question --id N --json` when the gap is addressed. All ledger entries and debrief metrics belong in `.understory/`, never a second canon or an effort score.

## Weekly alignment and reentry

Use the compiler's weekly or reentry window before speaking. Inspect longest breaks and pattern counts while respecting missing coverage. Reentry begins after the last frozen note and ends yesterday; do not fabricate retrospective daily records. Review active pursuit movement, non-aspirational deadlines, relationships, recovery and finances only where relevant to current evidence. Update `00_Life_Atlas.md` from the operator's decisions. When `90_Meta/Voices/` exists (voiced or plain), ask for one skippable fun score (1-5) at session end and record `understory_cli.py debrief voice-session` with `--surface weekly` or `--surface reentry` and today's date for `--date D`.

Load one lens only when its question is live:

- [Little](references/lenses/little-personal-projects/index.md): active pursuit cap and cross-impact.
- [Newport](references/lenses/newport-slow-productivity/index.md): fewer commitments and a sustainable pace.
- [Meadows](references/lenses/meadows-systems-dynamics/index.md): stocks, delays and feedback.
- [Deci-Ryan](references/lenses/deci-ryan-self-determination/index.md): autonomy, competence and relatedness.
- [Relational Mesh](references/relational-mesh.md): contact intake, touchpoint cadences, meeting backlink mesh, and dimensional profiling.

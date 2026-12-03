---
name: life-interview
description: "When the user checks in on waking, debriefs at night, or runs a weekly alignment, reentry, or relational-mesh review in the vault."
---

# Wake-Time Debrief

For a Turkish portable vault (`language: tr`), use `~/dev/understory/template/portable-skills/life-interview/portable-tr.md` (installed in the vault as `.agents/skills/life-interview/SKILL.md`).
The vault's wake and debrief ADRs (in its `docs/adr/`) set the rhythm.
Before writing, read `AGENTS.md`, `.understory/AGENTS.md`, `CONTEXT.md`, and `50_Personal/Me/Operator Manual.md`.

Berk supplies lived context, sovereign breach calls, and Sunday Soul Audit prose. Code supplies measured fields. Missing evidence stays unknown. App usage, a browser domain, or an intended output never proves comprehension or a floor held.

When you speak to Berk, use plain words for vault terms: Waking Day, Habit Tetrad, passes-to-freeze, Contradiction, sovereign. Keep the exact terms in commands and records.

## Routing

- A greeting starts the wake flow.
- "Let's debrief" starts the full debrief when Berk is awake and clear.
- At bedtime, take a short voice or text dump. Ask no follow-up questions. Leave yesterday's note active until the next wake interview.

Before Turn 1, silently:

1. Run `python3 .understory/scripts/understory_cli.py evidence --mode wake --json`. For explicit dates, add `--from YYYY-MM-DD --to YYYY-MM-DD`. Dates are Waking Days. For weekly or reentry windows, use `--mode weekly` or `--mode reentry`. Every mode uses the same compiler.
2. Read Section I of `00_Life_Atlas.md`: the focal pursuits, the latest active or frozen daily notes, and the health pursuit's one current wake target. Use the compiler's filtered horizon. Aspirational and unbooked sittings are never hard deadlines. Completed, archived, and Holding Tank pursuits are not today's output.
3. Run `understory_cli.py debrief memory --json`. Read its limitations, Rationalization Ledger matches, and unresolved Question Bank facts. An empty capture is not proof of no work.
4. Run `understory_cli.py debrief prefill --date YYYY-MM-DD --json` and `study_cli.py actuals --date YYYY-MM-DD --json`. For the active note, apply the deterministic values with `debrief prefill-write`. Scaffold a missing note explicitly. Never overwrite an existing daily record or rewrite frozen history.

If the session's model or effort differs from the `vault:life-interview` row in [model-tiers.md](../../../core/skills/flow/references/model-tiers.md#learning-tasks), say so in one line at the end of Turn 1. Do not switch models or effort on your own.

Compiler output is bounded. Open the cited local records for detail. Fetch T3 threads only on demand, and read any thread you cite. Never infer a thread's work from its title.

## Turn 0: Casting prompt

If `90_Meta/Voices/` does not exist, skip Turn 0. Ask no fun score and record no `voice-session`.

If it exists, run `understory_cli.py debrief voices --json` for wake, weekly, and reentry sessions. Then follow [references/voice-contract.md](references/voice-contract.md):

- Run the Casting Prompt only when `cast` has at least one voice with `status: calibrated`.
- Otherwise run plain: `--voice plain --peak-level 0`, with no cast.

Night capture asks no questions. Do not summon voices from other chats.

## Turn 1: Contradiction-first opening

Open with the highest-ranked **Contradiction**: its concrete evidence and the missing context that could explain it. Skip any greeting or "how are you?" preamble, voiced or plain. When `90_Meta/Voices/` exists, also deliver the opening under [references/voice-contract.md](references/voice-contract.md). Example: "{observed_build_span} preceded {first_study_evidence}. Your rule puts problems first. What happened between {wake} and {first_work}?" The five Operator Manual rules rank 1–5; `CON_FOOD_NEAR_SLEEP` (food tapped within 3 h before a tapped Sleep, positive evidence only) may appear as the sixth contradiction.

If no contradiction has support, state the specific evidence gap and present the draft. Do not invent a mismatch.

Challenge recurring excuses against confirmed counter-evidence, with no moral scores and no flattery.

Treat an intended `study-output` as intended. Record it as completed only after Berk says it happened.

## One-pass draft and freeze

Show one draft of yesterday's record for correction. Aim for passes-to-freeze ≤ 2. The draft has these parts:

- **Prefill.** Deterministic fields: `wake-time`, `sleep-time`, `sleep-duration-hours`, `study-minutes`, `deep-focus`, `sleep-anchor`, `cannabis-doses`. From count taps: `water-ml`, `brushings`, `pushup-sets`, `squat-sets`. Add `oral-hygiene`, `skin-care`, and `supplements` only when taps prove them true. Unobserved values are `null`.
  - Wake and sleep come from Awake/Sleep taps, Berk's statement, or band `biometrics.sqlite` fallback (`body[day].band` in the evidence packet; taps own clock boundaries when present, and band `total_sleep_min` supplies measured `sleep-duration-hours`). A Mac sleep, wake, or idle gap never sets them.
  - When Berk states a time ("I slept at 02:40, woke at 10:15"), record it first with `understory_cli.py point --kind sleep --at …` and `--kind awake --at …`. Then prefill.
  - `cannabis-doses` counts Joint taps. Write it only when at least one exists. When none exists, ask.
- **Actuals.** Draft `actuals: {deep, build, retrieval, maintenance}` with citations. These are drafts built from Heartbeat Spans, folder edits, explicitly inferred domains, and paired off-PC Point Events. Merge overlapping intervals per container. Unsupported time stays unsourced.
  - Retrieval uses `effective_minutes`, per the vault's study-time contract. Each terminal review counts from prompt to rating. Each relearn pass counts too. Idle time is subtracted. Each window is capped at 300 s. Keep raw recall latency (prompt to reveal) and expose `capped_reviews_count`.
  - Before counting agent-assisted time as Deep work, ask who generated the key step.
- **Deep modes.** Show `deep_modes_draft` (`absorb` / `generate`) and `unlabelled_candidates` (`unverified_deep`, `off_pc`). Ask for `solve` and any split. Write `actuals.deep-modes` only after Berk confirms. Never infer `solve`.
- **Habit Tetrad and care flags.** Ask only for facts the draft lacks. Unknown is not false.
- **Chassis floors** follow `90_Meta/Chassis Floors.md`: objective, binary daily floors. Measured fields (Pulse, biometrics, FSRS, actuals) settle most of them. Propose each unsettled floor with one sentence of evidence, and ask only when the evidence does not settle it. Daily notes carry no 1–10 score and no six-axis effort block.
- **Soul dimensions** (Character Integrity, Relational Presence) are breach-only. Ask about a breach, never for a daily score. On Sunday, run the prose Soul Audit from the same note (2–3 sentences, no numbers) instead.
- **Strategic Agency** is event-only. Ask about it only when an external bureaucracy, legal, housing, or real-world friction blocker is open. Stay silent on pure study days.
- **Accomplishments, friction, encounters, and tomorrow's one result.** Keep each encounter as a linked journal line. Source extraction and concept formation are separate work.

Apply Berk's correction once and keep the source citations. When `90_Meta/Voices/` exists, ask for one skippable fun score (1-5). Then set the reviewed note to `status: frozen`. Never freeze without a human pass.

Record the machine metrics:

- `understory_cli.py debrief freeze-metric --date YYYY-MM-DD --passes N --duration-seconds N --contradictions N --json`
- When `90_Meta/Voices/` exists: `understory_cli.py debrief voice-session --date D --surface wake --voice V --peak-level N [--fun N] [--flags N] [--praise] [--cast-offered a[,b[,c]] --cast-rank N] --json`. Use the same debriefed day for `--date D` as `freeze-metric`. Omit `--cast-offered` and `--cast-rank` for plain sessions with no cast.

Passes, fun scores, and timestamps live only in `.understory/activity.sqlite`. Never write them into note markdown.

Study fields:

- Capture today's one `study-output:`. Add `day-profile:` or `day-load:` only when the day differs from the weekday default. Write `study-budget:` only when Berk states a number.
- Do not compute morning capacity or planned-versus-actual ratios. Historical capacity fields stay readable.
- For a Retrieval plan, use the study planner. Do not forecast the whole day. `study-budget:` is a ceiling. The plan's minutes come from the median size of recent sessions, in value-first blocks of about 20 items. Berk may stop after any block.
- Read yesterday's study numbers (reviews, items by kind, minutes) from `study_cli.py day --date D --json`. Never store a review count in a note.

## Voice transcripts and text notes

Show each unconfirmed `## Voice dump` transcript with its Waking Day and detected language. Take the owner day from Telegram `message.date`, never from the Mac's queue drain time. Invite corrections in the same pass. Read `text_notes` from the evidence packet alongside voice transcripts; typed notes need no confirmation step (there is no transcription to correct and no audio to delete).

Before showing transcripts, read `voice_issues` in the evidence packet. Each entry is a dump that never reached the note:

- `quarantined_update`: download or ingest failed, and the update was set aside.
- `voice_failed`: invalid media or repeated transcription errors.
- `voice_empty`: a silent or empty clip.
- `transcription_unavailable`: Whisper tooling is missing.

Name every entry in one plain line. Ask Berk to re-send the dump. Telegram keeps its copy, and a quarantined `message_ts` shows which one. Never reconstruct or guess its content. Do not call the night record complete while any remain.

After Berk explicitly confirms a transcript, run `understory_cli.py debrief confirm-voice --id N --confirmed --json`. For a correction, use `--text 'corrected transcript'`. The code commits `voice_dumps.confirmed_at`, unlinks the audio in `.understory/voice/`, then records the deletion. Never delete pending audio by hand. Update the note's transcript to match the confirmed text in the same pass.

Missing Whisper leaves the audio pending. That never justifies deleting audio or inventing a transcript.

Once Berk re-sends the dump or says to drop it, run `understory_cli.py debrief ack-voice-issues --confirmed --json`. Add `--kind K --id N` for one item. Audit rows stay in `activity.sqlite`. Never acknowledge an issue Berk has not dealt with.

Settle `actuals.containers.unverified_deep` in the same pass. It holds T3 Code or Claude time that may be study, design chat, or tool talk. Ask what the threads were, and inspect them on demand. Move only confirmed study minutes into Deep. Leave the rest unverified or Build. Unverified AI time never counts as hard-problems-first evidence.

## Rest declaration

Offer an optional Rest Declaration only during today's wake interview, before any active play. After Berk declares a planned day off, run `understory_cli.py debrief rest --date YYYY-MM-DD --phase wake --json`. The writer rejects declarations made after play or outside the wake window. A declaration suppresses nudges for that Waking Day only. It is not an in-game mute and not a retrospective excuse. Pulse informs. It never blocks, throttles, or kills apps.

## Rationalization Ledger and Question Bank

When a recurring avoidance pattern has support, propose its exact wording and concrete counter-evidence. Save it with `debrief rationalize --date YYYY-MM-DD --pattern '...' --counter-evidence '...' --json`.

Run `debrief confirm-rationalization --id N --confirmed --json` only after Berk explicitly confirms. Do not state unconfirmed proposals as learned facts. Turn 1 probes use confirmed matches only.

When Berk volunteers context the packet missed, save it with `debrief question --date YYYY-MM-DD --fact '...' --missing-signal '...' --json`. Review unresolved entries before you repeat a question. Resolve an entry with `debrief resolve-question --id N --json` once the gap is addressed. Ledger entries and metrics stay in `.understory/`. They are never a second canon or a daily score.

## Weekly alignment and reentry

Read the compiler's weekly or reentry window before speaking. Check the longest breaks and pattern counts, and respect missing coverage. Reentry starts after the last frozen note and ends yesterday. Never fabricate retrospective daily records.

Review pursuit movement, non-aspirational deadlines, relationships, recovery, and finances only where current evidence makes them relevant. Update `00_Life_Atlas.md` from Berk's decisions.

When `90_Meta/Voices/` exists, ask for one skippable fun score (1-5) at session end. Then run `understory_cli.py debrief voice-session` with `--surface weekly` or `--surface reentry`, using today's date for `--date D`.

Load one lens only when its question is live:

- [Little](references/lenses/little-personal-projects/index.md): active pursuit cap and cross-impact.
- [Newport](references/lenses/newport-slow-productivity/index.md): fewer commitments and a sustainable pace.
- [Meadows](references/lenses/meadows-systems-dynamics/index.md): stocks, delays and feedback.
- [Deci-Ryan](references/lenses/deci-ryan-self-determination/index.md): autonomy, competence and relatedness.
- [Relational Mesh](references/relational-mesh.md): contact intake, touchpoint cadences, meeting backlink mesh, and dimensional profiling.

---
name: media-transcript
description: Extract transcripts and summaries from video, podcasts, and local media into vault notes.
disable-model-invocation: true
---


# Media Transcript Extraction

> Turn any video, podcast, or recording into a citable Obsidian source-mirror note with block-level provenance. Captions first, GPU last, API never.

---

## 0. Intent-Gated Reference Index

| Task Scope | Reference Seam | Key Contents |
|---|---|---|
| Installing tooling, choosing a whisper model, estimating ASR wall-clock | [asr-setup.md](references/asr-setup.md) | Tier install commands, model size table, Apple Silicon notes, troubleshooting |
| Filling frontmatter, writing the summary, citing blocks, chaining to other skills | [note-format.md](references/note-format.md) | OKF field rules, block-ref grammar, summary structure, handoff to `vault:ingest-deep` |

---

## 1. The Ladder — Never Skip a Rung

Extraction climbs three tiers. **A tier only runs when every tier above it came up empty.**

| Tier | Mechanism | Cost | Speed |
|---|---|---|---|
| 1. Uploaded captions | `yt-dlp --write-subs` | free | instant |
| 2. Automatic captions | `yt-dlp --write-auto-subs` | free | instant |
| 3. Local ASR | `ffmpeg` + `whisper.cpp` | free, uses your GPU | minutes |

**Zero API spend is a hard invariant of this skill.** Never reach for a paid transcription
endpoint, and never suggest one as a shortcut. Tier 3 is already free and runs offline.

**Tier 3 is opt-in per run.** When tiers 1-2 miss, the script exits `3` and prints a
wall-clock estimate. Do not re-run with `--asr` on your own initiative for anything
over ~20 minutes of media — report the estimate and let the operator authorise the spend
of their battery and time.

---

## 2. Mandatory Workflow

```
1. Probe capability      -> know which rungs exist before promising anything
2. Extract               -> script writes the note, deterministically
3. Read the transcript   -> actually read it; do not summarise from the title
4. Fill judgment fields  -> description, tags, moc, related
5. Write the summary     -> every claim carries a block ref
```

### Step 1 — Probe before promising

Run from your project or vault directory (pass `--vault /path/to/vault` if invoking outside the vault):

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media-transcript/scripts/fetch_transcript.py" --probe
```

If a needed tier is MISSING, surface the exact `brew install` line the probe prints and
stop. **Never install tooling without asking.** See [asr-setup.md](references/asr-setup.md).

### Step 2 — Extract

```bash
# Captions only (tiers 1-2). Exits 3 if the source has none.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media-transcript/scripts/fetch_transcript.py" "<URL>" --json

# Authorise local ASR after the operator agrees to the wall-clock cost.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media-transcript/scripts/fetch_transcript.py" "<URL>" --asr --download-model

# Local file, explicit output, non-English source.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/media-transcript/scripts/fetch_transcript.py" ./talk.mp4 --asr --lang de
```

Useful flags: `--vault` (override auto-detection), `--folder` (default `Sources`),
`--out` (bypass the vault entirely), `--force` (overwrite), `--max-chars` / `--max-seconds`
(block granularity), `--model` (whisper weights), `--translated` (see below).

**Machine translations are refused by default.** YouTube offers ~160 caption languages per
video, but typically only one is the language actually spoken; the rest are machine
translations of the machine transcription. Asking for `--lang ja` on an English talk would
silently yield doubly-lossy text filed as a Japanese source. The script detects these and
exits `3` with the reason. `--translated` accepts them anyway and stamps the note's
provenance as lossy. Prefer transcribing the original and translating in the summary.

### Exit codes are the control flow

| Code | Meaning | Correct response |
|---|---|---|
| 0 | Note written | Proceed to step 3 |
| 2 | Usage error / note exists | Fix the invocation, or pass `--force` |
| 3 | No captions, or translation-only | Report the estimate, ask before `--asr` |
| 4 | Missing binary or model | Surface the install command, stop |
| 5 | Source unreadable, or fetch throttled | Report verbatim. If throttled, wait minutes and retry |

**Never paper over a non-zero exit by inventing transcript content.**

A throttled fetch (HTTP 429) is reported as exit 5, not exit 3, because the captions do
exist. Waiting is the fix. Reaching for `--asr` to route around throttling spends GPU
minutes reproducing text that was already available.

### Step 3 — Read what was extracted

Read the generated note before writing a single word about it. A transcript you have not
read is not a source you can summarise. Auto-captions mangle proper nouns, technical terms,
and numbers — correct them in your summary, but never silently edit the transcript body.
It is the provenance record.

### Steps 4-5 — Judgment fields and summary

The script deliberately leaves `description`, `tags`, `moc`, and `related` as `TODO`
markers. It does not guess, because a plausible-looking wrong `moc` silently corrupts the
vault graph. Fill them per [note-format.md](references/note-format.md), then replace the
`## Summary` TODO with real content where **every claim carries a block ref**:

```markdown
Consensus latency dominates throughput past five nodes [[Lab-2026_Consensus#^block-12|↗]].
```

---

## 3. Invariants

- **Zero API cost.** Tier 3 is local and free. No paid endpoint, ever, not even as an option.
- **Block refs or silence.** Every claim in the summary cites `^block-N`. Never invent an
  anchor — only cite anchors present in the note the script wrote.
- **Transcript body is immutable.** Correct mishearings in the summary, never in the record.
- **No implicit installs.** Probe, report, ask. The operator owns their machine.
- **No implicit ASR.** Exit 3 is a decision point, not an obstacle to route around.
- **Match the source language.** A German talk yields a German summary with real `ä ö ü ß`.
- **No laundered translations.** Never pass `--translated` to route around an exit 3 without
  saying so. Transcribe the original; translate in the summary.
- **Zero em-dashes** in generated notes, matching vault house style.

---

## 4. Chaining

| Next intent | Skill |
|---|---|
| Deep multi-turn sense-making, zettel extraction, backlink sync | `vault:ingest-deep` |
| Recorded meeting or call, action items and decisions | `vault:meeting-summary` |
| Batch of many recordings at once | `vault:knowledge-batch-ingest` |

The note this skill writes is a valid source-mirror input to all three. Hand off rather
than re-implementing their protocols here.

---

## 5. Verification

```bash
python3 -m unittest discover -s plugins/vault/skills/media-transcript/scripts/tests
```

66 tests cover timestamp parsing, auto-caption deduplication, block assembly, note
rendering, language selection, machine-translation rejection, transient-failure detection,
and CLI exit contracts. They run offline in milliseconds.

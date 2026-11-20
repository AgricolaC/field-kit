# Media Transcript Extraction

Turn any video, podcast, or local recording into a citable Obsidian source-mirror note with `^block-N` provenance. Captions first, local ASR last, paid API never.

Supporting references:
- Tooling install, whisper models, wall-clock estimates, troubleshooting: [`asr-setup.md`](asr-setup.md)
- Frontmatter judgment fields, block-ref grammar, summary structure: [`note-format.md`](note-format.md)

---

## 1. The 3-Tier Ladder — Never Skip a Rung

A tier runs only when every tier above it returned no transcript:

| Tier | Mechanism | Cost | Speed |
|---|---|---|---|
| 1. Uploaded captions | `yt-dlp --write-subs` | free | instant |
| 2. Automatic captions | `yt-dlp --write-auto-subs` | free | instant |
| 3. Local ASR | `ffmpeg` + `whisper.cpp` | free (local compute) | minutes |

- **Zero API spend:** Never call or suggest a paid transcription API.
- **Tier 3 is opt-in:** When tiers 1–2 miss, the script exits `3` and prints a wall-clock estimate. Do not pass `--asr` automatically for media longer than ~20 minutes; report the estimate and ask the operator first.

---

## 2. Workflow

Resolve the script relative to the plugin root (`${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py`) and pass `--vault "<vault_path>"` when running outside the vault directory.

### Step 1 — Probe Capability
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py" --probe
```
If a required binary is missing, report the install command printed by `--probe` and stop. Never install system tooling without asking. See [`asr-setup.md`](asr-setup.md).

### Step 2 — Extract Deterministically
```bash
# Captions only (tiers 1-2). Exits 3 if none exist.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py" "<URL>" --vault "<vault_path>" --json

# Opt-in local ASR after operator approves wall-clock cost.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py" "<URL>" --vault "<vault_path>" --asr --download-model

# Local file, non-English source.
python3 "${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/fetch_transcript.py" ./talk.mp4 --vault "<vault_path>" --asr --lang de
```
Flags: `--vault` (explicit vault root; defaults to upward auto-detection from cwd), `--folder` (default `Sources`), `--out` (bypass vault resolution), `--force` (overwrite), `--max-chars` / `--max-seconds` (block size), `--model` (whisper weights), `--translated` (opt-in override for machine-translated caption tracks, refused by default because they are doubly lossy).

### Exit Codes

| Code | Meaning | Response |
|---|---|---|
| `0` | Note written | Read the generated note and proceed to Step 3 |
| `2` | Usage error or note exists | Fix flags or pass `--force` |
| `3` | No captions or translation-only | Report wall-clock estimate; ask before `--asr` |
| `4` | Missing binary or model | Surface install command and stop |
| `5` | Source unreadable or HTTP 429 throttled | Report verbatim; wait and retry on throttling (do not substitute `--asr`) |

Never invent transcript content to paper over a non-zero exit.

### Step 3 — Read, Fill Judgment Fields & Summarize
1. Read the full generated transcript note before writing any summary.
2. Fill `description`, `tags`, `moc`, and `related` TODO placeholders per [`note-format.md`](note-format.md).
3. Replace `## Summary` with concise takeaways where **every factual claim cites an existing `^block-N` anchor**:
   ```markdown
   Consensus latency dominates throughput past five nodes [[Lab-2026_Consensus#^block-12|↗]].
   ```
4. Correct auto-caption mishearings only in the summary — never silently edit the transcript body.

---

## 3. Downstream Handoff (Inside `vault:ingest`)

The generated note is immediately valid input for:
- Deep multi-turn synthesis / Zettel extraction: [`workflow-details.md`](workflow-details.md)
- Meeting summary & action items: [`meeting-summary.md`](meeting-summary.md)
- Folder-level batch integration: [`batch-ingest.md`](batch-ingest.md)

## 4. Verification

```bash
python3 -m unittest discover -s "${CLAUDE_PLUGIN_ROOT}/skills/ingest/scripts/tests"
```

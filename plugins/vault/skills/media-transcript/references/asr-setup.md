# ASR Setup & Tooling

> Vendored reference for `media-transcript`. Install commands, model selection, wall-clock estimates, and failure triage.

---

## 1. Install Commands by Tier

Nothing here is installed implicitly. Run the probe, then surface the line the operator needs.

```bash
# Tiers 1-2 — captions. Small, pure-Python, covers ~1800 sites.
brew install yt-dlp

# Tier 3 — local ASR. Native binary, Metal-accelerated on Apple Silicon.
brew install ffmpeg whisper-cpp
```

**Why whisper.cpp and not `openai-whisper`:** the PyPI package drags in PyTorch, whose
support for very recent Python releases lags by months. whisper.cpp is a self-contained
C++ binary with no Python dependency at all, and it uses Metal on Apple Silicon out of
the box. It sidesteps the entire Python-version question.

**Binary naming:** whisper.cpp has shipped its CLI as `whisper-cli`, `whisper-cpp`, and
`whisper` across releases. The script probes all three, so either Homebrew vintage works.

---

## 2. Model Selection

Weights are fetched once to `~/.cache/whisper-cpp/` and reused forever. Pass
`--download-model` to authorise the one-time fetch.

| Model | Size | Relative speed | Use when |
|---|---|---|---|
| `tiny.en` | ~75 MB | fastest | Rough keyword pass, clean single-speaker audio |
| `base.en` | ~150 MB | fast | **Default.** Clear speech, podcasts, conference talks |
| `small.en` | ~500 MB | moderate | Accents, crosstalk, technical vocabulary |
| `medium.en` | ~1.5 GB | slow | Difficult audio worth the wait |
| `large-v3` | ~3 GB | slowest | Multilingual, or accuracy matters more than an hour |

Drop the `.en` suffix for non-English audio — the English-only models are more accurate on
English and useless on everything else. Pair a multilingual model with `--lang de`.

---

## 3. Wall-Clock Estimates

On Apple Silicon with Metal, `base.en` runs at roughly 12-15x realtime.

| Media length | `base.en` | `small.en` | `large-v3` |
|---|---|---|---|
| 10 min | ~45 s | ~2 min | ~6 min |
| 1 hour | ~4 min | ~12 min | ~35 min |
| 3 hours | ~12 min | ~35 min | ~1.7 h |

The script's own estimate is deliberately pessimistic. Overestimating costs a shrug;
underestimating costs trust.

**Report the estimate before spending it.** Above roughly 20 minutes of media, ask first.

---

## 4. Language Handling

An explicit `--lang` is a constraint, not a hint. If the requested track does not exist,
the run fails rather than substituting another language — a note claiming to be a German
transcript while holding English captions is worse than no note.

Without `--lang`, resolution order is: the source's own declared language, then English,
then whatever track exists. Matching is prefix-based, so `en` selects `en-US` and `en-orig`.

## 4.1 Machine Translations Are Not Transcripts

A real video observed during development advertised **157 automatic caption languages**.
Exactly one of them (plus its `-orig` alias) was the language actually spoken. The other
155 were machine translations of the machine transcription, distinguishable by a `tlang=`
parameter on the caption URL.

The script filters those out by default. Requesting one exits `3` and says so. `--translated`
overrides, and the resulting note's provenance line declares the text doubly lossy so nobody
downstream quotes it as if the speaker said those words.

**The better path is almost always** to transcribe the original language and translate in
the summary, where a human or a capable model does the translating instead of YouTube.

---

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Exit 3 on a video that visibly has captions | Track is a `live_chat` pseudo-track, or region-locked | Try `--lang` with the exact code from `yt-dlp --list-subs` |
| Exit 5, `yt-dlp could not read the source` | Age gate, private video, or a stale yt-dlp | `brew upgrade yt-dlp` first — extractors break often |
| Exit 5, `fetch was throttled` (HTTP 429) | Too many requests in quick succession | Wait several minutes. The captions exist; do not substitute `--asr` |
| Transcript reads as tripled scrolling text | Upstream dedupe regression | Covered by `test_deduplicates_scrolling_auto_captions` — run the suite |
| ASR output is empty | Audio track failed to convert | Check the WAV is 16 kHz mono PCM |
| Model download stalls | Hugging Face rate limit | Retry; partial files are cleaned up automatically |

**Keep yt-dlp current.** Site extractors break whenever platforms change their players.
A stale yt-dlp is the single most common cause of a tier 1-2 failure that should have worked.

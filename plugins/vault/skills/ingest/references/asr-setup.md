# ASR Setup & Tooling

Install guidance, model selection, wall-clock estimates, and failure triage for `fetch_transcript.py`.

---

## 1. Dependencies by Tier

Nothing is installed implicitly. Run `fetch_transcript.py --probe`, then surface the install command for the operator's platform (e.g. Homebrew on macOS, system package manager on Linux):

```bash
# Tiers 1-2 — captions (pure-Python CLI covering ~1800 sites)
brew install yt-dlp          # or: pipx install yt-dlp / apt install yt-dlp

# Tier 3 — local ASR (native C++ binary, GPU-accelerated where supported)
brew install ffmpeg whisper-cpp
```

- **Why `whisper.cpp`:** Self-contained native binary with no PyTorch/Python version lag; uses Metal on Apple Silicon and CPU/GPU backends elsewhere.
- **Binary names:** `fetch_transcript.py` probes `whisper-cli`, `whisper-cpp`, and `whisper`.

---

## 2. Model Selection

Weights are cached once in `~/.cache/whisper-cpp/` when `--download-model` is passed.

| Model | Size | Relative speed | Use when |
|---|---|---|---|
| `tiny.en` | ~75 MB | fastest | Rough keyword pass, clean single-speaker audio |
| `base.en` | ~150 MB | fast | **Default.** Clear speech, podcasts, conference talks |
| `small.en` | ~500 MB | moderate | Accents, crosstalk, technical vocabulary |
| `medium.en` | ~1.5 GB | slow | Difficult audio |
| `large-v3` | ~3 GB | slowest | Multilingual or maximum accuracy |

Drop `.en` for non-English audio and pair with `--lang <code>` (e.g. `--model small --lang de`).

---

## 3. Wall-Clock Estimates

Reference throughput for `base.en` with hardware acceleration (~12–15x realtime; slower on CPU-only hosts):

| Media length | `base.en` | `small.en` | `large-v3` |
|---|---|---|---|
| 10 min | ~45 s | ~2 min | ~6 min |
| 1 hour | ~4 min | ~12 min | ~35 min |
| 3 hours | ~12 min | ~35 min | ~1.7 h |

Report the script's pessimistic estimate and ask before running `--asr` on media over ~20 minutes.

---

## 4. Language & Machine-Translation Policy

- An explicit `--lang` is a hard constraint: if missing, the script fails rather than substituting another language.
- Without `--lang`, resolution order is: source declared language -> English -> first non-translated track.
- **Machine-translated captions are refused by default** (exits `3`): they are doubly lossy translations of auto-captions. Pass `--translated` only with explicit operator awareness, or prefer transcribing the original language and translating in the summary.

---

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Exit 3 on video with visible captions | `live_chat` pseudo-track or region lock | Check `yt-dlp --list-subs` and pass exact `--lang` |
| Exit 5 (`could not read the source`) | Age gate, private video, or stale `yt-dlp` | Upgrade `yt-dlp` first |
| Exit 5 (`fetch was throttled`, HTTP 429) | Rate limit | Wait several minutes and retry; do not switch to `--asr` |
| Empty ASR output | Audio conversion failed | Verify 16 kHz mono PCM WAV conversion via `ffmpeg` |
| Model download stalls | Mirror rate limit | Re-run; partial files are cleaned up automatically |

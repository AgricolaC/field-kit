#!/usr/bin/env python3
"""
fetch_transcript.py —— Deterministic transcript extraction ladder for web video and local media.

Three tiers, cheapest first. A tier only runs when every tier above it came up empty:

  1. uploaded captions   (yt-dlp)              free, instant, human-authored
  2. automatic captions  (yt-dlp)              free, instant, machine-authored
  3. local ASR           (ffmpeg + whisper.cpp) free, minutes, opt-in via --asr

Tier 3 is never entered implicitly. When tiers 1-2 miss, the run exits NO_CAPTIONS(3)
and reports the wall-clock estimate so the caller can decide to spend it.

Extraction is deterministic and lives here. Judgment (topics, moc, related, description)
belongs to the agent reading SKILL.md, and is emitted as explicit TODO placeholders.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_NO_CAPTIONS = 3
EXIT_MISSING_DEP = 4
EXIT_SOURCE_FAILED = 5

TIER_UPLOADED = "uploaded_captions"
TIER_AUTOMATIC = "automatic_captions"
TIER_ASR = "local_asr"

DEFAULT_FOLDER = "Sources"
DEFAULT_MODEL = "base.en"
MODEL_BASE_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main"

# whisper.cpp renamed its binary across releases; accept every name it has shipped under.
WHISPER_BINARIES = ("whisper-cli", "whisper-cpp", "whisper")

# Realtime factor for whisper.cpp on Apple Silicon, base-class model, Metal enabled.
# Deliberately pessimistic: an overestimate costs a shrug, an underestimate costs trust.
ASR_REALTIME_FACTOR = 0.08


# --------------------------------------------------------------------------------------
# Data model
# --------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Segment:
    """One caption cue: a start offset in seconds and a single line of text."""
    start: float
    text: str


@dataclass(frozen=True)
class Block:
    """A paragraph-sized run of segments carrying one stable `^block-N` anchor."""
    index: int
    start: float
    text: str

    @property
    def anchor(self) -> str:
        return f"^block-{self.index}"


@dataclass
class SourceMeta:
    """Everything known about the source before a single caption is parsed."""
    title: str
    url: str
    uploader: str = ""
    duration: float = 0.0
    upload_date: str = ""
    video_id: str = ""
    language: str = ""
    is_local: bool = False

    @property
    def year(self) -> str:
        if len(self.upload_date) >= 4 and self.upload_date[:4].isdigit():
            return self.upload_date[:4]
        return str(datetime.now().year)

    @property
    def iso_timestamp(self) -> str:
        raw = self.upload_date
        if len(raw) == 8 and raw.isdigit():
            return f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]}T00:00:00"
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT00:00:00")


@dataclass
class Extraction:
    """The result of walking the ladder: what came back, and which rung produced it."""
    tier: str
    language: str
    segments: List[Segment] = field(default_factory=list)
    translated: bool = False


# --------------------------------------------------------------------------------------
# Shell helpers
# --------------------------------------------------------------------------------------

def which(name: str) -> Optional[str]:
    return shutil.which(name)


def find_whisper() -> Optional[str]:
    for candidate in WHISPER_BINARIES:
        found = which(candidate)
        if found:
            return found
    return None


def find_mlx_whisper() -> bool:
    return importlib.util.find_spec("mlx_whisper") is not None


def _mlx_model_repo(model: str) -> str:
    if "/" in model:
        return model
    return f"mlx-community/whisper-{model}-mlx"


def run(cmd: Sequence[str], timeout: int = 900) -> Tuple[int, str, str]:
    """Run a command to completion. Never raises on non-zero; the caller decides."""
    proc = subprocess.run(
        list(cmd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


# --------------------------------------------------------------------------------------
# Tier 0 — capability probe
# --------------------------------------------------------------------------------------

def probe() -> Dict[str, Any]:
    """Report which rungs of the ladder are currently climbable."""
    yt_dlp = which("yt-dlp")
    ffmpeg = which("ffmpeg")
    whisper = find_whisper()
    mlx_whisper = find_mlx_whisper()
    return {
        "yt_dlp": yt_dlp,
        "ffmpeg": ffmpeg,
        "whisper": whisper,
        "mlx_whisper": mlx_whisper,
        "tiers": {
            TIER_UPLOADED: bool(yt_dlp),
            TIER_AUTOMATIC: bool(yt_dlp),
            TIER_ASR: bool(ffmpeg and (whisper or mlx_whisper)),
        },
    }


def format_probe(result: Dict[str, Any]) -> str:
    asr_note = "ffmpeg + mlx-whisper" if result.get("mlx_whisper") and not result.get("whisper") else "ffmpeg + whisper.cpp"
    rows = [
        ("1. uploaded captions", TIER_UPLOADED, "yt-dlp", "brew install yt-dlp"),
        ("2. automatic captions", TIER_AUTOMATIC, "yt-dlp", "brew install yt-dlp"),
        ("3. local ASR", TIER_ASR, asr_note, "brew install ffmpeg whisper-cpp"),
    ]
    lines = ["Transcript ladder capability probe:", ""]
    for label, tier, needs, install in rows:
        ok = result["tiers"][tier]
        mark = "READY  " if ok else "MISSING"
        lines.append(f"  [{mark}] {label:<24} needs {needs}")
        if not ok:
            lines.append(f"            install with: {install}")
    lines.append("")
    lines.append("Nothing is installed implicitly. Tier 3 additionally requires --asr per run.")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# Source resolution
# --------------------------------------------------------------------------------------

def is_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def probe_remote_meta(url: str) -> Tuple[SourceMeta, Dict[str, Any]]:
    """Ask yt-dlp what this URL is, without downloading a byte of media."""
    code, out, err = run(["yt-dlp", "-J", "--no-warnings", "--skip-download", url], timeout=120)
    if code != 0:
        raise SourceError(f"yt-dlp could not read the source.\n{err.strip()}")
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise SourceError(f"yt-dlp returned unparseable JSON: {exc}")

    # Playlists resolve to an entries list; transcribe the first entry only.
    if data.get("_type") == "playlist" and data.get("entries"):
        data = data["entries"][0]

    return SourceMeta(
        title=data.get("title") or "Untitled",
        url=data.get("webpage_url") or url,
        uploader=data.get("uploader") or data.get("channel") or "",
        duration=float(data.get("duration") or 0.0),
        upload_date=data.get("upload_date") or "",
        video_id=data.get("id") or "",
        language=data.get("language") or "",
    ), data


def probe_local_meta(path: Path) -> SourceMeta:
    if not path.exists():
        raise SourceError(f"Local media file not found: {path}")
    duration = 0.0
    if which("ffprobe"):
        code, out, _ = run([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ], timeout=60)
        if code == 0 and out.strip():
            try:
                duration = float(out.strip())
            except ValueError:
                duration = 0.0
    return SourceMeta(
        title=path.stem,
        url=path.name,
        duration=duration,
        is_local=True,
    )


class SourceError(RuntimeError):
    """The source could not be read at all — distinct from having no captions."""


# --------------------------------------------------------------------------------------
# Tiers 1 & 2 — captions
# --------------------------------------------------------------------------------------

def pick_language(available: Sequence[str], requested: Optional[str], source_lang: str) -> Optional[str]:
    """
    Resolve a caption track. An explicit --lang wins; then the video's own declared
    language; then English; then whatever exists. Matching is prefix-based so that
    `en` selects `en-US` and `en-orig` alike.
    """
    if not available:
        return None

    def prefix_match(want: str) -> Optional[str]:
        want = want.lower()
        exact = [c for c in available if c.lower() == want]
        if exact:
            return exact[0]
        partial = [c for c in available if c.lower().startswith(want)]
        return partial[0] if partial else None

    # An explicit request is a constraint, not a hint. Handing back English captions
    # for `--lang de` would produce a note that silently misrepresents its own source.
    if requested:
        return prefix_match(requested)

    for candidate in (source_lang, "en"):
        if candidate:
            hit = prefix_match(candidate)
            if hit:
                return hit
    return available[0]


# Failures that mean "ask again later", as opposed to "this track does not exist".
# Recommending a 20-minute ASR run because YouTube throttled a request is bad advice.
TRANSIENT_MARKERS = (
    "429", "too many requests", "503", "502", "504",
    "temporary failure", "timed out", "connection reset",
    "remote end closed", "service unavailable",
)


def is_transient_failure(stderr: str) -> bool:
    lowered = stderr.lower()
    return any(marker in lowered for marker in TRANSIENT_MARKERS)


def download_captions(
    url: str,
    lang: str,
    automatic: bool,
    workdir: Path,
) -> Tuple[Optional[Path], bool]:
    """
    Pull one caption track as WebVTT.

    Returns (file, transient). `transient` distinguishes a throttled or flaky fetch from
    a track that genuinely is not published, so the caller can advise "retry" rather than
    "spend minutes of GPU time".
    """
    flag = "--write-auto-subs" if automatic else "--write-subs"
    cmd = [
        "yt-dlp", "--skip-download", flag,
        "--sub-langs", lang,
        "--sub-format", "vtt",
        "--no-warnings",
        "-o", "%(id)s.%(ext)s",
        "-P", str(workdir),
        url,
    ]
    code, _, err = run(cmd, timeout=300)
    transient = False
    if code != 0:
        detail = err.strip().splitlines()[-1] if err.strip() else "no detail"
        log(f"  caption fetch returned {code}: {detail}")
        transient = is_transient_failure(err)
    hits = sorted(workdir.glob("*.vtt"))
    return (hits[0] if hits else None), transient


def strip_vtt_markup(line: str) -> str:
    """Remove inline karaoke timing tags and cue styling that YouTube embeds in auto-captions."""
    line = re.sub(r"<\d{2}:\d{2}:\d{2}\.\d{3}>", "", line)
    line = re.sub(r"</?c[^>]*>", "", line)
    line = re.sub(r"</?[iub]>", "", line)
    line = re.sub(r"\{\\[^}]*\}", "", line)
    return unicodedata.normalize("NFC", line).strip()


def parse_timestamp(value: str) -> float:
    """Parse `HH:MM:SS.mmm` or `MM:SS.mmm` (VTT) and `HH:MM:SS,mmm` (SRT) into seconds."""
    value = value.strip().replace(",", ".")
    parts = value.split(":")
    if len(parts) == 3:
        hours, minutes, seconds = parts
    elif len(parts) == 2:
        hours, minutes, seconds = "0", parts[0], parts[1]
    else:
        raise ValueError(f"Unrecognised timestamp: {value!r}")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


CUE_TIMING = re.compile(
    r"(?P<start>\d{1,2}:\d{2}(?::\d{2})?[.,]\d{1,3})\s*-->\s*(?P<end>\d{1,2}:\d{2}(?::\d{2})?[.,]\d{1,3})"
)


def parse_vtt(content: str) -> List[Segment]:
    """
    Parse WebVTT/SRT into deduplicated segments.

    YouTube's automatic captions scroll: each cue repeats the tail of the previous cue
    so the on-screen text appears to roll. Emitting that verbatim triples the transcript
    and wrecks summarisation, so a line is dropped when it merely repeats the line
    already emitted.
    """
    segments: List[Segment] = []
    last_emitted = ""
    current_start: Optional[float] = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.upper().startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if line.startswith("NOTE") or line.startswith("STYLE"):
            continue

        timing = CUE_TIMING.search(line)
        if timing:
            try:
                current_start = parse_timestamp(timing.group("start"))
            except ValueError:
                current_start = None
            continue

        # A bare integer on its own line is an SRT cue index, not dialogue.
        if line.isdigit():
            continue
        if current_start is None:
            continue

        text = strip_vtt_markup(line)
        if not text or text == last_emitted:
            continue

        segments.append(Segment(start=current_start, text=text))
        last_emitted = text

    return segments


# --------------------------------------------------------------------------------------
# Tier 3 — local ASR
# --------------------------------------------------------------------------------------

def resolve_model(model: str, allow_download: bool) -> Path:
    """Locate the ggml weights, fetching them once into a stable cache when permitted."""
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "whisper-cpp"
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"ggml-{model}.bin"
    if target.exists():
        return target
    if not allow_download:
        raise MissingDependency(
            f"Whisper model '{model}' is not cached at {target}.\n"
            f"Re-run with --download-model to fetch it once (~150MB for base.en)."
        )
    if not which("curl"):
        raise MissingDependency("curl is required to download the whisper model.")
    log(f"  downloading ggml-{model}.bin (one time, cached at {cache})...")
    code, _, err = run(
        ["curl", "-fL", "--progress-bar", "-o", str(target), f"{MODEL_BASE_URL}/ggml-{model}.bin"],
        timeout=1800,
    )
    if code != 0:
        target.unlink(missing_ok=True)
        raise MissingDependency(f"Model download failed: {err.strip()}")
    return target


class MissingDependency(RuntimeError):
    """A required binary or model is absent; the message names the install command."""


def extract_audio(source: str, is_local: bool, workdir: Path) -> Path:
    """Produce the 16kHz mono PCM WAV that whisper.cpp requires."""
    if not which("ffmpeg"):
        raise MissingDependency("ffmpeg is required for ASR. Install with: brew install ffmpeg")

    media = source
    if not is_local:
        if not which("yt-dlp"):
            raise MissingDependency("yt-dlp is required to download audio. Install with: brew install yt-dlp")
        log("  downloading audio stream...")
        code, _, err = run([
            "yt-dlp", "-f", "bestaudio/best", "--no-warnings",
            "-o", str(workdir / "audio.%(ext)s"), source,
        ], timeout=1800)
        if code != 0:
            raise SourceError(f"Audio download failed: {err.strip()}")
        downloaded = [p for p in sorted(workdir.iterdir()) if p.stem == "audio"]
        if not downloaded:
            raise SourceError("Audio download produced no file.")
        media = str(downloaded[0])

    wav = workdir / "audio16k.wav"
    log("  converting to 16kHz mono...")
    code, _, err = run([
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-i", media,
        "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", "-f", "wav", str(wav),
    ], timeout=1800)
    if code != 0 or not wav.exists():
        raise SourceError(f"ffmpeg conversion failed: {err.strip()}")
    return wav


def transcribe(
    wav: Path,
    model_path: Optional[Path],
    language: str,
    workdir: Path,
    model_name: str = DEFAULT_MODEL,
    allow_download: bool = False,
) -> List[Segment]:
    binary = find_whisper()
    if binary and model_path is not None:
        prefix = workdir / "asr"
        cmd = [
            binary, "-m", str(model_path), "-f", str(wav),
            "-ovtt", "-of", str(prefix), "-np",
        ]
        if language and language != "auto":
            cmd.extend(["-l", language.split("-")[0]])

        log("  running local ASR (this is the slow rung)...")
        code, _, err = run(cmd, timeout=7200)
        vtt = Path(f"{prefix}.vtt")
        if code != 0 or not vtt.exists():
            raise SourceError(f"whisper.cpp failed: {err.strip()}")
        return parse_vtt(vtt.read_text(encoding="utf-8"))

    if find_mlx_whisper():
        import mlx_whisper
        repo = _mlx_model_repo(model_name)
        lang_arg = None if not language or language == "auto" else language.split("-")[0]
        prev_offline = os.environ.get("HF_HUB_OFFLINE")
        if not allow_download:
            os.environ["HF_HUB_OFFLINE"] = "1"
        try:
            log("  running local ASR via mlx-whisper (Apple Silicon GPU)...")
            decode_opts = {"language": lang_arg} if lang_arg else {}
            res = mlx_whisper.transcribe(str(wav), path_or_hf_repo=repo, **decode_opts)
        except Exception as exc:
            if not allow_download:
                raise MissingDependency(
                    f"MLX Whisper model '{repo}' is not cached locally ({exc}).\n"
                    "Re-run with --download-model to fetch it once."
                ) from exc
            raise SourceError(f"mlx-whisper failed: {exc}") from exc
        finally:
            if not allow_download:
                if prev_offline is None:
                    os.environ.pop("HF_HUB_OFFLINE", None)
                else:
                    os.environ["HF_HUB_OFFLINE"] = prev_offline

        segments: List[Segment] = []
        for seg in (res or {}).get("segments", []):
            text = str(seg.get("text", "")).strip()
            if text:
                segments.append(Segment(start=float(seg.get("start", 0.0)), text=text))
        return segments

    raise MissingDependency(
        "whisper.cpp or mlx-whisper is required for ASR. Install with: brew install whisper-cpp"
    )


# --------------------------------------------------------------------------------------
# Block assembly & note rendering
# --------------------------------------------------------------------------------------

def format_hms(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def build_blocks(segments: Sequence[Segment], max_chars: int = 500, max_seconds: float = 45.0) -> List[Block]:
    """
    Group segments into paragraph-sized blocks, each carrying one citable anchor.

    Caption cues are far too granular to cite individually — a one-hour video yields
    thousands. Blocks are the unit `ingest-deep` and `meeting-summary` quote against,
    so they must be stable, readable, and roughly paragraph-shaped.
    """
    if not segments:
        return []

    blocks: List[Block] = []
    buffer: List[str] = []
    block_start = segments[0].start
    index = 1

    def flush(start: float) -> None:
        nonlocal buffer, index
        if not buffer:
            return
        blocks.append(Block(index=index, start=start, text=" ".join(buffer).strip()))
        index += 1
        buffer = []

    for segment in segments:
        pending = len(" ".join(buffer)) + len(segment.text) + 1
        elapsed = segment.start - block_start
        if buffer and (pending > max_chars or elapsed > max_seconds):
            flush(block_start)
            block_start = segment.start
        buffer.append(segment.text)

    flush(block_start)
    return blocks


def slugify(value: str, max_length: int = 60) -> str:
    """Filesystem- and wikilink-safe slug preserving readable word boundaries."""
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^\w\s-]", "", value, flags=re.UNICODE)
    value = re.sub(r"[\s_]+", "-", value.strip())
    value = re.sub(r"-{2,}", "-", value).strip("-")
    if len(value) > max_length:
        value = value[:max_length].rsplit("-", 1)[0] or value[:max_length]
    return value


def build_note_title(meta: SourceMeta) -> str:
    """`Channel-Year_Title-Slug`, matching the vault's existing source-mirror convention."""
    author = slugify(meta.uploader.split(",")[0], max_length=28) if meta.uploader else "Media"
    return f"{author}-{meta.year}_{slugify(meta.title)}"


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_note(meta: SourceMeta, extraction: Extraction, blocks: Sequence[Block], note_title: str) -> str:
    """
    Emit an OKF source-mirror note.

    Fields requiring judgment (description, tags, moc, related) are left as explicit
    TODO markers rather than guessed. A plausible-looking wrong `moc` silently corrupts
    the graph; a TODO does not.
    """
    provenance = {
        TIER_UPLOADED: "human-authored captions published with the source",
        TIER_AUTOMATIC: "platform automatic speech recognition",
        TIER_ASR: "local whisper.cpp transcription",
    }[extraction.tier]
    if extraction.translated:
        provenance += ", then machine-translated (quote with caution: doubly lossy)"

    lines = [
        "---",
        f"title: {yaml_quote(note_title)}",
        'description: "TODO: one sentence, max 25 words, matching source language."',
        f"resource: {yaml_quote(meta.url)}",
        "tags:",
        "  - transcript",
        "  - TODO-topic-tag",
        "type:",
        "  - source",
        "  - Transcript",
        "moc:",
        '  # TODO: 2-5 links to topic/concept hubs, e.g. - "[[Agentic AI]]"',
        "related:",
        "  # TODO: speaker/channel person-note, projects, related sources",
        f"timestamp: {yaml_quote(meta.iso_timestamp)}",
        "uid:",
        "---",
        "",
        f"# {meta.title}",
        "",
        "## Provenance",
        "",
        f"- **Source**: {meta.url}",
    ]
    if meta.uploader:
        lines.append(f"- **Channel / Speaker**: {meta.uploader}")
    if meta.duration:
        lines.append(f"- **Duration**: {format_hms(meta.duration)}")
    lines.extend([
        f"- **Transcript origin**: {provenance}",
        f"- **Language**: {extraction.language or 'unknown'}",
        f"- **Blocks**: {len(blocks)}",
        f"- **Extracted**: {datetime.now(timezone.utc).strftime('%Y-%m-%d')}",
        "",
        "## Summary",
        "",
        "TODO: written by the agent after reading the transcript. Cite every claim with",
        f"a block ref of the form `[[{note_title}#^block-N|↗]]`.",
        "",
        "## Transcript",
        "",
    ])

    for block in blocks:
        lines.append(f"**[{format_hms(block.start)}]** {block.text} {block.anchor}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


# --------------------------------------------------------------------------------------
# Vault resolution
# --------------------------------------------------------------------------------------

def find_vault_root(explicit: Optional[str]) -> Optional[Path]:
    """Mirror vault_cli.py: walk up for `.obsidian` / `.understory`."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    cwd = Path.cwd().resolve()
    for parent in [cwd] + list(cwd.parents):
        if (parent / ".obsidian").is_dir() or (parent / ".understory").is_dir():
            return parent
    return None


def resolve_output_path(args: argparse.Namespace, note_title: str) -> Path:
    if args.out:
        return Path(args.out).expanduser().resolve()
    vault = find_vault_root(args.vault)
    if vault is None:
        raise SourceError(
            "No Obsidian vault detected (looked for .obsidian/.understory from the cwd upward).\n"
            "Pass --vault /path/to/vault, or --out /explicit/note.md."
        )
    folder = vault / args.folder
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{note_title}.md"


# --------------------------------------------------------------------------------------
# Ladder
# --------------------------------------------------------------------------------------

def is_translated_track(formats: Any) -> bool:
    """
    YouTube exposes ~160 machine-translated caption tracks per video alongside the real
    one. They are marked by a `tlang=` parameter on the fetch URL. Text from one is a
    machine translation of a machine transcription: double-lossy, and dishonest to file
    as a source in the target language.
    """
    for fmt in formats or []:
        if "tlang=" in (fmt.get("url") or ""):
            return True
    return False


def caption_tracks(
    payload: Dict[str, Any],
    automatic: bool,
    include_translated: bool = False,
) -> List[str]:
    key = "automatic_captions" if automatic else "subtitles"
    tracks = payload.get(key) or {}
    selected = []
    for lang, formats in sorted(tracks.items()):
        # Live-rendered formats carry no usable text; drop them before offering the track.
        if lang.startswith("live_chat"):
            continue
        if not include_translated and is_translated_track(formats):
            continue
        selected.append(lang)
    return selected


def walk_ladder(args: argparse.Namespace, meta: SourceMeta, payload: Dict[str, Any], workdir: Path) -> Extraction:
    translation_only: List[str] = []
    throttled = False

    if not meta.is_local:
        for automatic in (False, True):
            tier = TIER_AUTOMATIC if automatic else TIER_UPLOADED
            available = caption_tracks(payload, automatic, args.translated)
            lang = pick_language(available, args.lang, meta.language)
            if not lang:
                if args.lang and not args.translated:
                    widened = caption_tracks(payload, automatic, include_translated=True)
                    if pick_language(widened, args.lang, meta.language):
                        translation_only.append(args.lang)
                continue
            log(f"  trying {tier} [{lang}]...")
            vtt, transient = download_captions(meta.url, lang, automatic, workdir)
            throttled = throttled or transient
            if not vtt:
                continue
            segments = parse_vtt(vtt.read_text(encoding="utf-8", errors="replace"))
            if segments:
                return Extraction(
                    tier=tier,
                    language=lang,
                    segments=segments,
                    translated=args.translated and is_translated_track(
                        (payload.get("automatic_captions" if automatic else "subtitles") or {}).get(lang)
                    ),
                )

    if throttled:
        raise SourceError(
            "A caption track exists but the fetch was throttled or refused mid-flight\n"
            "(HTTP 429 or similar). This is transient: the captions are still there.\n"
            "Wait several minutes and re-run. Do not reach for --asr to work around it."
        )

    if translation_only:
        raise NoCaptions(
            f"'{args.lang}' exists only as a machine translation of this source, not as a\n"
            f"native caption track. That is a translation of a transcription: doubly lossy.\n"
            f"Re-run with --translated to accept it anyway, or drop --lang for the original."
        )

    if not args.asr:
        estimate = max(1, int((meta.duration * ASR_REALTIME_FACTOR) / 60)) if meta.duration else None
        detail = f" Estimated local ASR time: ~{estimate} min." if estimate else ""
        raise NoCaptions(
            f"No caption track available for this source.{detail}\n"
            f"Re-run with --asr to transcribe locally (free, uses your GPU, no API cost)."
        )

    model_path = resolve_model(args.model, args.download_model) if find_whisper() else None
    wav = extract_audio(meta.url if not meta.is_local else args.source, meta.is_local, workdir)
    segments = transcribe(
        wav, model_path, args.lang or meta.language or "auto", workdir,
        model_name=args.model, allow_download=args.download_model,
    )
    if not segments:
        raise SourceError("Local ASR produced no transcript segments.")
    return Extraction(tier=TIER_ASR, language=args.lang or meta.language or "auto", segments=segments)


class NoCaptions(RuntimeError):
    """Tiers 1-2 are exhausted and tier 3 was not authorised for this run."""


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fetch_transcript.py",
        description="Extract a transcript from web video or local media into an Obsidian source-mirror note.",
    )
    parser.add_argument("source", nargs="?", help="Video/audio URL, or path to a local media file.")
    parser.add_argument("--probe", action="store_true", help="Report ladder capability and exit.")
    parser.add_argument("--asr", action="store_true", help="Authorise tier 3 (local whisper.cpp) for this run.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Whisper model name (default: {DEFAULT_MODEL}).")
    parser.add_argument("--download-model", action="store_true", help="Fetch the whisper model if not cached.")
    parser.add_argument("--lang", default=None, help="Preferred caption/ASR language, e.g. en, de.")
    parser.add_argument(
        "--translated", action="store_true",
        help="Accept machine-translated caption tracks. Off by default: they are a translation of a transcription.",
    )
    parser.add_argument("--vault", default=None, help="Vault root. Default: auto-detect upward from cwd.")
    parser.add_argument("--folder", default=DEFAULT_FOLDER, help=f"Vault subfolder (default: {DEFAULT_FOLDER}).")
    parser.add_argument("--out", default=None, help="Explicit output path, bypassing vault resolution.")
    parser.add_argument("--max-chars", type=int, default=500, help="Max characters per transcript block.")
    parser.add_argument("--max-seconds", type=float, default=45.0, help="Max seconds spanned per block.")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing note.")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable result on stdout.")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.probe:
        print(format_probe(probe()))
        return EXIT_OK

    if not args.source:
        log("error: a source URL or file path is required (or use --probe).")
        return EXIT_USAGE

    source_is_url = is_url(args.source)
    if source_is_url and not which("yt-dlp"):
        log("error: yt-dlp is required for URL sources. Install with: brew install yt-dlp")
        return EXIT_MISSING_DEP

    try:
        if source_is_url:
            meta, payload = probe_remote_meta(args.source)
        else:
            meta, payload = probe_local_meta(Path(args.source).expanduser()), {}

        log(f"Source: {meta.title}" + (f" ({format_hms(meta.duration)})" if meta.duration else ""))

        note_title = build_note_title(meta)
        out_path = resolve_output_path(args, note_title)
        if out_path.exists() and not args.force:
            log(f"error: note already exists: {out_path}\nPass --force to overwrite.")
            return EXIT_USAGE

        with tempfile.TemporaryDirectory(prefix="media-transcript-") as tmp:
            extraction = walk_ladder(args, meta, payload, Path(tmp))

        blocks = build_blocks(extraction.segments, args.max_chars, args.max_seconds)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_note(meta, extraction, blocks, note_title), encoding="utf-8")

    except NoCaptions as exc:
        log(f"\n{exc}")
        return EXIT_NO_CAPTIONS
    except MissingDependency as exc:
        log(f"\nerror: {exc}")
        return EXIT_MISSING_DEP
    except SourceError as exc:
        log(f"\nerror: {exc}")
        return EXIT_SOURCE_FAILED

    result = {
        "note": str(out_path),
        "note_title": note_title,
        "tier": extraction.tier,
        "language": extraction.language,
        "segments": len(extraction.segments),
        "blocks": len(blocks),
        "duration_seconds": meta.duration,
        "source": meta.url,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"✓ {extraction.tier} -> {len(blocks)} blocks -> {out_path}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

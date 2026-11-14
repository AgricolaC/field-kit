#!/usr/bin/env python3
"""
graphify_common —— .understory/ infrastructure and shared utilities.

Responsibilities:
  - Path resolution (vault / .understory)
  - Log rotation and setup (.understory/logs/{name}-YYYY-MM-DD.log)
  - Cached embedding & link access directly from .understory/vectors.sqlite
  - Offline text tools (clean markdown, hash, cosine similarity, time markers)

Zero external API dependencies. 100% offline and deterministic.
"""

import contextlib
import datetime
import hashlib
import json
import logging
import math
import os
import re
import sqlite3
import unicodedata



from pathlib import Path
from typing import Optional, List, Dict, Tuple, Any, Iterable

import vault_root
from frontmatter import parse_note_header, strip_frontmatter

HIDDEN_DIR_NAME = ".understory"

# ───────────────────────────────────────────
# Path Resolution
# ───────────────────────────────────────────

def get_graphify_dir(vault_path: Path) -> Path:
    d = vault_path / HIDDEN_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_principles_db(vault_path: Path) -> Path:
    return get_graphify_dir(vault_path) / "principles.sqlite"


def get_vectors_db(vault_path: Path) -> Path:
    return get_graphify_dir(vault_path) / "vectors.sqlite"


NOISY_PATH_KEYWORDS = (
    "linear issues/", "daily", "daily-report", "meeting", "untitled",
    ".understory/", ".obsidian/", "templates/", ".trash/",
)



def is_noisy_path(rel_path: str) -> bool:
    low = rel_path.lower().replace("\\", "/")
    return any(k in low for k in NOISY_PATH_KEYWORDS)


def list_vault_markdown(vault_path: Path) -> list[Path]:
    """Lists non-noisy markdown notes in vault."""
    out = []
    for f in vault_path.rglob("*.md"):
        if not f.is_file():
            continue
        try:
            rel = str(f.relative_to(vault_path)).replace("\\", "/")
        except ValueError:
            continue
        if is_noisy_path(rel):
            continue
        out.append(f)
    return out


# ───────────────────────────────────────────
# Logging & Housekeeping
# ───────────────────────────────────────────

def setup_logger(name: str, vault_path: Path, level: str = "INFO") -> logging.Logger:
    """Configures file logger writing to .understory/logs/{name}-YYYY-MM-DD.log."""
    log_dir = get_graphify_dir(vault_path) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    log_file = log_dir / f"{name}-{date_str}.log"

    logger = logging.getLogger(f"vault.{name}")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    if not any(isinstance(h, logging.FileHandler) and getattr(h, "_gfile", None) == str(log_file)
               for h in logger.handlers):
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(
            "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        fh._gfile = str(log_file)  # type: ignore
        logger.addHandler(fh)
    logger.propagate = False
    return logger


def rotate_logs(vault_path: Path, retention_days: int = 7) -> int:
    """Purges logs older than retention days."""
    log_dir = get_graphify_dir(vault_path) / "logs"
    if not log_dir.exists():
        return 0
    cutoff = datetime.datetime.now() - datetime.timedelta(days=retention_days)
    removed = 0
    for log_file in log_dir.glob("*.log"):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", log_file.stem)
        if not m:
            continue
        try:
            file_date = datetime.datetime.strptime(m.group(1), "%Y-%m-%d")
            if file_date < cutoff:
                log_file.unlink()
                removed += 1
        except (ValueError, OSError):
            pass
    return removed


def rotate_notifications(vault_path: Path, retention_days: int = 30) -> int:
    ndir = get_graphify_dir(vault_path) / "notifications"
    if not ndir.exists():
        return 0
    cutoff = datetime.datetime.now() - datetime.timedelta(days=retention_days)
    removed = 0
    for f in ndir.glob("*.md"):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", f.stem)
        if not m:
            continue
        try:
            file_date = datetime.datetime.strptime(m.group(1), "%Y-%m-%d")
            if file_date < cutoff:
                f.unlink()
                removed += 1
        except (ValueError, OSError):
            pass
    return removed


# ───────────────────────────────────────────
# Text Utilities
# ───────────────────────────────────────────

def clean_markdown(content: str) -> str:
    """Strips Markdown syntax, preserving semantic text."""
    content = strip_frontmatter(content)
    content = re.sub(r"```[\s\S]*?```", " ", content)
    content = re.sub(r"`[^`]+`", " ", content)
    content = re.sub(r"!\[.*?\]\(.*?\)", " ", content)
    content = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", content)
    content = re.sub(r"<[^>]+>", " ", content)
    content = re.sub(r"^#{1,6}\s+", "", content, flags=re.MULTILINE)
    content = re.sub(r"\*\*|\*|__|_", " ", content)
    content = re.sub(r"\s+", " ", content).strip()
    return content


def _clean_markdown(content: str) -> str:
    return clean_markdown(content)


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]


def cosine_similarity(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb + 1e-10)


def _cosine_similarity(a, b) -> float:
    return cosine_similarity(a, b)


TIME_PATTERNS = [
    re.compile(r"(20\d{2})\s*[Qq]([1-4])"),
    re.compile(r"[Qq]([1-4])\s*(20\d{2})"),
    re.compile(r"(20\d{2})[-/](\d{1,2})[-/]?"),
    re.compile(r"\b(20\d{2})\b"),
]


def extract_time_markers(text: str) -> list[dict]:
    markers = []
    for m in TIME_PATTERNS[0].finditer(text):
        markers.append({"raw": m.group(0), "year": int(m.group(1)),
                        "quarter": int(m.group(2)), "month": None})
    for m in TIME_PATTERNS[1].finditer(text):
        markers.append({"raw": m.group(0), "year": int(m.group(2)),
                        "quarter": int(m.group(1)), "month": None})
    for m in TIME_PATTERNS[2].finditer(text):
        mon = int(m.group(2))
        if 1 <= mon <= 12:
            markers.append({"raw": m.group(0), "year": int(m.group(1)),
                            "quarter": None, "month": mon})
    return markers


def marker_deadline(marker: dict) -> Optional[datetime.date]:
    try:
        year = marker["year"]
        if marker.get("quarter"):
            month = marker["quarter"] * 3
            return datetime.date(year, month, 28)
        if marker.get("month"):
            return datetime.date(year, marker["month"], 28)
        return datetime.date(year, 12, 31)
    except (ValueError, KeyError, TypeError):
        return None


_FM_DATE_KEYS = ("date", "created", "updated", "timestamp")
_DATE_IN_TEXT = re.compile(r"(20\d{2})[-/.](\d{1,2})(?:[-/.](\d{1,2}))?")



def _parse_date_str(s: str) -> Optional[datetime.date]:
    if not s:
        return None
    m = _DATE_IN_TEXT.search(str(s))
    if not m:
        return None
    try:
        y = int(m.group(1))
        mo = min(max(int(m.group(2)), 1), 12)
        d = min(max(int(m.group(3) or 1), 1), 28)
        return datetime.date(y, mo, d)
    except (ValueError, TypeError):
        return None


def _frontmatter_date(content: str) -> Optional[datetime.date]:
    for key, value in parse_note_header(content).frontmatter.items():
        if str(key).strip().lower() in _FM_DATE_KEYS:
            dt = _parse_date_str(value)
            if dt:
                return dt
    return None


def get_content_date(doc_path) -> tuple[Optional[datetime.date], str]:
    p = Path(doc_path)
    try:
        content = p.read_text(encoding="utf-8")
    except Exception:
        content = ""
    dt = _frontmatter_date(content)
    if dt:
        return dt, "frontmatter"
    dt = _parse_date_str(p.stem)
    if dt:
        return dt, "title"
    try:
        return datetime.datetime.fromtimestamp(p.stat().st_mtime).date(), "mtime"
    except OSError:
        return None, "none"


def date_is_reliable(source: str) -> bool:
    return source in ("frontmatter", "title")


# ───────────────────────────────────────────
# Co-located Vector & Graph Store Access
# ───────────────────────────────────────────

def _open_store(vault_path: Optional[Path] = None):
    """Open the vector store for reading. None when it does not exist yet."""
    from semantic_engine import SemanticEngine

    v_path = vault_path or vault_root.require()
    return SemanticEngine.open_existing(str(get_vectors_db(v_path)))


def store_gaps(vault_path: Optional[Path] = None) -> tuple[str, ...]:
    """Store features this database predates, e.g. ("note_links",).

    Non-empty means the store was written by an older schema and needs
    `vault_cli.py index --force`. Callers report this instead of treating
    absent data as empty data.
    """
    engine = _open_store(vault_path)
    if engine is None:
        return ("vectors.sqlite",)
    try:
        return engine.topology().missing
    except Exception:
        return ()


def load_cached_embeddings(vault_path: Optional[Path] = None) -> dict:
    """
    Document centroid embeddings for notes that still exist and are not noise.

    Centroid computation lives in SemanticEngine.topology(); this applies the
    vault-side policy (noise filtering, existence) on top of it.
    """
    v_path = vault_path or vault_root.require()
    engine = _open_store(v_path)
    if engine is None:
        return {}

    try:
        emb_map = engine.topology().emb_map
    except Exception:
        return {}

    out: dict = {}
    for doc_path, entry in emb_map.items():
        if is_noisy_path(doc_path):
            continue
        if v_path is not None and not (v_path / doc_path.replace("/", os.sep)).exists():
            continue
        out[doc_path] = entry
    return out


def load_cached_links(vault_path: Optional[Path] = None) -> list[tuple[str, str]]:
    """Explicit [[wikilinks]] recorded by the indexer. Empty if never indexed."""
    engine = _open_store(vault_path)
    if engine is None:
        return []
    try:
        return engine.topology().links
    except Exception:
        return []


# ───────────────────────────────────────────
# Offline Policy (Remote LLM calls disabled)
# ───────────────────────────────────────────

def atomic_write_text(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Atomic write via temporary file replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding=encoding)
    os.replace(tmp, path)


def now_iso() -> str:
    return datetime.datetime.now().astimezone().replace(microsecond=0).isoformat()


# ───────────────────────────────────────────
# Wikilink Stem Normalization & Singularization
# ───────────────────────────────────────────

_GREEK_LATIN_SIS_RE = re.compile(r"^(ba|analy|hypothe|the|cri|parenthe|synthe|oase)ses$", re.IGNORECASE)
_LATIN_ICES_RE = re.compile(r"^(.+)ices$", re.IGNORECASE)
_SSES_RE = re.compile(r"^(.+)sses$", re.IGNORECASE)
_SH_CH_X_Z_ES_RE = re.compile(r"^(.+(?:sh|ch|x|z))es$", re.IGNORECASE)
_IES_RE = re.compile(r"^(.+[^aeiou])ies$", re.IGNORECASE)
_VES_RE = re.compile(r"^(.+)ves$", re.IGNORECASE)

_UNTOUCHED_ENDINGS = ("ss", "us", "is", "as", "os")
_UNTOUCHED_WORDS = frozenset([
    "bayes", "chaos", "cosmos", "bias", "alias", "atlas", "canvas",
    "status", "corpus", "series", "species", "lens", "axis", "basis", "crisis", "thesis", "yes"
])


def singularize_token(token: str) -> str:
    """
    Algorithmic singularization of a single English token without external dependencies.
    Preserves invariant endings (-ss, -us, -is, -as, -os) and specific nouns.
    """
    if not token or len(token) <= 2:
        return token

    lower = token.lower()

    if lower in _UNTOUCHED_WORDS or lower.endswith(_UNTOUCHED_ENDINGS):
        return token

    m = _GREEK_LATIN_SIS_RE.match(lower)
    if m:
        prefix = token[:len(m.group(1))]
        return f"{prefix}sis"

    m = _LATIN_ICES_RE.match(lower)
    if m:
        base = token[:len(m.group(1))]
        if m.group(1).lower().endswith(("matr", "append")):
            return f"{base}ix"
        return f"{base}ex"

    m = _SSES_RE.match(lower)
    if m:
        return token[:-2]

    m = _SH_CH_X_Z_ES_RE.match(lower)
    if m:
        return token[:-2]

    m = _IES_RE.match(lower)
    if m:
        return token[:-3] + "y"

    m = _VES_RE.match(lower)
    if m:
        base = token[:-3]
        if base.lower().endswith(("kni", "wi", "li")):
            return base + "fe"
        return base + "f"

    if lower.endswith("s") and not lower.endswith("ss") and len(lower) > 3:
        if not lower.endswith("'s"):
            return token[:-1]

    return token


def normalize_stem(text: str) -> str:
    """
    Algorithmic string normalization for wikilinks and note titles:
    1. Unicode NFKC normalization (diacritics, fullwidth, compatibility forms)
    2. Lowercase and whitespace/punctuation cleanup
    3. Token-by-token singularization
    """
    if not text:
        return ""
    norm = unicodedata.normalize("NFKC", text).strip().lower()
    raw_tokens = [t.strip("()[]{}'\".,:;!?`~") for t in re.split(r"[\s_\-]+", norm)]
    tokens = [t for t in raw_tokens if t]
    singularized = [singularize_token(t) for t in tokens]
    return " ".join(singularized)


def fuzzy_match_stem(target_raw: str, candidates: Iterable[str]) -> Optional[str]:
    """
    Finds matching candidate stem with fallback to case-insensitive and normalized forms.
    Returns matched candidate stem or None.
    """
    if not target_raw or not candidates:
        return None

    candidate_list = list(candidates)

    if target_raw in candidate_list:
        return target_raw

    target_lower = target_raw.strip().lower()
    for c in candidate_list:
        if c.strip().lower() == target_lower:
            return c

    target_norm = normalize_stem(target_raw)
    if target_norm:
        for c in candidate_list:
            if normalize_stem(c) == target_norm:
                return c

    return None


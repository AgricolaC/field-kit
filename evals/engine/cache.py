# ---------------------------------------------------------------
# VENDORED: adapted from upstream; re-derive rather than patching blindly.
#   Source:    https://github.com/promptfoo/promptfoo
#   Path:      src/cache.ts & src/cache/storage.ts
#   Commit:    3611fe209c0ed87e6352e94df13fb09052332881  (2026-12-01)
#   Author:    Promptfoo contributors
#   License:   MIT
#   Adapted:   evals/engine/cache.py: repeat-scoped SHA-256 disk cache with TTL
#   Deviation: ~125 lines: replaced Node cache-manager/keyv with Python stdlib sqlite3 WAL
#              and added external skill/task file content hashing to eliminate stale-file hits
# ---------------------------------------------------------------
"""Content-addressed, repeat-scoped SQLite eval cache with TTL and error exclusion."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Iterable, Mapping

DEFAULT_TTL_SECONDS = 60 * 60 * 24 * 14  # 14 days (Promptfoo default)


def hash_paths(paths: Iterable[Path | str]) -> str:
    """Compute a deterministic SHA-256 digest over files and directory trees."""
    digest = hashlib.sha256()
    normalized = sorted({Path(os.path.realpath(os.path.expanduser(str(p)))) for p in paths})
    for root in normalized:
        if root.is_file():
            digest.update(b"F:")
            digest.update(root.name.encode("utf-8"))
            digest.update(b"\0")
            digest.update(root.read_bytes())
            digest.update(b"\0")
        elif root.is_dir():
            for child in sorted(p for p in root.rglob("*") if p.is_file()):
                if "__pycache__" in child.parts or ".git" in child.parts:
                    continue
                rel = child.relative_to(root).as_posix()
                digest.update(b"D:")
                digest.update(rel.encode("utf-8"))
                digest.update(b"\0")
                digest.update(child.read_bytes())
                digest.update(b"\0")
        else:
            digest.update(b"M:")
            digest.update(str(root).encode("utf-8"))
            digest.update(b"\0")
    return digest.hexdigest()


def make_cache_key(
    namespace: str,
    *,
    arm: str,
    model: str,
    effort: str,
    task_digest: str,
    skill_digest: str,
    repeat_index: int,
    extra: Mapping[str, object] | None = None,
) -> str:
    """Build a repeat-scoped SHA-256 key so epochs > 1 never replay one cached draw."""
    if repeat_index < 0:
        raise ValueError(f"repeat_index must be >= 0, got {repeat_index}")
    payload = {
        "arm": arm,
        "model": model,
        "effort": effort,
        "task_digest": task_digest,
        "skill_digest": skill_digest,
        "extra": dict(extra) if extra else {},
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    content_hash = hashlib.sha256(raw).hexdigest()
    return f"{namespace}:repeat:{repeat_index}:{content_hash}"


class EvalCache:
    """SQLite WAL content-addressed cache; skips caching error payloads."""

    def __init__(self, db_path: Path | str, *, ttl_seconds: int = DEFAULT_TTL_SECONDS, enabled: bool = True):
        self.db_path = Path(db_path)
        self.ttl_seconds = ttl_seconds
        self.enabled = enabled
        if self.enabled:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS eval_cache (
                    cache_key TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )

    def get(self, key: str, *, now: float | None = None) -> dict | None:
        if not self.enabled:
            return None
        ts = time.time() if now is None else now
        with closing(self._connect()) as conn, conn:
            row = conn.execute(
                "SELECT payload_json, expires_at FROM eval_cache WHERE cache_key = ?",
                (key,),
            ).fetchone()
            if row is None:
                return None
            payload_json, expires_at = row
            if expires_at <= ts:
                conn.execute("DELETE FROM eval_cache WHERE cache_key = ?", (key,))
                return None
            try:
                parsed = json.loads(payload_json)
            except json.JSONDecodeError:
                return None
            return parsed if isinstance(parsed, dict) else None

    def set(self, key: str, payload: Mapping[str, object], *, now: float | None = None) -> bool:
        """Persist a non-error result. Returns False when skipped (disabled or error payload)."""
        if not self.enabled:
            return False
        if payload.get("error"):
            return False
        ts = time.time() if now is None else now
        expires_at = ts + self.ttl_seconds
        encoded = json.dumps(dict(payload), sort_keys=True)
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO eval_cache (cache_key, payload_json, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (key, encoded, ts, expires_at),
            )
        return True

    def clear(self, *, namespace: str | None = None) -> int:
        if not self.enabled or not self.db_path.exists():
            return 0
        with closing(self._connect()) as conn, conn:
            if namespace:
                cur = conn.execute("DELETE FROM eval_cache WHERE cache_key LIKE ?", (f"{namespace}:%",))
            else:
                cur = conn.execute("DELETE FROM eval_cache")
            return cur.rowcount

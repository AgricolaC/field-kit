#!/usr/bin/env python3
"""study/applet_store.py —— Attempts submitted by Study Desk applets (ADR-0047).

One row per gradable attempt in ``.understory/applet_attempts.sqlite``:
when it happened, what kind of task, the prompt it answered, the answer, the
measured durations, and whether an examiner has graded it yet.

The applet records; it never grades. Grades arrive later through
``applet_cli.py grade`` and are stored on the same row. Ingest is idempotent:
re-sending an export never duplicates a row and never overwrites a grade.

The normalizer knows the payload shapes ``30_Academic Operations/GRE/awa.html``
exports (ADR-0046): writing modes (essay / outline / body), slot drills
(``thesis_drill`` / ``intro_drill``) and the example bank.
"""

from __future__ import annotations

import contextlib
import datetime as _dt
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

DB_NAME = "applet_attempts.sqlite"
WRITING_KINDS = ("essay", "outline", "body")
DRILL_KINDS = ("thesis_drill", "intro_drill")
BANK_KIND = "example_bank"
KINDS = WRITING_KINDS + DRILL_KINDS + (BANK_KIND,)
VERDICTS = ("correct", "partial", "wrong")
MAX_SCORE = 6.0

SCHEMA = """
CREATE TABLE IF NOT EXISTS applet_attempts (
    id TEXT PRIMARY KEY,
    applet TEXT NOT NULL,
    session_id TEXT NOT NULL,
    item_index INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL,
    created_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    source TEXT NOT NULL,
    prompt_id INTEGER,
    prompt_topic TEXT,
    prompt_instructions TEXT,
    answer TEXT NOT NULL,
    word_count INTEGER,
    limit_seconds REAL,
    seconds_used REAL,
    timing TEXT,
    confidence INTEGER CHECK (confidence IS NULL OR confidence BETWEEN 1 AND 5),
    payload TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'ungraded' CHECK (status IN ('ungraded', 'graded')),
    score REAL CHECK (score IS NULL OR (score >= 0 AND score <= 6)),
    verdict TEXT CHECK (verdict IS NULL OR verdict IN ('correct', 'partial', 'wrong')),
    notes TEXT,
    graded_at TEXT,
    grader TEXT
);
CREATE INDEX IF NOT EXISTS applet_attempts_status ON applet_attempts(status, created_at);
CREATE INDEX IF NOT EXISTS applet_attempts_session ON applet_attempts(session_id);
"""

COLUMNS = (
    "id", "applet", "session_id", "item_index", "kind", "created_at", "received_at", "source",
    "prompt_id", "prompt_topic", "prompt_instructions", "answer", "word_count", "limit_seconds",
    "seconds_used", "timing", "confidence", "payload", "status", "score", "verdict", "notes",
    "graded_at", "grader",
)
JSON_COLUMNS = ("answer", "timing", "payload")


class AttemptError(ValueError):
    """A payload or grade the store refuses."""


def db_path(vault: Path) -> Path:
    return Path(vault) / ".understory" / DB_NAME


@contextlib.contextmanager
def connect(vault: Path) -> Iterator[sqlite3.Connection]:
    path = db_path(vault)
    if not path.parent.is_dir():
        raise AttemptError(f"{path.parent} does not exist; not a vault with a machine layer")
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _int_or_none(v: Any) -> Optional[int]:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _float_or_none(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _words(text: str) -> int:
    return len(text.split()) if text and text.strip() else 0


def _kind_of(payload: Dict[str, Any]) -> str:
    kind = payload.get("kind") or payload.get("mode")
    if kind not in KINDS:
        raise AttemptError(f"unknown attempt kind {kind!r}; expected one of {', '.join(KINDS)}")
    return str(kind)


def normalize(payload: Dict[str, Any], *, applet: str = "gre-awa", source: str = "applet") -> List[Dict[str, Any]]:
    """Turn one applet export into attempt rows (one per gradable unit)."""
    if not isinstance(payload, dict):
        raise AttemptError("payload must be a JSON object")
    session = str(payload.get("sessionId") or "").strip()
    if not session:
        raise AttemptError("payload has no sessionId")
    kind = _kind_of(payload)
    created = str(payload.get("timestamp") or "").strip()
    if not created:
        raise AttemptError("payload has no timestamp")
    received = _now_iso()
    base = {"applet": applet, "session_id": session, "kind": kind, "created_at": created,
            "received_at": received, "source": source, "status": "ungraded"}

    if kind in WRITING_KINDS:
        pid = _int_or_none(payload.get("promptId"))
        text = str(payload.get("essayText") or "")
        answer = {"text": text}
        if payload.get("introduction"):
            answer["introduction"] = str(payload["introduction"])
        minutes = _float_or_none(payload.get("durationMinutes"))
        return [{**base, "id": f"{session}:p{pid}", "item_index": 0, "prompt_id": pid,
                 "prompt_topic": payload.get("promptTopic"), "prompt_instructions": payload.get("promptInstructions"),
                 "answer": answer, "word_count": _int_or_none(payload.get("wordCount")) if payload.get("wordCount") is not None else _words(text),
                 "limit_seconds": minutes * 60 if minutes is not None else None,
                 "seconds_used": _float_or_none(payload.get("timeSpentSeconds")),
                 "timing": payload.get("telemetry") if isinstance(payload.get("telemetry"), dict) else None,
                 "confidence": _int_or_none(payload.get("confidence")), "payload": payload}]

    if kind in DRILL_KINDS:
        items = payload.get("items")
        if not isinstance(items, list) or not items:
            raise AttemptError(f"{kind} payload has no items")
        slot_keys = [s.get("key") for s in payload.get("slots") or [] if isinstance(s, dict) and s.get("key")]
        if not slot_keys:  # first-generation thesis drill export (ADR-0046 original slots)
            slot_keys = [k for k in ("cause", "case", "anchor") if k in items[0]]
        rows = []
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                raise AttemptError(f"{kind} item {i} is not an object")
            pid = _int_or_none(item.get("promptId"))
            answer = {"stance": item.get("stance"), **{k: item.get(k, "") for k in slot_keys}}
            timing = {k: v for k, v in item.items() if k.startswith("t_")}
            for k in ("timed_out", "overflow", "words", "twoView", "savedForBody"):
                if k in item:
                    timing[k] = item[k]
            rows.append({**base, "id": f"{session}:{i}:p{pid}", "item_index": i, "prompt_id": pid,
                         "prompt_topic": item.get("topic"), "prompt_instructions": item.get("instructions"),
                         "answer": answer, "word_count": sum(_words(str(item.get(k) or "")) for k in slot_keys),
                         "limit_seconds": _float_or_none(payload.get("limitSeconds")),
                         "seconds_used": _float_or_none(item.get("seconds_used")), "timing": timing,
                         "confidence": _int_or_none(item.get("conf")), "payload": item})
        return rows

    rows_in = payload.get("rows")
    if not isinstance(rows_in, list):
        raise AttemptError("example_bank payload has no rows")
    filled = [r for r in rows_in if isinstance(r, dict) and (str(r.get("tag") or "").strip() or str(r.get("fact") or "").strip())]
    return [{**base, "id": session, "item_index": 0, "prompt_id": None, "prompt_topic": None,
             "prompt_instructions": None, "answer": {"rows": filled},
             "word_count": sum(_words(str(r.get("fact") or "")) for r in filled), "limit_seconds": None,
             "seconds_used": _float_or_none(payload.get("secondsSinceFirstKey")), "timing": None,
             "confidence": None, "payload": payload}]


def _encode(row: Dict[str, Any]) -> Dict[str, Any]:
    out = {c: row.get(c) for c in COLUMNS}
    for c in JSON_COLUMNS:
        if out[c] is not None:
            out[c] = json.dumps(out[c], ensure_ascii=False, sort_keys=True)
    return out


def _decode(r: sqlite3.Row) -> Dict[str, Any]:
    out = dict(r)
    for c in JSON_COLUMNS:
        if out.get(c) is not None:
            out[c] = json.loads(out[c])
    return out


def ingest(vault: Path, payload: Dict[str, Any], *, applet: str = "gre-awa", source: str = "applet") -> Dict[str, Any]:
    """Store an export. Existing rows (same id) are left untouched, grades included."""
    rows = normalize(payload, applet=applet, source=source)
    inserted, existing = [], []
    with connect(vault) as conn:
        for row in rows:
            enc = _encode(row)
            cur = conn.execute(
                f"INSERT INTO applet_attempts ({', '.join(COLUMNS)}) VALUES ({', '.join('?' for _ in COLUMNS)}) "
                "ON CONFLICT(id) DO NOTHING",
                [enc[c] for c in COLUMNS],
            )
            (inserted if cur.rowcount == 1 else existing).append(row["id"])
    return {"stored": len(inserted), "already_present": len(existing), "ids": inserted + existing,
            "kind": rows[0]["kind"], "session_id": rows[0]["session_id"]}


def list_attempts(vault: Path, *, status: Optional[str] = None, kind: Optional[str] = None,
                  limit: int = 50, full: bool = False) -> List[Dict[str, Any]]:
    if status not in (None, "ungraded", "graded"):
        raise AttemptError(f"unknown status {status!r}")
    if not db_path(vault).is_file():
        return []
    where, args = [], []
    if status:
        where.append("status = ?"); args.append(status)
    if kind:
        where.append("kind = ?"); args.append(kind)
    cols = "*" if full else ("id, kind, session_id, item_index, created_at, prompt_id, prompt_topic, word_count, "
                             "limit_seconds, seconds_used, confidence, status, score, verdict, notes, graded_at")
    sql = f"SELECT {cols} FROM applet_attempts" + (f" WHERE {' AND '.join(where)}" if where else "")
    sql += " ORDER BY created_at, session_id, item_index LIMIT ?"
    args.append(int(limit))
    with connect(vault) as conn:
        return [_decode(r) for r in conn.execute(sql, args)]


def get_attempt(vault: Path, attempt_id: str) -> Dict[str, Any]:
    with connect(vault) as conn:
        r = conn.execute("SELECT * FROM applet_attempts WHERE id = ?", (attempt_id,)).fetchone()
    if r is None:
        raise AttemptError(f"no attempt {attempt_id!r}")
    return _decode(r)


def grade(vault: Path, attempt_id: str, *, score: Optional[float] = None, verdict: Optional[str] = None,
          notes: str = "", grader: str = "", force: bool = False) -> Dict[str, Any]:
    """Record the examiner's grade. An essay takes a 0-6 score in half points; a drill item a verdict."""
    if score is None and verdict is None:
        raise AttemptError("give a score (0-6, half points) or a verdict")
    if score is not None:
        score = float(score)
        if not 0 <= score <= MAX_SCORE or (score * 2) != int(score * 2):
            raise AttemptError("score must be 0-6 in half points")
    if verdict is not None and verdict not in VERDICTS:
        raise AttemptError(f"verdict must be one of {', '.join(VERDICTS)}")
    if not notes.strip():
        raise AttemptError("notes are required: name the main defect and the next fix")
    with connect(vault) as conn:
        r = conn.execute("SELECT status FROM applet_attempts WHERE id = ?", (attempt_id,)).fetchone()
        if r is None:
            raise AttemptError(f"no attempt {attempt_id!r}")
        if r["status"] == "graded" and not force:
            raise AttemptError(f"{attempt_id} is already graded; pass --force to regrade")
        conn.execute(
            "UPDATE applet_attempts SET status = 'graded', score = ?, verdict = ?, notes = ?, graded_at = ?, grader = ? "
            "WHERE id = ?",
            (score, verdict, notes.strip(), _now_iso(), grader or None, attempt_id),
        )
    return get_attempt(vault, attempt_id)

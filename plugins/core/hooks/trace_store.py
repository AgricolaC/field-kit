"""SQLite spawn ledger for field-kit's sub-agent gate and bin/fk-trace."""
from __future__ import annotations

import contextlib
import hashlib
import json
import sqlite3
import time
from pathlib import Path

SCHEMA_VERSION = 1
BUSY_TIMEOUT_MS = 2000

_TOKEN_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_creation_tokens",
    "total_tokens",
)

_SUM_FIELDS = _TOKEN_FIELDS + ("duration_ms",)

_DDL = """
CREATE TABLE IF NOT EXISTS spawns (
    dedup_key TEXT PRIMARY KEY,
    plan_id TEXT NOT NULL,
    plan_digest TEXT NOT NULL,
    role_name TEXT NOT NULL,
    harness TEXT NOT NULL,
    tool TEXT NOT NULL,
    entry_index INTEGER NOT NULL,
    session_id TEXT,
    tool_use_id TEXT,
    agent_id TEXT,
    agent_type TEXT,
    planned_model TEXT NOT NULL,
    resolved_model TEXT,
    planned_effort TEXT,
    effort TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cache_read_tokens INTEGER,
    cache_creation_tokens INTEGER,
    total_tokens INTEGER,
    duration_ms INTEGER,
    tool_use_count INTEGER,
    status TEXT,
    null_reason TEXT,
    recorded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_spawns_plan ON spawns (plan_id);
"""


class StoreVersionError(Exception):
    """Raised when the on-disk trace store schema is newer than this code."""


def store_path(state: Path) -> Path:
    return state / "trace.sqlite"


def error_log_path(state: Path) -> Path:
    return state / "trace-errors.log"


def log_error(state: Path, message: str) -> None:
    """Append one timestamped line to trace-errors.log and never raise."""
    try:
        state.mkdir(parents=True, exist_ok=True)
        clean = " ".join(str(message).splitlines()).strip()
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} {clean}\n"
        with error_log_path(state).open("a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass


def _opt_str(value) -> str | None:
    if isinstance(value, str) and value != "":
        return value
    return None


def _opt_int(value) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _format_effort(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, separators=(",", ":"))


def _connect(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_MS / 1000.0)
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    return conn


def _check_version(conn: sqlite3.Connection) -> int:
    ver = conn.execute("PRAGMA user_version").fetchone()[0]
    if ver > SCHEMA_VERSION:
        raise StoreVersionError(
            f"trace store schema version {ver} is newer than supported version {SCHEMA_VERSION}"
        )
    return ver


def _extract(raw: str, harness: str, tool: str, entry_index: int) -> dict:
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        data = None

    if not isinstance(data, dict):
        raw_hash = hashlib.sha256(raw.encode("utf-8", errors="replace")).hexdigest()
        return {
            "dedup_key": json.dumps(["raw", raw_hash, entry_index], separators=(",", ":")),
            "session_id": None,
            "tool_use_id": None,
            "agent_id": None,
            "agent_type": None,
            "resolved_model": None,
            "effort": None,
            "input_tokens": None,
            "output_tokens": None,
            "cache_read_tokens": None,
            "cache_creation_tokens": None,
            "total_tokens": None,
            "duration_ms": None,
            "tool_use_count": None,
            "status": None,
            "null_reason": f"{tool}: unparseable {harness} payload",
        }

    session_id = _opt_str(data.get("session_id"))
    tool_use_id = _opt_str(data.get("tool_use_id"))
    if session_id and tool_use_id:
        dedup_key = json.dumps(["ids", session_id, tool_use_id, entry_index], separators=(",", ":"))
    else:
        raw_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        dedup_key = json.dumps(["raw", raw_hash, entry_index], separators=(",", ":"))

    effort = _format_effort(data.get("effort"))
    resp = data.get("tool_response")

    if not isinstance(resp, dict):
        return {
            "dedup_key": dedup_key,
            "session_id": session_id,
            "tool_use_id": tool_use_id,
            "agent_id": None,
            "agent_type": None,
            "resolved_model": None,
            "effort": effort,
            "input_tokens": None,
            "output_tokens": None,
            "cache_read_tokens": None,
            "cache_creation_tokens": None,
            "total_tokens": None,
            "duration_ms": None,
            "tool_use_count": None,
            "status": None,
            "null_reason": f"{tool}: no tool_response in {harness} payload",
        }

    agent_id = _opt_str(resp.get("agentId"))
    agent_type = _opt_str(resp.get("agentType"))
    resolved_model = _opt_str(resp.get("resolvedModel"))
    status = _opt_str(resp.get("status"))
    total_tokens = _opt_int(resp.get("totalTokens"))
    duration_ms = _opt_int(resp.get("totalDurationMs"))
    tool_use_count = _opt_int(resp.get("totalToolUseCount"))

    usage = resp.get("usage")
    if isinstance(usage, dict):
        input_tokens = _opt_int(usage.get("input_tokens"))
        output_tokens = _opt_int(usage.get("output_tokens"))
        cache_read_tokens = _opt_int(usage.get("cache_read_input_tokens"))
        cache_creation_tokens = _opt_int(usage.get("cache_creation_input_tokens"))
    else:
        input_tokens = None
        output_tokens = None
        cache_read_tokens = None
        cache_creation_tokens = None

    missing: list[str] = []
    if not isinstance(usage, dict):
        missing.append("usage")
    else:
        if input_tokens is None:
            missing.append("input_tokens")
        if output_tokens is None:
            missing.append("output_tokens")
        if cache_read_tokens is None:
            missing.append("cache_read_input_tokens")
        if cache_creation_tokens is None:
            missing.append("cache_creation_input_tokens")
    for field, val in (
        ("totalTokens", total_tokens),
        ("totalDurationMs", duration_ms),
        ("totalToolUseCount", tool_use_count),
        ("resolvedModel", resolved_model),
        ("agentId", agent_id),
        ("agentType", agent_type),
        ("status", status),
    ):
        if val is None:
            missing.append(field)

    null_reason = f"{tool}: missing {', '.join(missing)}" if missing else None

    return {
        "dedup_key": dedup_key,
        "session_id": session_id,
        "tool_use_id": tool_use_id,
        "agent_id": agent_id,
        "agent_type": agent_type,
        "resolved_model": resolved_model,
        "effort": effort,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read_tokens,
        "cache_creation_tokens": cache_creation_tokens,
        "total_tokens": total_tokens,
        "duration_ms": duration_ms,
        "tool_use_count": tool_use_count,
        "status": status,
        "null_reason": null_reason,
    }


def record_spawn(
    state: Path,
    *,
    plan_id: str,
    digest: str,
    role: dict,
    harness: str,
    tool: str,
    entry_index: int,
    raw: str,
) -> None:
    """Record one matched spawn in the SQLite ledger."""
    state.mkdir(parents=True, exist_ok=True)
    fields = _extract(raw, harness, tool, entry_index)
    recorded_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    with contextlib.closing(_connect(store_path(state))) as conn:
        with conn:
            ver = _check_version(conn)
            if ver == 0:
                conn.executescript(_DDL)
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            conn.execute(
                """
                INSERT OR IGNORE INTO spawns (
                    dedup_key, plan_id, plan_digest, role_name, harness, tool,
                    entry_index, session_id, tool_use_id, agent_id, agent_type,
                    planned_model, resolved_model, planned_effort, effort,
                    input_tokens, output_tokens, cache_read_tokens,
                    cache_creation_tokens, total_tokens, duration_ms,
                    tool_use_count, status, null_reason, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fields["dedup_key"],
                    plan_id,
                    digest,
                    str(role["name"]),
                    harness,
                    tool,
                    entry_index,
                    fields["session_id"],
                    fields["tool_use_id"],
                    fields["agent_id"],
                    fields["agent_type"],
                    str(role["model"]),
                    fields["resolved_model"],
                    _opt_str(role.get("effort")),
                    fields["effort"],
                    fields["input_tokens"],
                    fields["output_tokens"],
                    fields["cache_read_tokens"],
                    fields["cache_creation_tokens"],
                    fields["total_tokens"],
                    fields["duration_ms"],
                    fields["tool_use_count"],
                    fields["status"],
                    fields["null_reason"],
                    recorded_at,
                ),
            )


def _count_errors(state: Path) -> int:
    try:
        text = error_log_path(state).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if line.strip())


def _nullable_sum(values: list[int | None]) -> int | None:
    present = [v for v in values if v is not None]
    return sum(present) if present else None


def _is_incomplete(row: sqlite3.Row) -> bool:
    return any(row[field] is None for field in _TOKEN_FIELDS)


def _aggregate(rows: list[sqlite3.Row]) -> dict:
    out = {
        "spawns": len(rows),
        "resolved_models": sorted({r["resolved_model"] for r in rows if r["resolved_model"]}),
    }
    for field in _SUM_FIELDS:
        out[field] = _nullable_sum([r[field] for r in rows])
    out["incomplete"] = sum(1 for r in rows if _is_incomplete(r))
    return out


def read_plan(state: Path, plan_id: str) -> dict:
    """Return aggregated per-role and total ledger metrics for plan_id."""
    errors = _count_errors(state)
    path = store_path(state)
    if not path.exists():
        total = _aggregate([])
        return {
            "plan": plan_id,
            "roles": [],
            "total": total,
            "incomplete": 0,
            "errors": errors,
        }

    with contextlib.closing(_connect(path)) as conn:
        _check_version(conn)
        has_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='spawns'"
        ).fetchone()
        if not has_table:
            rows: list[sqlite3.Row] = []
        else:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT role_name, resolved_model, input_tokens, output_tokens,
                       cache_read_tokens, cache_creation_tokens, total_tokens,
                       duration_ms
                FROM spawns
                WHERE plan_id = ?
                ORDER BY rowid ASC
                """,
                (plan_id,),
            ).fetchall()

    by_role: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        by_role.setdefault(row["role_name"], []).append(row)

    roles = [{"role": name, **_aggregate(group)} for name, group in by_role.items()]
    total = _aggregate(rows)
    return {
        "plan": plan_id,
        "roles": roles,
        "total": total,
        "incomplete": total["incomplete"],
        "errors": errors,
    }

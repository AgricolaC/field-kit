"""SQLite spawn ledger for field-kit's sub-agent gate and bin/fk-trace."""
from __future__ import annotations

import contextlib
import fcntl
import json
import sqlite3
import time
from pathlib import Path

SCHEMA_VERSION = 1
BUSY_TIMEOUT_MS = 2000
SPEND_REASON = "the hook payload carries only the last request's usage"

_PAYLOAD_FIELDS = (
    "agent_id",
    "agent_type",
    "resolved_model",
    "last_input_tokens",
    "last_output_tokens",
    "last_cache_read_tokens",
    "last_cache_creation_tokens",
    "final_context_tokens",
    "duration_ms",
    "tool_use_count",
    "status",
)

_DDL_TABLE = """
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
    last_input_tokens INTEGER,
    last_output_tokens INTEGER,
    last_cache_read_tokens INTEGER,
    last_cache_creation_tokens INTEGER,
    final_context_tokens INTEGER,
    duration_ms INTEGER,
    tool_use_count INTEGER,
    status TEXT,
    null_reason TEXT,
    recorded_at TEXT NOT NULL
)
"""

_DDL_INDEX = "CREATE INDEX IF NOT EXISTS idx_spawns_plan ON spawns (plan_id)"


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
    conn = sqlite3.connect(path, timeout=BUSY_TIMEOUT_MS / 1000.0, isolation_level=None)
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    return conn


def _check_version(conn: sqlite3.Connection) -> int:
    ver = conn.execute("PRAGMA user_version").fetchone()[0]
    if ver > SCHEMA_VERSION:
        raise StoreVersionError(
            f"trace store schema version {ver} is newer than supported version {SCHEMA_VERSION}"
        )
    return ver


def _extract(raw: str, harness: str, tool: str) -> dict:
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        data = None

    if not isinstance(data, dict):
        return {
            "session_id": None,
            "tool_use_id": None,
            "agent_id": None,
            "agent_type": None,
            "resolved_model": None,
            "effort": None,
            "last_input_tokens": None,
            "last_output_tokens": None,
            "last_cache_read_tokens": None,
            "last_cache_creation_tokens": None,
            "final_context_tokens": None,
            "duration_ms": None,
            "tool_use_count": None,
            "status": None,
            "null_reason": f"{tool}: unparseable {harness} payload",
        }

    session_id = _opt_str(data.get("session_id"))
    tool_use_id = _opt_str(data.get("tool_use_id"))
    effort = _format_effort(data.get("effort"))

    has_resp = "tool_response" in data and data["tool_response"] is not None
    resp = data.get("tool_response")

    if not has_resp:
        return {
            "session_id": session_id,
            "tool_use_id": tool_use_id,
            "agent_id": None,
            "agent_type": None,
            "resolved_model": None,
            "effort": effort,
            "last_input_tokens": None,
            "last_output_tokens": None,
            "last_cache_read_tokens": None,
            "last_cache_creation_tokens": None,
            "final_context_tokens": None,
            "duration_ms": None,
            "tool_use_count": None,
            "status": None,
            "null_reason": f"{tool}: no tool_response in {harness} payload",
        }

    if not isinstance(resp, dict):
        return {
            "session_id": session_id,
            "tool_use_id": tool_use_id,
            "agent_id": None,
            "agent_type": None,
            "resolved_model": None,
            "effort": effort,
            "last_input_tokens": None,
            "last_output_tokens": None,
            "last_cache_read_tokens": None,
            "last_cache_creation_tokens": None,
            "final_context_tokens": None,
            "duration_ms": None,
            "tool_use_count": None,
            "status": None,
            "null_reason": f"{tool}: tool_response is {type(resp).__name__}, expected object",
        }

    agent_id = _opt_str(resp.get("agentId"))
    agent_type = _opt_str(resp.get("agentType"))
    resolved_model = _opt_str(resp.get("resolvedModel"))
    status = _opt_str(resp.get("status"))
    final_context_tokens = _opt_int(resp.get("totalTokens"))
    duration_ms = _opt_int(resp.get("totalDurationMs"))
    tool_use_count = _opt_int(resp.get("totalToolUseCount"))

    usage = resp.get("usage")
    if isinstance(usage, dict):
        last_input_tokens = _opt_int(usage.get("input_tokens"))
        last_output_tokens = _opt_int(usage.get("output_tokens"))
        last_cache_read_tokens = _opt_int(usage.get("cache_read_input_tokens"))
        last_cache_creation_tokens = _opt_int(usage.get("cache_creation_input_tokens"))
    else:
        last_input_tokens = None
        last_output_tokens = None
        last_cache_read_tokens = None
        last_cache_creation_tokens = None

    missing: list[str] = []
    if not isinstance(usage, dict):
        missing.append("usage")
    else:
        if last_input_tokens is None:
            missing.append("input_tokens")
        if last_output_tokens is None:
            missing.append("output_tokens")
        if last_cache_read_tokens is None:
            missing.append("cache_read_input_tokens")
        if last_cache_creation_tokens is None:
            missing.append("cache_creation_input_tokens")
    for field, val in (
        ("totalTokens", final_context_tokens),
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
        "session_id": session_id,
        "tool_use_id": tool_use_id,
        "agent_id": agent_id,
        "agent_type": agent_type,
        "resolved_model": resolved_model,
        "effort": effort,
        "last_input_tokens": last_input_tokens,
        "last_output_tokens": last_output_tokens,
        "last_cache_read_tokens": last_cache_read_tokens,
        "last_cache_creation_tokens": last_cache_creation_tokens,
        "final_context_tokens": final_context_tokens,
        "duration_ms": duration_ms,
        "tool_use_count": tool_use_count,
        "status": status,
        "null_reason": null_reason,
    }


def _dedup_key(
    *,
    session_id: str | None,
    tool_use_id: str | None,
    entry_index: int,
    plan_digest: str,
    role_name: str,
    role_count: int | None,
) -> str:
    """The row's key. A payload with both ids is keyed by them, so a hook
    delivered twice writes one row. A payload without them is keyed by the
    role's spawn count, so its rows follow the gate's own counts."""
    if session_id and tool_use_id:
        return json.dumps(["ids", session_id, tool_use_id, entry_index], separators=(",", ":"))
    if role_count is None:
        raise ValueError("a payload without session_id and tool_use_id needs role_count")
    return json.dumps(["ordinal", plan_digest, role_name, role_count], separators=(",", ":"))


def record_spawns(
    state: Path,
    *,
    harness: str,
    tool: str,
    raw: str,
    entries: list[dict],
) -> None:
    """Record one or more matched spawns from a single hook call in one transaction."""
    if not entries:
        return
    state.mkdir(parents=True, exist_ok=True)
    fields = _extract(raw, harness, tool)
    recorded_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    skipped: list[str] = []

    with contextlib.closing(_connect(store_path(state))) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            ver = _check_version(conn)
            if ver == 0:
                conn.execute(_DDL_TABLE)
                conn.execute(_DDL_INDEX)
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            for entry in entries:
                plan_id = entry["plan_id"]
                digest = entry["digest"]
                role = entry["role"]
                entry_index = entry["entry_index"]
                role_count = entry.get("role_count")
                dedup_key = _dedup_key(
                    session_id=fields["session_id"],
                    tool_use_id=fields["tool_use_id"],
                    entry_index=entry_index,
                    plan_digest=digest,
                    role_name=str(role["name"]),
                    role_count=role_count,
                )
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO spawns (
                        dedup_key, plan_id, plan_digest, role_name, harness, tool,
                        entry_index, session_id, tool_use_id, agent_id, agent_type,
                        planned_model, resolved_model, planned_effort, effort,
                        last_input_tokens, last_output_tokens, last_cache_read_tokens,
                        last_cache_creation_tokens, final_context_tokens, duration_ms,
                        tool_use_count, status, null_reason, recorded_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        dedup_key,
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
                        fields["last_input_tokens"],
                        fields["last_output_tokens"],
                        fields["last_cache_read_tokens"],
                        fields["last_cache_creation_tokens"],
                        fields["final_context_tokens"],
                        fields["duration_ms"],
                        fields["tool_use_count"],
                        fields["status"],
                        fields["null_reason"],
                        recorded_at,
                    ),
                )
                # An ignored insert is the intended result for a repeated hook
                # with ids. With a count-based key it means the counts file
                # went backwards, and a real spawn has no row.
                if cursor.rowcount == 0 and not (fields["session_id"] and fields["tool_use_id"]):
                    skipped.append(
                        f"ledger row skipped for plan '{plan_id}' role '{role['name']}' count {role_count}: "
                        "that count already has a row (was the counts file reset?)"
                    )
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
    for message in skipped:
        log_error(state, message)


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
    role_count: int | None = None,
) -> None:
    """Record one matched spawn in the SQLite ledger."""
    record_spawns(
        state,
        harness=harness,
        tool=tool,
        raw=raw,
        entries=[
            {
                "plan_id": plan_id,
                "digest": digest,
                "role": role,
                "entry_index": entry_index,
                "role_count": role_count,
            }
        ],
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


def _nullable_max(values: list[int | None]) -> int | None:
    present = [v for v in values if v is not None]
    return max(present) if present else None


def _is_incomplete(row: sqlite3.Row) -> bool:
    return any(row[field] is None for field in _PAYLOAD_FIELDS)


def _aggregate(rows: list[sqlite3.Row]) -> dict:
    return {
        "spawns": len(rows),
        "resolved_models": sorted({r["resolved_model"] for r in rows if r["resolved_model"]}),
        "duration_ms": _nullable_sum([r["duration_ms"] for r in rows]),
        "tool_calls": _nullable_sum([r["tool_use_count"] for r in rows]),
        "final_context_tokens_max": _nullable_max([r["final_context_tokens"] for r in rows]),
        "spend_tokens": None,
        "spend_reason": SPEND_REASON,
        "incomplete": sum(1 for r in rows if _is_incomplete(r)),
    }


def events_path(state: Path) -> Path:
    return state / "trace-events.jsonl"


def fold_pending_events(state: Path) -> int:
    """Fold pending JSONL trace events emitted by fk-guard into trace.sqlite."""
    ev_path = events_path(state)
    if not ev_path.is_file():
        return 0
    state.mkdir(parents=True, exist_ok=True)
    lock_path = state / "trace-events.lock"
    folded = 0
    with lock_path.open("a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh, fcntl.LOCK_EX)
        try:
            if not ev_path.is_file():
                return 0
            lines = ev_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if not lines:
                ev_path.unlink(missing_ok=True)
                return 0
            remaining: list[str] = []
            corrupt: list[str] = []
            for idx, line in enumerate(lines, start=1):
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise ValueError("event is not a JSON object")
                except (ValueError, json.JSONDecodeError) as exc:
                    log_error(state, f"fold_pending_events line {idx} corrupt JSON quarantined: {exc}")
                    corrupt.append(line)
                    continue
                try:
                    record_spawns(
                        state,
                        harness=str(event.get("harness") or "claude"),
                        tool=str(event.get("tool") or ""),
                        raw=str(event.get("raw") or ""),
                        entries=list(event.get("entries") or []),
                    )
                    folded += 1
                except StoreVersionError:
                    raise
                except Exception as exc:
                    log_error(state, f"fold_pending_events line {idx} failed: {exc}")
                    remaining.append(line)
            if corrupt:
                with (state / "trace-events.bad.jsonl").open("a", encoding="utf-8") as bad_fh:
                    bad_fh.write("\n".join(corrupt) + "\n")
            if remaining:
                ev_path.write_text("\n".join(remaining) + "\n", encoding="utf-8")
            else:
                ev_path.unlink(missing_ok=True)
        finally:
            fcntl.flock(lock_fh, fcntl.LOCK_UN)
    return folded


def read_plan(state: Path, plan_id: str) -> dict:
    """Return aggregated per-role and total ledger metrics for plan_id."""
    fold_pending_events(state)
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
                SELECT role_name, agent_id, agent_type, resolved_model,
                       last_input_tokens, last_output_tokens,
                       last_cache_read_tokens, last_cache_creation_tokens,
                       final_context_tokens, duration_ms, tool_use_count, status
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

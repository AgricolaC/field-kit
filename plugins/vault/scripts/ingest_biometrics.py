#!/usr/bin/env python3
"""
ingest_biometrics —— Local-First Wearable Ingestion Engine.

Reads a Gadgetbridge SQLite export (Gadgetbridge auto-export, synced off-device)
and copies Xiaomi band activity, sleep, heart-beat and daily-summary samples
into .understory/biometrics.sqlite.

Source names mirror Gadgetbridge's own entities (GBDaoGenerator.java). Column
lookup is case- and underscore-insensitive. Every stored time column is integer
milliseconds UTC and named *_ts_ms; the per-column source unit is declared in
TABLE_MAP and verified against Gadgetbridge source (see
docs/specs/2026-11-27-biometrics-units-and-night-metrics-design.md §2.1).

biometrics.sqlite is a projection of the export: a schema change drops and
rebuilds it, never migrates rows.

Zero cloud dependencies: the Gadgetbridge export is a file already on disk;
nothing here makes a network call.

Usage:
    python3 ingest_biometrics.py --source /path/to/gadgetbridge_export.sqlite
    python3 ingest_biometrics.py --stats
    python3 ingest_biometrics.py --source ... --dry-run
"""

import argparse
import datetime
import hashlib
import re
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import biometrics_nights
import vault_root

SCHEMA_VERSION = 3  # 3: ingest_runs.rows_workouts, derived_meta

# Sleep-stage integer encoding, as decoded by Gadgetbridge's own
# SleepDetailsParser.decodeStage() before it ever reaches the DB.
STAGE_LABELS = {
    0: "NOT_SLEEP",
    1: "N/A",
    2: "DEEP_SLEEP",
    3: "LIGHT_SLEEP",
    4: "REM_SLEEP",
    5: "AWAKE",
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS activity_minute (
    ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    steps INTEGER,
    heart_rate INTEGER,
    raw_intensity INTEGER,
    raw_kind INTEGER,
    stress INTEGER,
    spo2 INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS sleep_sessions (
    onset_ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    wake_ts_ms INTEGER,
    is_awake INTEGER,
    total_duration_min INTEGER,
    deep_sleep_min INTEGER,
    light_sleep_min INTEGER,
    rem_sleep_min INTEGER,
    awake_min INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (onset_ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS sleep_stages (
    ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    stage INTEGER,
    stage_label TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS heart_pulse (
    ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS daily_summary (
    ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    tz_offset_min INTEGER,
    steps INTEGER,
    hr_resting INTEGER,
    hr_max INTEGER,
    hr_max_ts_ms INTEGER,
    hr_min INTEGER,
    hr_min_ts_ms INTEGER,
    hr_avg INTEGER,
    stress_avg INTEGER,
    stress_max INTEGER,
    stress_min INTEGER,
    calories INTEGER,
    spo2_max INTEGER,
    spo2_max_ts_ms INTEGER,
    spo2_min INTEGER,
    spo2_min_ts_ms INTEGER,
    spo2_avg INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS workouts (
    start_ts_ms INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    end_ts_ms INTEGER,
    activity_kind INTEGER,
    name TEXT,
    duration_min REAL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (start_ts_ms, device_id)
);

CREATE TABLE IF NOT EXISTS ingest_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_path TEXT NOT NULL,
    source_hash TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    rows_activity INTEGER DEFAULT 0,
    rows_sleep_sessions INTEGER DEFAULT 0,
    rows_sleep_stages INTEGER DEFAULT 0,
    rows_heart_pulse INTEGER DEFAULT 0,
    rows_daily_summary INTEGER DEFAULT 0,
    rows_workouts INTEGER DEFAULT 0
);

-- What the derived tables were last built from: source_hash, algo_version, pulse_stamp.
CREATE TABLE IF NOT EXISTS derived_meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

# Source units. "s"/"ms": epoch time, converted to ms UTC. "tz15": signed
# 15-minute blocks, converted to minutes. None: not a time column.
UNITS = (None, "s", "ms", "tz15")

# entity name (as in GBDaoGenerator.java) -> (dest table, dest col -> (source property, unit))
TABLE_MAP: Dict[str, Tuple[str, Dict[str, Tuple[str, Optional[str]]]]] = {
    "XiaomiActivitySample": ("activity_minute", {
        "ts_ms": ("timestamp", "s"), "device_id": ("deviceId", None),
        "steps": ("steps", None), "heart_rate": ("heartRate", None),
        "raw_intensity": ("rawIntensity", None), "raw_kind": ("rawKind", None),
        "stress": ("stress", None), "spo2": ("spo2", None),
    }),
    "XiaomiSleepTimeSample": ("sleep_sessions", {
        "onset_ts_ms": ("timestamp", "ms"), "device_id": ("deviceId", None),
        "wake_ts_ms": ("wakeupTime", "ms"), "is_awake": ("isAwake", None),
        "total_duration_min": ("totalDuration", None), "deep_sleep_min": ("deepSleepDuration", None),
        "light_sleep_min": ("lightSleepDuration", None), "rem_sleep_min": ("remSleepDuration", None),
        "awake_min": ("awakeDuration", None),
    }),
    "XiaomiSleepStageSample": ("sleep_stages", {
        "ts_ms": ("timestamp", "ms"), "device_id": ("deviceId", None), "stage": ("stage", None),
    }),
    "HeartPulseSample": ("heart_pulse", {
        "ts_ms": ("timestamp", "ms"), "device_id": ("deviceId", None),
    }),
    "XiaomiDailySummarySample": ("daily_summary", {
        "ts_ms": ("timestamp", "ms"), "device_id": ("deviceId", None),
        "tz_offset_min": ("timezone", "tz15"),
        "steps": ("steps", None), "hr_resting": ("hrResting", None),
        "hr_max": ("hrMax", None), "hr_max_ts_ms": ("hrMaxTs", "s"),
        "hr_min": ("hrMin", None), "hr_min_ts_ms": ("hrMinTs", "s"),
        "hr_avg": ("hrAvg", None), "stress_avg": ("stressAvg", None),
        "stress_max": ("stressMax", None), "stress_min": ("stressMin", None),
        "calories": ("calories", None),
        "spo2_max": ("spo2Max", None), "spo2_max_ts_ms": ("spo2MaxTs", "s"),
        "spo2_min": ("spo2Min", None), "spo2_min_ts_ms": ("spo2MinTs", "s"),
        "spo2_avg": ("spo2Avg", None),
    }),
    # Band workouts. startTime/endTime are greenDAO Date columns, persisted as epoch ms.
    "BaseActivitySummary": ("workouts", {
        "start_ts_ms": ("startTime", "ms"), "device_id": ("deviceId", None),
        "end_ts_ms": ("endTime", "ms"), "activity_kind": ("activityKind", None),
        "name": ("name", None),
    }),
}

# The first column of each map is the row's own time column (part of its primary key).
PRIMARY_TIME_COLUMN = {table: next(iter(cols)) for table, cols in TABLE_MAP.values()}


class UnitMapError(ValueError):
    """A time-like source column has no declared unit, or a unit is unknown."""


# Time-like source names, matched on token boundaries (camelCase or snake_case) so that
# plurals such as "beats" or "workouts" are not mistaken for "_ts" columns.


def _is_time_like(prop: str) -> bool:
    return bool(re.search(r"(?:^|_)(?:time|ts|timestamp|timezone)$", prop, re.IGNORECASE)
                or re.search(r"(?<=[a-z0-9])(?:Time|Ts|Timestamp|Timezone)$", prop))


def validate_unit_map(column_map: Dict[str, Tuple[str, Optional[str]]]) -> None:
    """Fail loudly on a time-like column without a unit; never pass time through unconverted."""
    for dest, (prop, unit) in column_map.items():
        if unit not in UNITS:
            raise UnitMapError(f"{dest}: unknown unit {unit!r}")
        if unit is None and (_is_time_like(prop) or dest.endswith("_ts_ms")):
            raise UnitMapError(f"{dest}: time column {prop!r} has no declared unit")


def convert(value, unit: Optional[str]):
    """Convert one source value to its stored form. 0 epoch values mean 'no reading'."""
    if value is None or unit is None:
        return value
    if unit == "tz15":
        return value * 15
    if value == 0:
        return None
    return value * 1000 if unit == "s" else value


def _normalize(name: str) -> str:
    return name.replace("_", "").lower()


def find_table(conn: sqlite3.Connection, entity_name: str) -> Optional[str]:
    """Case/underscore-insensitive lookup of a Gadgetbridge table by entity name."""
    target = _normalize(entity_name)
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    for (name,) in rows:
        if _normalize(name) == target:
            return name
    return None


def find_columns(conn: sqlite3.Connection, table: str, properties: List[str]) -> Dict[str, Optional[str]]:
    """Case/underscore-insensitive lookup of source columns for the given property names."""
    cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    lookup = {_normalize(c): c for c in cols}
    return {prop: lookup.get(_normalize(prop)) for prop in properties}


def db_path_for(vault: Path) -> Path:
    return vault / ".understory" / "biometrics.sqlite"


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Open biometrics.sqlite, dropping and rebuilding it when its schema version differs."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    has_tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    if version != SCHEMA_VERSION and has_tables:
        conn.close()
        for suffix in ("", "-wal", "-shm"):
            Path(f"{db_path}{suffix}").unlink(missing_ok=True)
        conn = sqlite3.connect(str(db_path))
    # Rollback journal, not WAL: no long-lived writer keeps -wal/-shm around, and a
    # mode=ro reader (telemetry_port.night_metrics) cannot open a WAL store without them.
    conn.execute("PRAGMA journal_mode=DELETE")
    conn.executescript(SCHEMA_SQL)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    conn.commit()
    return conn


def _ro_uri(path: Path) -> str:
    return Path(path).resolve().as_uri() + "?mode=ro"


def open_source(source_path: Path) -> sqlite3.Connection:
    return sqlite3.connect(_ro_uri(source_path), uri=True)


def copy_entity(src_conn: sqlite3.Connection, dst_conn: sqlite3.Connection,
                entity_name: str, dest_table: str,
                column_map: Dict[str, Tuple[str, Optional[str]]]) -> int:
    validate_unit_map(column_map)
    src_table = find_table(src_conn, entity_name)
    if not src_table:
        print(f"  skip {entity_name}: table not found in source", file=sys.stderr)
        return 0

    props = [prop for prop, _ in column_map.values()]
    resolved = find_columns(src_conn, src_table, props)
    missing = [prop for prop, col in resolved.items() if col is None]
    if missing:
        print(f"  skip {entity_name}: columns not found for {missing}", file=sys.stderr)
        return 0

    dest_cols = list(column_map.keys())
    units = [column_map[c][1] for c in dest_cols]
    src_cols = [resolved[column_map[c][0]] for c in dest_cols]
    rows = src_conn.execute(f"SELECT {', '.join(src_cols)} FROM {src_table}").fetchall()
    if not rows:
        return 0

    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    is_stage_table = dest_table == "sleep_stages"
    key_idx = dest_cols.index(PRIMARY_TIME_COLUMN[dest_table])
    insert_cols = dest_cols + (["stage_label"] if is_stage_table else []) + ["updated_at"]
    placeholders = ", ".join(["?"] * len(insert_cols))
    insert_sql = f"INSERT OR REPLACE INTO {dest_table} ({', '.join(insert_cols)}) VALUES ({placeholders})"

    payload = []
    dropped = 0
    for row in rows:
        values = [convert(v, u) for v, u in zip(row, units)]
        if values[key_idx] is None:
            dropped += 1
            continue
        if is_stage_table:
            values.append(STAGE_LABELS.get(values[dest_cols.index("stage")], "UNKNOWN"))
        values.append(now)
        payload.append(values)
    if dropped:
        print(f"  {entity_name}: dropped {dropped} rows with no timestamp", file=sys.stderr)

    dst_conn.executemany(insert_sql, payload)
    if dest_table == "workouts":
        dst_conn.execute("UPDATE workouts SET duration_min = (end_ts_ms - start_ts_ms) / 60000.0 "
                         "WHERE end_ts_ms IS NOT NULL")
    dst_conn.commit()
    return len(payload)


def _waking_day_resolver(vault: Path):
    """Pulse's Waking Day resolver when telemetry is installed, else None (calendar day).

    An unreadable activity.sqlite is reported on stderr and falls back to the calendar
    day for that night; the next ingest recomputes every row.
    """
    import telemetry_port
    if not telemetry_port.available():
        return None

    def resolve(ts_s: int) -> str:
        try:
            return telemetry_port.waking_day(vault, ts_s)
        except sqlite3.Error as exc:
            print(f"  warning: Waking Day unavailable ({exc}); using calendar day", file=sys.stderr)
            return datetime.date.fromtimestamp(ts_s).isoformat()

    return resolve


def _pulse_stamp(vault: Path) -> Optional[str]:
    """Fingerprint of Pulse wake-relevant events, so new taps refresh derived rows.
    None (always stale) when telemetry is missing or activity.sqlite is unreadable."""
    import telemetry_port
    if not telemetry_port.available():
        return "no-telemetry"
    try:
        return repr(telemetry_port.require("pulse_store").boundary_stamp(vault))
    except sqlite3.Error as exc:
        print(f"  warning: Pulse stamp unavailable ({exc}); derived rows will be recomputed", file=sys.stderr)
        return None


def _derived_meta(conn: sqlite3.Connection) -> Dict[str, str]:
    return dict(conn.execute("SELECT key, value FROM derived_meta").fetchall())


def derived_stale(conn: sqlite3.Connection, source_hash: str, pulse_stamp: Optional[str]) -> bool:
    """True unless both derived tables exist and were built from this export, this
    algorithm version and this state of Pulse's taps."""
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('night_sleep', 'night_physiology')")}
    if tables != {"night_sleep", "night_physiology"} or pulse_stamp is None:
        return True
    return _derived_meta(conn) != {"source_hash": source_hash, "algo_version": biometrics_nights.ALGO_VERSION,
                                   "pulse_stamp": pulse_stamp}


def _tap_source(vault: Path):
    """Read-only reader of Pulse Sleep/Awake taps (seconds), or None without activity.sqlite."""
    activity = vault / ".understory" / "activity.sqlite"
    if not activity.exists():
        return None

    def taps(lo_ms: int, hi_ms: int):
        try:
            conn = sqlite3.connect(_ro_uri(activity), uri=True)
            try:
                rows = conn.execute(
                    "SELECT event_ts, event_kind FROM point_events "
                    "WHERE event_kind IN ('sleep', 'awake') AND event_ts BETWEEN ? AND ?",
                    (lo_ms // 1000, hi_ms // 1000),
                ).fetchall()
            finally:
                conn.close()
        except sqlite3.Error as exc:
            print(f"  warning: Pulse taps unavailable ({exc}); tap offsets left NULL", file=sys.stderr)
            return [], []
        return ([t for t, k in rows if k == "sleep"], [t for t, k in rows if k == "awake"])

    return taps


def derive(conn: sqlite3.Connection, vault: Path, source_hash: str, pulse_stamp: Optional[str]) -> int:
    """Recompute the derived tables, then record what they were built from."""
    nights = biometrics_nights.recompute(conn, source_hash, waking_day=_waking_day_resolver(vault),
                                         taps=_tap_source(vault))
    conn.execute("DELETE FROM derived_meta")
    conn.executemany("INSERT INTO derived_meta (key, value) VALUES (?, ?)",
                     [("source_hash", source_hash), ("algo_version", biometrics_nights.ALGO_VERSION),
                      ("pulse_stamp", pulse_stamp if pulse_stamp is not None else "unavailable")])
    conn.commit()
    return nights


def _dry_run(src_conn: sqlite3.Connection) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for entity_name, (dest_table, column_map) in TABLE_MAP.items():
        validate_unit_map(column_map)
        src_table = find_table(src_conn, entity_name)
        counts[dest_table] = 0
        print(f"  would ingest {entity_name} -> {dest_table} "
              f"({'found: ' + src_table if src_table else 'NOT FOUND'})")
    return counts


def ingest(source_path: Path, vault: Path, dry_run: bool = False) -> Dict[str, int]:
    """Copy the export, then recompute the derived tables.

    --dry-run never opens biometrics.sqlite (opening it may rebuild it). A run is
    recorded in ingest_runs only after the derived tables are rebuilt, so a failed
    derive makes the next run start over instead of skipping.
    """
    source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    src_conn = open_source(source_path)
    if dry_run:
        try:
            return _dry_run(src_conn)
        finally:
            src_conn.close()

    dst_conn = get_connection(db_path_for(vault))
    counts: Dict[str, int] = {}
    try:
        stamp = _pulse_stamp(vault)
        last = dst_conn.execute(
            "SELECT source_hash FROM ingest_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if last and last[0] == source_hash:
            print("  unchanged since last ingest (same SHA-256); skipping copy")
            if derived_stale(dst_conn, source_hash, stamp):
                print(f"  derived tables stale; recomputed {derive(dst_conn, vault, source_hash, stamp)} nights")
            return counts

        for entity_name, (dest_table, column_map) in TABLE_MAP.items():
            counts[dest_table] = copy_entity(src_conn, dst_conn, entity_name, dest_table, column_map)
            print(f"  {entity_name} -> {dest_table}: {counts[dest_table]} rows")

        print(f"  derived: {derive(dst_conn, vault, source_hash, stamp)} nights")
        dst_conn.execute(
            """INSERT INTO ingest_runs
               (source_path, source_hash, imported_at,
                rows_activity, rows_sleep_sessions, rows_sleep_stages,
                rows_heart_pulse, rows_daily_summary, rows_workouts)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                str(source_path), source_hash,
                datetime.datetime.now(datetime.timezone.utc).isoformat(),
                counts.get("activity_minute", 0), counts.get("sleep_sessions", 0),
                counts.get("sleep_stages", 0), counts.get("heart_pulse", 0),
                counts.get("daily_summary", 0), counts.get("workouts", 0),
            ),
        )
        dst_conn.commit()
    finally:
        src_conn.close()
        dst_conn.close()

    return counts


def print_stats(vault: Path) -> None:
    db_path = db_path_for(vault)
    if not db_path.exists():
        print("No biometrics.sqlite yet — run with --source first.")
        return
    conn = sqlite3.connect(str(db_path))
    try:
        for table, ts_col in PRIMARY_TIME_COLUMN.items():
            count, min_ts, max_ts = conn.execute(
                f"SELECT COUNT(*), MIN({ts_col}), MAX({ts_col}) FROM {table}"
            ).fetchone()
            print(f"{table}: {count} rows ({ts_col} range {min_ts} - {max_ts})")
        last_run = conn.execute(
            "SELECT source_path, imported_at FROM ingest_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if last_run:
            print(f"last ingest: {last_run[0]} at {last_run[1]}")
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest a Gadgetbridge SQLite export into .understory/biometrics.sqlite.")
    parser.add_argument("--source", type=str, help="Path to the Gadgetbridge SQLite export pulled off-device.")
    parser.add_argument("--vault", type=str, help="Path to Obsidian vault root (auto-detected if omitted).")
    parser.add_argument("--stats", action="store_true", help="Print row counts and timestamp ranges, then exit.")
    parser.add_argument("--dry-run", action="store_true", help="Report which entities/tables would be ingested without writing.")
    args = parser.parse_args()

    vault = vault_root.require(explicit=args.vault, fallback_to_global=True)

    if args.stats:
        print_stats(vault)
        return 0

    if not args.source:
        parser.error("--source is required unless --stats is given")

    source_path = Path(args.source).expanduser().resolve()
    if not source_path.exists():
        print(f"Source not found: {source_path}", file=sys.stderr)
        return 1

    print(f"Ingesting {source_path} into {db_path_for(vault)}")
    ingest(source_path, vault, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())

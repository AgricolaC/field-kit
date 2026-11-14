#!/usr/bin/env python3
"""
ingest_biometrics —— Local-First Wearable Ingestion Engine.

Reads a Gadgetbridge SQLite export (pulled off-device via `adb` or the
in-app Data Export) and copies Xiaomi Mi Band activity, sleep, heart-rate
and daily-summary samples into .understory/biometrics.sqlite.

Mirrors Gadgetbridge's own entity/column names 1:1 (see GBDaoGenerator.java
in the Gadgetbridge repo) rather than inventing a schema, so the mapping
stays legible against the upstream source. Column lookup is case- and
underscore-insensitive because greenDAO's exact generated naming was not
independently re-verified against a live export at write time.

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
import sqlite3
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import vault_root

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
    timestamp INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    steps INTEGER,
    heart_rate INTEGER,
    raw_intensity INTEGER,
    raw_kind INTEGER,
    stress INTEGER,
    spo2 INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (timestamp, device_id)
);

CREATE TABLE IF NOT EXISTS sleep_sessions (
    timestamp INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    wakeup_time INTEGER,
    is_awake INTEGER,
    total_duration_min INTEGER,
    deep_sleep_min INTEGER,
    light_sleep_min INTEGER,
    rem_sleep_min INTEGER,
    awake_min INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (timestamp, device_id)
);

CREATE TABLE IF NOT EXISTS sleep_stages (
    timestamp INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    stage INTEGER,
    stage_label TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (timestamp, device_id)
);

CREATE TABLE IF NOT EXISTS heart_pulse (
    timestamp INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (timestamp, device_id)
);

CREATE TABLE IF NOT EXISTS daily_summary (
    timestamp INTEGER NOT NULL,
    device_id INTEGER NOT NULL,
    steps INTEGER,
    hr_resting INTEGER,
    hr_max INTEGER,
    hr_min INTEGER,
    hr_avg INTEGER,
    stress_avg INTEGER,
    stress_max INTEGER,
    stress_min INTEGER,
    calories INTEGER,
    spo2_max INTEGER,
    spo2_min INTEGER,
    spo2_avg INTEGER,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (timestamp, device_id)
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
    rows_daily_summary INTEGER DEFAULT 0
);
"""

# entity name (as in GBDaoGenerator.java) -> (dest table, column map: dest col -> source property)
TABLE_MAP: Dict[str, Tuple[str, Dict[str, str]]] = {
    "XiaomiActivitySample": ("activity_minute", {
        "timestamp": "timestamp", "device_id": "deviceId",
        "steps": "steps", "heart_rate": "heartRate",
        "raw_intensity": "rawIntensity", "raw_kind": "rawKind",
        "stress": "stress", "spo2": "spo2",
    }),
    "XiaomiSleepTimeSample": ("sleep_sessions", {
        "timestamp": "timestamp", "device_id": "deviceId",
        "wakeup_time": "wakeupTime", "is_awake": "isAwake",
        "total_duration_min": "totalDuration", "deep_sleep_min": "deepSleepDuration",
        "light_sleep_min": "lightSleepDuration", "rem_sleep_min": "remSleepDuration",
        "awake_min": "awakeDuration",
    }),
    "XiaomiSleepStageSample": ("sleep_stages", {
        "timestamp": "timestamp", "device_id": "deviceId", "stage": "stage",
    }),
    "HeartPulseSample": ("heart_pulse", {
        "timestamp": "timestamp", "device_id": "deviceId",
    }),
    "XiaomiDailySummarySample": ("daily_summary", {
        "timestamp": "timestamp", "device_id": "deviceId",
        "steps": "steps", "hr_resting": "hrResting", "hr_max": "hrMax",
        "hr_min": "hrMin", "hr_avg": "hrAvg", "stress_avg": "stressAvg",
        "stress_max": "stressMax", "stress_min": "stressMin", "calories": "calories",
        "spo2_max": "spo2Max", "spo2_min": "spo2Min", "spo2_avg": "spo2Avg",
    }),
}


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
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def open_source(source_path: Path) -> sqlite3.Connection:
    uri = f"file:{source_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def copy_entity(src_conn: sqlite3.Connection, dst_conn: sqlite3.Connection,
                 entity_name: str, dest_table: str, column_map: Dict[str, str]) -> int:
    src_table = find_table(src_conn, entity_name)
    if not src_table:
        print(f"  skip {entity_name}: table not found in source", file=sys.stderr)
        return 0

    resolved = find_columns(src_conn, src_table, list(column_map.values()))
    missing = [prop for prop, col in resolved.items() if col is None]
    if missing:
        print(f"  skip {entity_name}: columns not found for {missing}", file=sys.stderr)
        return 0

    dest_cols = list(column_map.keys())
    src_cols = [resolved[column_map[c]] for c in dest_cols]
    select_sql = f"SELECT {', '.join(src_cols)} FROM {src_table}"
    rows = src_conn.execute(select_sql).fetchall()
    if not rows:
        return 0

    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    is_stage_table = dest_table == "sleep_stages"
    placeholders = ", ".join(["?"] * (len(dest_cols) + (1 if is_stage_table else 0) + 1))
    insert_cols = dest_cols + (["stage_label"] if is_stage_table else []) + ["updated_at"]
    insert_sql = f"INSERT OR REPLACE INTO {dest_table} ({', '.join(insert_cols)}) VALUES ({placeholders})"

    payload = []
    for row in rows:
        values = list(row)
        if is_stage_table:
            stage_idx = dest_cols.index("stage")
            values.append(STAGE_LABELS.get(values[stage_idx], "UNKNOWN"))
        values.append(now)
        payload.append(values)

    dst_conn.executemany(insert_sql, payload)
    dst_conn.commit()
    return len(payload)


def ingest(source_path: Path, vault: Path, dry_run: bool = False) -> Dict[str, int]:
    source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    src_conn = open_source(source_path)
    dst_conn = get_connection(db_path_for(vault))

    counts: Dict[str, int] = {}
    try:
        for entity_name, (dest_table, column_map) in TABLE_MAP.items():
            if dry_run:
                src_table = find_table(src_conn, entity_name)
                counts[dest_table] = 0
                print(f"  would ingest {entity_name} -> {dest_table} "
                      f"({'found: ' + src_table if src_table else 'NOT FOUND'})")
                continue
            counts[dest_table] = copy_entity(src_conn, dst_conn, entity_name, dest_table, column_map)
            print(f"  {entity_name} -> {dest_table}: {counts[dest_table]} rows")

        if not dry_run:
            dst_conn.execute(
                """INSERT INTO ingest_runs
                   (source_path, source_hash, imported_at,
                    rows_activity, rows_sleep_sessions, rows_sleep_stages,
                    rows_heart_pulse, rows_daily_summary)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(source_path), source_hash,
                    datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    counts.get("activity_minute", 0), counts.get("sleep_sessions", 0),
                    counts.get("sleep_stages", 0), counts.get("heart_pulse", 0),
                    counts.get("daily_summary", 0),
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
        for table in ("activity_minute", "sleep_sessions", "sleep_stages", "heart_pulse", "daily_summary"):
            count, min_ts, max_ts = conn.execute(
                f"SELECT COUNT(*), MIN(timestamp), MAX(timestamp) FROM {table}"
            ).fetchone()
            print(f"{table}: {count} rows (timestamp range {min_ts} - {max_ts})")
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

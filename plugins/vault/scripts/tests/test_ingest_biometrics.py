#!/usr/bin/env python3
"""
test_ingest_biometrics.py —— Unit tests for Gadgetbridge export ingestion.
Verifies unit conversion to integer milliseconds UTC, schema rebuilds, and that
an unchanged export is skipped while a changed one is ingested again.
"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from unittest import mock

import biometrics_nights
from ingest_biometrics import SCHEMA_VERSION, UnitMapError, db_path_for, ingest, validate_unit_map

DAY_MS = 1764111600000  # a millisecond timestamp
DAY_S = DAY_MS // 1000


def _make_export(path: Path, steps: int) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS XIAOMI_DAILY_SUMMARY_SAMPLE ("
        "TIMESTAMP INTEGER, DEVICE_ID INTEGER, TIMEZONE INTEGER, STEPS INTEGER, HR_RESTING INTEGER,"
        "HR_MAX INTEGER, HR_MAX_TS INTEGER, HR_MIN INTEGER, HR_MIN_TS INTEGER, HR_AVG INTEGER,"
        "STRESS_AVG INTEGER, STRESS_MAX INTEGER, STRESS_MIN INTEGER, CALORIES INTEGER,"
        "SPO2_MAX INTEGER, SPO2_MAX_TS INTEGER, SPO2_MIN INTEGER, SPO2_MIN_TS INTEGER, SPO2_AVG INTEGER)"
    )
    conn.execute("DELETE FROM XIAOMI_DAILY_SUMMARY_SAMPLE")
    conn.execute(
        "INSERT INTO XIAOMI_DAILY_SUMMARY_SAMPLE VALUES "
        "(?, 1, 4, ?, 60, 150, ?, 50, ?, 70, 30, 80, 10, 2000, 99, 0, 92, 0, 96)",
        (DAY_MS, steps, DAY_S + 3600, DAY_S + 7200),
    )
    conn.commit()
    conn.close()


def _add_activity_and_stages(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE XIAOMI_ACTIVITY_SAMPLE (TIMESTAMP INTEGER, DEVICE_ID INTEGER, STEPS INTEGER,"
        " HEART_RATE INTEGER, RAW_INTENSITY INTEGER, RAW_KIND INTEGER, STRESS INTEGER, SPO2 INTEGER)"
    )
    conn.execute("INSERT INTO XIAOMI_ACTIVITY_SAMPLE VALUES (?, 1, 10, 60, 5, 1, 20, 0)", (DAY_S,))
    conn.execute("CREATE TABLE XIAOMI_SLEEP_STAGE_SAMPLE (TIMESTAMP INTEGER, DEVICE_ID INTEGER, STAGE INTEGER)")
    conn.execute("INSERT INTO XIAOMI_SLEEP_STAGE_SAMPLE VALUES (?, 1, 3)", (DAY_MS,))
    conn.commit()
    conn.close()


def _query(vault: Path, sql: str):
    conn = sqlite3.connect(str(db_path_for(vault)))
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


class TestIngestBiometrics(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.vault = self.root / "vault"
        self.vault.mkdir()
        self.source = self.root / "gb_export.db"

    def tearDown(self):
        self._tmp.cleanup()

    def test_unchanged_export_is_skipped(self):
        _make_export(self.source, steps=1000)
        first = ingest(self.source, self.vault)
        self.assertEqual(first.get("daily_summary"), 1)

        second = ingest(self.source, self.vault)
        self.assertEqual(second, {})
        self.assertEqual(_query(self.vault, "SELECT COUNT(*) FROM ingest_runs"), [(1,)])

    def test_changed_export_is_ingested_again(self):
        _make_export(self.source, steps=1000)
        ingest(self.source, self.vault)

        _make_export(self.source, steps=2000)
        counts = ingest(self.source, self.vault)
        self.assertEqual(counts.get("daily_summary"), 1)
        self.assertEqual(_query(self.vault, "SELECT COUNT(*) FROM ingest_runs"), [(2,)])

    def test_mixed_units_become_ms(self):
        _make_export(self.source, steps=1000)
        _add_activity_and_stages(self.source)
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT ts_ms FROM activity_minute"), [(DAY_MS,)])
        self.assertEqual(_query(self.vault, "SELECT ts_ms FROM sleep_stages"), [(DAY_MS,)])

    def test_daily_summary_mixed_columns(self):
        _make_export(self.source, steps=1000)
        ingest(self.source, self.vault)
        rows = _query(self.vault, "SELECT ts_ms, hr_max_ts_ms, hr_min_ts_ms, spo2_min_ts_ms, tz_offset_min FROM daily_summary")
        # SPO2_MIN_TS = 0 means "no reading": stored as NULL, not as the epoch.
        self.assertEqual(rows, [(DAY_MS, DAY_MS + 3_600_000, DAY_MS + 7_200_000, None, 60)])

    def test_old_schema_is_rebuilt(self):
        db = db_path_for(self.vault)
        db.parent.mkdir(parents=True)
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE activity_minute (timestamp INTEGER, device_id INTEGER)")
        conn.execute("INSERT INTO activity_minute VALUES (1, 1)")
        conn.commit()
        conn.close()

        _make_export(self.source, steps=1000)
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "PRAGMA user_version"), [(SCHEMA_VERSION,)])
        cols = [r[1] for r in _query(self.vault, "PRAGMA table_info(activity_minute)")]
        self.assertIn("ts_ms", cols)
        self.assertNotIn("timestamp", cols)

    def test_workouts_copied_with_duration(self):
        _make_export(self.source, steps=1000)
        conn = sqlite3.connect(str(self.source))
        conn.execute(
            "CREATE TABLE BASE_ACTIVITY_SUMMARY (_id INTEGER PRIMARY KEY, NAME TEXT, START_TIME INTEGER,"
            " END_TIME INTEGER, ACTIVITY_KIND INTEGER, DEVICE_ID INTEGER, USER_ID INTEGER, SUMMARY_DATA TEXT)"
        )
        conn.execute("INSERT INTO BASE_ACTIVITY_SUMMARY VALUES (1, 'Run', ?, ?, 16, 1, 1, '{}')",
                     (DAY_MS, DAY_MS + 50 * 60_000))
        conn.commit()
        conn.close()
        counts = ingest(self.source, self.vault)
        self.assertEqual(counts.get("workouts"), 1)
        self.assertEqual(_query(self.vault, "SELECT rows_workouts FROM ingest_runs"), [(1,)])
        self.assertEqual(_query(self.vault, "SELECT start_ts_ms, end_ts_ms, activity_kind, name, duration_min FROM workouts"),
                         [(DAY_MS, DAY_MS + 3_000_000, 16, "Run", 50.0)])

    def test_empty_workout_table_is_fine(self):
        _make_export(self.source, steps=1000)
        conn = sqlite3.connect(str(self.source))
        conn.execute("CREATE TABLE BASE_ACTIVITY_SUMMARY (_id INTEGER PRIMARY KEY, NAME TEXT, START_TIME INTEGER,"
                     " END_TIME INTEGER, ACTIVITY_KIND INTEGER, DEVICE_ID INTEGER)")
        conn.commit()
        conn.close()
        counts = ingest(self.source, self.vault)
        self.assertEqual(counts.get("workouts"), 0)

    def _add_sleep(self):
        conn = sqlite3.connect(str(self.source))
        conn.execute("CREATE TABLE XIAOMI_SLEEP_TIME_SAMPLE (TIMESTAMP INTEGER, DEVICE_ID INTEGER, WAKEUP_TIME INTEGER,"
                     " IS_AWAKE INTEGER, TOTAL_DURATION INTEGER, DEEP_SLEEP_DURATION INTEGER,"
                     " LIGHT_SLEEP_DURATION INTEGER, REM_SLEEP_DURATION INTEGER, AWAKE_DURATION INTEGER)")
        conn.execute("INSERT INTO XIAOMI_SLEEP_TIME_SAMPLE VALUES (?, 1, ?, 0, 5, 0, 5, 0, 0)",
                     (DAY_MS, DAY_MS + 300_000))
        conn.execute("CREATE TABLE XIAOMI_SLEEP_STAGE_SAMPLE (TIMESTAMP INTEGER, DEVICE_ID INTEGER, STAGE INTEGER)")
        conn.execute("INSERT INTO XIAOMI_SLEEP_STAGE_SAMPLE VALUES (?, 1, 3)", (DAY_MS,))
        conn.commit()
        conn.close()

    def test_ingest_populates_night_sleep(self):
        _make_export(self.source, steps=1000)
        self._add_sleep()
        ingest(self.source, self.vault)
        rows = _query(self.vault, "SELECT onset_ts_ms, total_sleep_min, efficiency FROM night_sleep")
        self.assertEqual(rows, [(DAY_MS, 5.0, 1.0)])

    def test_algo_change_recomputes_unchanged_export(self):
        _make_export(self.source, steps=1000)
        self._add_sleep()
        ingest(self.source, self.vault)
        conn = sqlite3.connect(str(db_path_for(self.vault)))
        conn.execute("UPDATE night_sleep SET total_sleep_min = -1")
        conn.execute("UPDATE derived_meta SET value = 'old' WHERE key = 'algo_version'")
        conn.commit()
        conn.close()
        self.assertEqual(ingest(self.source, self.vault), {})  # copy skipped
        self.assertEqual(_query(self.vault, "SELECT total_sleep_min FROM night_sleep"), [(5.0,)])

    def test_pulse_taps_joined_read_only(self):
        _make_export(self.source, steps=1000)
        self._add_sleep()
        import pulse_store
        pulse_store.initialize(self.vault)
        activity = pulse_store.db_path(self.vault)
        conn = sqlite3.connect(str(activity))
        conn.execute("INSERT INTO point_events (event_ts, source, event_kind, waking_day) VALUES (?, 't', 'sleep', 'd')",
                     (DAY_S - 600,))
        conn.commit()
        conn.close()
        before = activity.read_bytes()
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT tap_to_onset_min, wake_to_tap_min FROM night_sleep"), [(10.0, None)])
        self.assertEqual(activity.read_bytes(), before)

    def test_read_only_reader_after_ingest(self):
        """No long-lived writer keeps WAL files around, so the store must not be in WAL mode:
        a mode=ro reader (telemetry_port.night_metrics) cannot open a WAL store without -shm."""
        _make_export(self.source, steps=1000)
        self._add_sleep()
        ingest(self.source, self.vault)
        conn = sqlite3.connect(f"file:{db_path_for(self.vault)}?mode=ro", uri=True)
        try:
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0], "delete")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM night_sleep").fetchone()[0], 1)
        finally:
            conn.close()

    def test_unreadable_activity_store_leaves_taps_null(self):
        _make_export(self.source, steps=1000)
        self._add_sleep()
        activity = self.vault / ".understory" / "activity.sqlite"
        activity.parent.mkdir(parents=True, exist_ok=True)
        activity.write_bytes(b"not a database")
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT tap_to_onset_min FROM night_sleep"), [(None,)])

    def test_derive_failure_does_not_record_the_run(self):
        """Review B3: a failed derive must not leave a recorded run that makes the next run skip."""
        _make_export(self.source, steps=1000)
        self._add_sleep()
        with mock.patch.object(biometrics_nights, "recompute", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT COUNT(*) FROM ingest_runs"), [(0,)])
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT COUNT(*) FROM night_sleep"), [(1,)])

    def test_derived_from_another_export_is_stale(self):
        _make_export(self.source, steps=1000)
        self._add_sleep()
        ingest(self.source, self.vault)
        conn = sqlite3.connect(str(db_path_for(self.vault)))
        conn.execute("UPDATE derived_meta SET value = 'other' WHERE key = 'source_hash'")
        conn.execute("DELETE FROM night_sleep")
        conn.commit()
        conn.close()
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT COUNT(*) FROM night_sleep"), [(1,)])

    def test_new_pulse_tap_refreshes_unchanged_export(self):
        """Review A9: tapping Awake after the export synced must reach the derived row on the next run."""
        import pulse_store
        pulse_store.initialize(self.vault)
        _make_export(self.source, steps=1000)
        self._add_sleep()
        ingest(self.source, self.vault)
        self.assertEqual(_query(self.vault, "SELECT wake_to_tap_min FROM night_sleep"), [(None,)])
        pulse_store.point(self.vault, DAY_S + 300 + 600, "awake")
        self.assertEqual(ingest(self.source, self.vault), {})
        self.assertEqual(_query(self.vault, "SELECT wake_to_tap_min FROM night_sleep"), [(10.0,)])

    def test_dry_run_writes_nothing(self):
        """Review B4: --dry-run must not rebuild or create biometrics.sqlite."""
        _make_export(self.source, steps=1000)
        ingest(self.source, self.vault, dry_run=True)
        self.assertFalse(db_path_for(self.vault).exists())
        db = db_path_for(self.vault)
        db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE activity_minute (timestamp INTEGER, device_id INTEGER)")
        conn.execute("INSERT INTO activity_minute VALUES (12345, 1)")
        conn.commit()
        conn.close()
        ingest(self.source, self.vault, dry_run=True)
        self.assertEqual(_query(self.vault, "SELECT timestamp FROM activity_minute"), [(12345,)])

    def test_unmapped_time_column_fails(self):
        for dest, prop in (("wake_ts_ms", "wakeupTime"), ("hr_min_ts_ms", "hrMinTs"), ("x", "timestamp"),
                           ("y", "start_time"), ("z", "hr_min_ts"), ("tz", "timezone")):
            with self.assertRaises(UnitMapError, msg=prop):
                validate_unit_map({dest: (prop, None)})
        validate_unit_map({"steps": ("steps", None), "ts_ms": ("timestamp", "s")})

    def test_plural_columns_are_not_time(self):
        """Review A7: 'beats', 'counts', 'points', 'workouts' end in 'ts' but are not time columns."""
        validate_unit_map({w: (w, None) for w in ("beats", "counts", "points", "workouts", "heartRate")})


if __name__ == "__main__":
    unittest.main()

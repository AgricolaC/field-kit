"""Tests for voice_sessions storage (schema v2) and debrief voice CLI."""
import contextlib
import datetime as dt
import importlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pulse_store as store

DAY = '2026-11-12'


def ts(hour, day=DAY):
    return int(dt.datetime.fromisoformat(f'{day}T{hour}:00:00').timestamp())


class VoiceSessionSchemaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)

    def test_v1_store_migrates_to_v2_and_keeps_rows(self):
        store.initialize(self.v)
        with store.writer(self.v) as db:
            db.execute('DROP TABLE IF EXISTS voice_sessions')
            db.execute('PRAGMA user_version=1')
            db.execute(
                'INSERT INTO debrief_metrics VALUES(?,?,?,?,?)',
                (DAY, 2, 120, 1, ts('09')),
            )
        store.initialize(self.v)
        with store.existing(store.db_path(self.v)) as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            rows = [dict(r) for r in db.execute('SELECT * FROM debrief_metrics')]
        self.assertEqual(version, 2)
        self.assertIn('voice_sessions', tables)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['waking_day'], DAY)
        self.assertEqual(rows[0]['passes_to_freeze'], 2)

        # Idempotent re-initialization at v2
        store.initialize(self.v)
        with store.existing(store.db_path(self.v)) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 2)
            self.assertEqual(len(db.execute('SELECT * FROM debrief_metrics').fetchall()), 1)

    def test_future_version_is_rejected(self):
        store.initialize(self.v)
        with store.writer(self.v) as db:
            db.execute('PRAGMA user_version=3')
        with self.assertRaises(ValueError) as ctx:
            store.initialize(self.v)
        self.assertIn('3', str(ctx.exception))

    def test_snapshot_lists_voice_sessions(self):
        store.initialize(self.v)
        self.assertEqual(store.snapshot(self.v)['voice_sessions'], [])

    def test_relabel_leaves_voice_sessions_untouched(self):
        store.initialize(self.v)
        store.point(self.v, ts('08', '2026-11-13'), 'awake', source='cli')
        created = ts('10', '2026-11-13')
        with store.writer(self.v) as db:
            db.execute(
                'INSERT INTO voice_sessions(waking_day,surface,voice,peak_level,fun,flags,praise,cast_offered,cast_rank,created_ts) '
                'VALUES(?,?,?,?,?,?,?,?,?,?)',
                (DAY, 'wake', 'abi', 2, 4, 1, 0, '["abi","biographer","narrator"]', 1, created),
            )
        before = store.snapshot(self.v)['voice_sessions']
        store.relabel_waking_days(self.v, apply=True)
        after = store.snapshot(self.v)['voice_sessions']
        self.assertEqual(after, before)

"""Acceptance regressions for ADR-0037's verified defects."""
import contextlib
import datetime as dt
import sqlite3
import tempfile
import unittest
from pathlib import Path

import horizon
import telemetry_sync
from study import ledger


class PulseDefectTests(unittest.TestCase):
    def test_unbooked_targets_are_not_hard_deadlines_but_dated_milestones_remain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for status in ('aspirational', 'unbooked', 'booked'):
                (root / f'{status}.md').write_text(f'---\nstatus: active\nsitting-status: {status}\ntarget-date: 2026-11-18\nmilestones:\n  - {{date: 2026-11-12, event: Sitting}}\n---\n')
            out = horizon.scan_horizon(root, reference_date=dt.date(2026, 11, 13))
            self.assertEqual([r['rel_path'] for r in out['deadlines']], ['booked.md'])
            # sitting-status governs only the target-date; a dated milestone such as
            # purchasing the exam seat stays a real commitment on aspirational pursuits.
            self.assertEqual(sorted(r['rel_path'] for r in out['milestones']), ['aspirational.md', 'booked.md', 'unbooked.md'])
            self.assertEqual({r['rel_path']: r['aspirational_target'] for r in out['milestones']},
                             {'aspirational.md': True, 'unbooked.md': True, 'booked.md': False})

    def test_empty_biometrics_remain_unknown_on_repeated_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '40_Journal').mkdir()
            note = root / '40_Journal/2026-10-26.md'
            note.write_text('---\ndate: 2026-10-26\nbiometrics:\n  wake-time: \n  sleep-time: \n  sleep-duration-hours: \n---\n')
            parsed = telemetry_sync.parse_daily_note(note)
            for field in ('wake_time', 'sleep_time', 'sleep_duration_hours'):
                self.assertIsNone(parsed[field])
            for _ in range(2):
                telemetry_sync.sync_vault(root)
            with contextlib.closing(sqlite3.connect(root / '.understory/telemetry.sqlite')) as db:
                self.assertEqual(db.execute('SELECT wake_time,sleep_time,sleep_duration_hours FROM daily_summary').fetchone(), (None, None, None))

    def test_abandoned_cards_cap_effective_time_and_preserve_raw_latency(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = sqlite3.connect(Path(tmp) / 'srs.sqlite')
            db.row_factory = sqlite3.Row
            db.executescript('CREATE TABLE srs_cards(card_id TEXT, kind TEXT, deck TEXT); CREATE TABLE srs_reviews(card_id TEXT, review_timestamp INTEGER, review_latency_ms INTEGER);')
            db.execute("INSERT INTO srs_cards VALUES('c','card','D')")
            values = [20000] * 5 + [5040000, 3936000]
            db.executemany("INSERT INTO srs_reviews VALUES('c',100,?)", [(v,) for v in values])
            class Store:
                get_connection = lambda self: contextlib.nullcontext(db)
            result = ledger.retrieval_actuals(Store(), 0, 200)
            self.assertLessEqual(result['minutes'], 11.7)
            self.assertEqual(result['effective_minutes'], 11.7)
            self.assertEqual(result['capped_reviews_count'], 2)
            self.assertEqual([r[0] for r in db.execute('SELECT review_latency_ms FROM srs_reviews')], values)
            db.close()

    def test_life_interview_uses_wake_contract(self):
        skill = (Path(__file__).parents[2] / 'skills/life-interview/SKILL.md').read_text()
        for forbidden in ('p-norm', '$p$-norm', '\\gamma_d', 'ADR 0020', '23:00', '08:00', '13:30', '~90 seconds', 'capacity: {'):
            self.assertNotIn(forbidden, skill)
        for required in ('Turn 1', 'Contradiction', 'Rationalization Ledger', 'Question Bank', 'Rest Declaration', 'confirmed_at', 'passes-to-freeze'):
            self.assertIn(required, skill)

    def test_explicit_null_biometrics_remain_unknown_after_code_prefill(self):
        parsed=telemetry_sync.parse_daily_note('---\nbiometrics:\n  wake-time: null\n  sleep-time: null\n  sleep-duration-hours: null\n---\n')
        self.assertIsNone(parsed['wake_time'])
        self.assertIsNone(parsed['sleep_time'])

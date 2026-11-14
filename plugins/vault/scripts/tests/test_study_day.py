"""study_cli.py day: study counts for a Waking Day come from the databases."""
import contextlib
import datetime as dt
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pulse_store
import study_cli
from srs.db import SpacedRepetitionStore
from study import store as study_store


def ts(text):
    return int(dt.datetime.fromisoformat(text).timestamp())


class StudyDayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.vault = Path(self.tmp.name)
        (self.vault / '.obsidian').mkdir()
        self.store = SpacedRepetitionStore(self.vault / '.understory' / 'srs.sqlite')
        self.store.init_db()
        study_store.ensure_study_schema(self.store)
        with self.store.get_connection() as db:
            for card_id, kind in (('c1', 'card'), ('c2', 'card'), ('k1', 'concept'), ('p1', 'problem')):
                db.execute("INSERT INTO srs_cards(card_id,doc_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,due_timestamp,created_at,updated_at,kind) "
                           "VALUES(?,?,?,?,?,?,?,5,1,1,0,0,0,?)", (card_id, 'n.md', 'd', 'text', 'q', 'a', 'h', kind))
            db.commit()
        pulse_store.initialize(self.vault)
        # The operator woke at 17:00 on 11-13 and slept after 03:00 on 11-14: one Waking Day.
        pulse_store.point(self.vault, ts('2026-11-13T17:00:00'), 'awake')
        pulse_store.point(self.vault, ts('2026-11-14T17:30:00'), 'awake')

    def review(self, card, when, latency_ms, rating=3):
        with self.store.get_connection() as db:
            db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty) "
                       "VALUES(?,?,?,0,1,?,1,2,5,5)", (card, rating, ts(when), latency_ms))
            db.commit()

    def grade(self, card, when, status='committed', session='s1'):
        with self.store.get_connection() as db:
            db.execute("INSERT INTO study_grades(session_id,card_id,grader,rating,rationale,status,created_ts) VALUES(?,?,?,?,?,?,?)",
                       (session, card, 'self', 3, 'r', status, ts(when)))
            db.commit()

    def run_day(self, date):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(study_cli.main(['day', '--vault', str(self.vault), '--date', date, '--json']), 0)
        return json.loads(out.getvalue())

    def test_counts_reviews_items_and_minutes_for_the_waking_day_not_the_calendar_day(self):
        self.review('c1', '2026-11-13T18:00:00', 10_000)
        self.review('c1', '2026-11-13T18:05:00', 20_000)
        self.review('k1', '2026-11-14T01:30:00', 120_000)   # after midnight, same Waking Day
        self.review('p1', '2026-11-14T02:00:00', 900_000)   # abandoned for 15 min: capped at 300 s
        self.review('c2', '2026-11-14T18:00:00', 5_000)     # next Waking Day
        self.grade('c1', '2026-11-13T18:00:00')
        self.grade('k1', '2026-11-14T01:30:00', status='pending', session='s2')
        before = (self.vault / '.understory' / 'srs.sqlite').stat().st_mtime_ns
        day = self.run_day('2026-11-13')
        self.assertEqual(day['date'], '2026-11-13')
        self.assertEqual(day['reviews'], 4)
        self.assertEqual(day['items'], {'card': 1, 'concept': 1, 'problem': 1})
        self.assertEqual(day['reviews_by_kind'], {'card': 2, 'concept': 1, 'problem': 1})
        self.assertEqual(day['minutes'], round((10 + 20 + 120 + 300) / 60, 1))
        self.assertEqual(day['capped_reviews'], 1)
        self.assertEqual(day['grades'], {'committed': 1, 'pending': 1})
        self.assertEqual(day['sessions'], ['s1', 's2'])
        other = self.run_day('2026-11-14')
        self.assertEqual((other['reviews'], other['items']), (1, {'card': 1, 'concept': 0, 'problem': 0}))
        self.assertEqual((self.vault / '.understory' / 'srs.sqlite').stat().st_mtime_ns, before)  # read-only

    def test_missing_store_reads_as_zero_without_creating_it(self):
        empty = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(empty, True))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            study_cli.main(['day', '--vault', str(empty), '--date', '2026-11-13', '--json'])
        data = json.loads(out.getvalue())
        self.assertEqual((data['reviews'], data['minutes']), (0, 0.0))
        self.assertFalse((empty / '.understory').exists())

    def test_text_output_names_the_numbers(self):
        self.review('c1', '2026-11-13T18:00:00', 30_000)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            study_cli.main(['day', '--vault', str(self.vault), '--date', '2026-11-13'])
        self.assertIn('2026-11-13', out.getvalue())
        self.assertIn('1 review', out.getvalue())


if __name__ == '__main__':
    unittest.main()

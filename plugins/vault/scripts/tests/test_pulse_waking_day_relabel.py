"""One session, one Waking Day: labels must not depend on insert order or restarts."""
import datetime as dt
import importlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path


def ts(text):
    return int(dt.datetime.fromisoformat(text).timestamp())


class WakingDayRelabelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        self.store = importlib.import_module('pulse_store')
        self.daemon = importlib.import_module('pulse_daemon')
        self.store.initialize(self.v)

    def days(self, table='heartbeat_spans'):
        return [r['waking_day'] for r in self.store.snapshot(self.v)[table]]

    def tick_night(self, sampler):
        for stamp in ('2026-11-14T00:00:10', '2026-11-14T00:00:40', '2026-11-14T01:20:03', '2026-11-14T01:20:33'):
            sampler.tick(ts(stamp), 'app', 'App', 0, 'other')

    def test_backfilled_awake_relabels_earlier_spans_of_the_same_session(self):
        sampler = self.daemon.Sampler(self.v)
        self.tick_night(sampler)
        self.assertEqual(set(self.days()), {'2026-11-14'})
        self.store.point(self.v, ts('2026-11-13T17:00:00'), 'awake', source='cli')
        self.assertEqual(set(self.days()), {'2026-11-13'})

    def test_restart_after_backfill_keeps_one_day_across_old_and_new_spans(self):
        self.tick_night(self.daemon.Sampler(self.v))
        self.store.point(self.v, ts('2026-11-13T17:00:00'), 'awake', source='cli')
        restarted = self.daemon.Sampler(self.v)
        restarted.tick(ts('2026-11-14T08:04:29'), 'app', 'App', 0, 'other')
        restarted.tick(ts('2026-11-14T08:04:59'), 'app', 'App', 0, 'other')
        self.assertEqual(set(self.days()), {'2026-11-13'})

    def test_backfilled_boundary_relabels_point_events_nudges_and_voice(self):
        self.store.point(self.v, ts('2026-11-14T00:30:00'), 'voice_dump', source='cli')
        with self.store.writer(self.v) as db:
            db.execute("INSERT INTO nudge_events(nudge_ts,waking_day,game_session_minutes,matched_process) VALUES(?,?,?,?)", (ts('2026-11-14T01:00:00'), '2026-11-14', 90, 'g'))
            db.execute("INSERT INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(1,?,?,'a','')", (ts('2026-11-14T00:40:00'), '2026-11-14'))
        self.store.point(self.v, ts('2026-11-13T17:00:00'), 'awake', source='cli')
        self.assertEqual(set(self.days('nudge_events')), {'2026-11-13'})
        self.assertEqual(set(self.days('voice_dumps')), {'2026-11-13'})
        voice = [r['waking_day'] for r in self.store.snapshot(self.v)['point_events'] if r['event_kind'] == 'voice_dump']
        self.assertEqual(voice, ['2026-11-13'])

    def test_rows_outside_the_carry_window_keep_their_label(self):
        sampler = self.daemon.Sampler(self.v)
        sampler.tick(ts('2026-11-10T09:00:00'), 'app', 'App', 0, 'other')
        sampler.tick(ts('2026-11-10T09:00:30'), 'app', 'App', 0, 'other')
        self.store.point(self.v, ts('2026-11-13T17:00:00'), 'awake', source='cli')
        self.assertEqual(self.days(), ['2026-11-10'])

    def test_backfilled_userwake_relabels_through_power(self):
        sampler = self.daemon.Sampler(self.v)
        for stamp in ('2026-11-13T23:52:00', '2026-11-13T23:52:30', '2026-11-13T23:53:00', '2026-11-14T03:00:00', '2026-11-14T03:00:30'):
            sampler.tick(ts(stamp), 'app', 'App', 0, 'other')
        self.assertIn('2026-11-14', self.days())
        self.store.power(self.v, [{'event_ts': ts('2026-11-13T17:00:00'), 'event_type': 'Sleep', 'source_line': 's'},
                                  {'event_ts': ts('2026-11-13T23:51:00'), 'event_type': 'UserWake', 'source_line': 'w'}])
        self.assertEqual(set(self.days()), {'2026-11-13'})

    def test_relabel_command_is_dry_run_by_default_and_applies_on_request(self):
        # Reproduce the live defect: labels written before the boundary existed.
        with self.store.writer(self.v) as db:
            for i, stamp in enumerate(('2026-11-14T00:00:10', '2026-11-14T01:20:03')):
                db.execute("INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES('a','A','o',0,?,?,60,'2026-11-14','idle')", (ts(stamp), ts(stamp) + 60))
            db.execute("INSERT INTO point_events(event_ts,source,event_kind,waking_day) VALUES(?,?,?,?)", (ts('2026-11-13T17:00:00'), 'cli', 'awake', '2026-11-13'))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(self.daemon.main(['relabel', '--vault', str(self.v), '--json']), 0)
        report = json.loads(out.getvalue())
        self.assertTrue(report['dry_run'])
        self.assertEqual(report['changes']['heartbeat_spans'], 2)
        self.assertEqual(set(self.days()), {'2026-11-14'})
        out = io.StringIO()
        with redirect_stdout(out):
            self.daemon.main(['relabel', '--vault', str(self.v), '--apply', '--json'])
        self.assertFalse(json.loads(out.getvalue())['dry_run'])
        self.assertEqual(set(self.days()), {'2026-11-13'})
        out = io.StringIO()
        with redirect_stdout(out):
            self.daemon.main(['relabel', '--vault', str(self.v), '--apply', '--json'])
        self.assertEqual(json.loads(out.getvalue())['changes']['heartbeat_spans'], 0)


if __name__ == '__main__':
    unittest.main()

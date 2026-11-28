"""telemetry_port: the core engine runs without the telemetry modules.

Core-only cases copy CORE_SYNC_FILES into a temp directory and run there in a
subprocess with no PYTHONPATH, the way a template vault runs them. Full-tree
cases check that the port delegates to pulse_store unchanged.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    import projection
except ImportError:  # the vault copy has no manifest; the source tree is what is checked
    projection = None


def ts(text):
    return int(dt.datetime.fromisoformat(text).timestamp())


@unittest.skipIf(projection is None, 'projection manifest lives in field-kit')
class CoreOnlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.core = Path(cls._tmp.name) / 'scripts'
        for rel in projection.CORE_SYNC_FILES:
            dst = cls.core / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SCRIPTS / rel, dst)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        (self.vault / '.obsidian').mkdir()

    def run_core(self, *argv):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'UNDERSTORY_VAULT')}
        return subprocess.run([sys.executable, *argv], cwd=self.core, env=env,
                              capture_output=True, text=True, timeout=120)

    def test_the_copy_holds_no_telemetry_module(self):
        self.assertFalse((self.core / 'pulse_store.py').exists())
        self.assertFalse((self.core / 'telemetry_sync.py').exists())

    def test_port_reports_telemetry_unavailable(self):
        proc = self.run_core('-c', 'import telemetry_port; print(telemetry_port.available())')
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, 'False'), proc.stderr)

    def test_waking_day_and_day_resolver_fall_back_to_the_calendar_day(self):
        stamp = ts('2026-01-06T01:30:00')
        code = ('import telemetry_port as p, sys; v, t = sys.argv[1], int(sys.argv[2])\n'
                'with p.day_resolver(v) as owner: print(p.waking_day(v, t), owner(t))')
        proc = self.run_core('-c', code, str(self.vault), str(stamp))
        self.assertEqual((proc.returncode, proc.stdout.split()), (0, ['2026-01-06', '2026-01-06']), proc.stderr)

    def test_compile_evidence_and_require_raise_telemetry_unavailable(self):
        code = ('import telemetry_port as p\n'
                'for call in (lambda: p.compile_evidence(".", "2026-01-05", "2026-01-05"), lambda: p.require("pulse_store"),\n'
                '             lambda: p.night_metrics(".", "2026-01-05")):\n'
                '    try: call()\n'
                '    except p.TelemetryUnavailable as e: print(e)\n')
        proc = self.run_core('-c', code)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(len(lines), 3, proc.stdout)
        self.assertIn('biometrics_nights', lines[2])
        self.assertIn('day_evidence', lines[0])
        self.assertIn('not installed in this vault', lines[0])
        self.assertIn('pulse_store', lines[1])

    def test_require_refuses_a_module_that_is_not_telemetry(self):
        proc = self.run_core('-c', 'import telemetry_port as p; p.require("vault_root")')
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('LookupError', proc.stderr)

    def test_study_cli_day_counts_reviews_by_calendar_day(self):
        from srs.db import SpacedRepetitionStore
        from study import store as study_store
        store = SpacedRepetitionStore(self.vault / '.understory' / 'srs.sqlite')
        store.init_db()
        study_store.ensure_study_schema(store)
        with store.get_connection() as db:
            db.execute("INSERT INTO srs_cards(card_id,doc_path,deck,modality,question,answer,content_hash,difficulty,stability,retrievability,due_timestamp,created_at,updated_at,kind) "
                       "VALUES('c1','n.md','d','text','q','a','h',5,1,1,0,0,0,'card')")
            for when in ('2026-01-05T10:00:00', '2026-01-06T01:00:00'):
                db.execute("INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,old_stability,new_stability,old_difficulty,new_difficulty) "
                           "VALUES('c1',3,?,0,1,5000,1,2,5,5)", (ts(when),))
            db.commit()
        proc = self.run_core('study_cli.py', 'day', '--vault', str(self.vault), '--date', '2026-01-05', '--json')
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['reviews'], 1)  # the 01:00 review belongs to 01-06 without telemetry

    def test_study_cli_actuals_exits_2_naming_the_missing_module(self):
        proc = self.run_core('study_cli.py', 'actuals', '--vault', str(self.vault), '--date', '2026-01-05')
        self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)
        out = (proc.stdout + proc.stderr).strip()
        self.assertEqual(len(out.splitlines()), 1, out)
        self.assertIn('day_evidence', out)

    def test_understory_cli_builds_its_parser(self):
        proc = self.run_core('understory_cli.py', '--help')
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_understory_cli_point_exits_2_naming_the_missing_module(self):
        proc = self.run_core('understory_cli.py', 'point', '--vault', str(self.vault), '--kind', 'water')
        self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)
        out = (proc.stdout + proc.stderr).strip()
        self.assertEqual(len(out.splitlines()), 1, out)
        self.assertIn('pulse_store', out)

    def test_understory_cli_debrief_and_evidence_exit_2(self):
        for argv in (['debrief'], ['evidence', '--from', '2026-01-05', '--to', '2026-01-05']):
            proc = self.run_core('understory_cli.py', *argv, '--vault', str(self.vault))
            self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)
            self.assertIn('not installed in this vault', proc.stdout + proc.stderr)

    def test_understory_cli_debrief_flags_still_report_the_missing_module(self):
        proc = self.run_core('understory_cli.py', 'debrief', '--vault', str(self.vault), '--date', '2026-01-05')
        self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)
        self.assertIn('not installed in this vault', proc.stdout + proc.stderr)

    def test_understory_cli_still_rejects_unknown_flags_elsewhere(self):
        proc = self.run_core('understory_cli.py', 'doctor', '--vault', str(self.vault), '--bogus')
        self.assertEqual(proc.returncode, 2)
        self.assertIn('unrecognized arguments: --bogus', proc.stderr)

    def test_day_boundary_seals_a_debrief_without_telemetry_sync(self):
        code = ('import sys, day_boundary as d\n'
                'assert d.telemetry_sync is None\n'
                'd.DayBoundaryEngine.scaffold_today(vault=sys.argv[1], target_date="2026-01-05")\n'
                'r = d.DayBoundaryEngine.seal_debrief(vault=sys.argv[1], target_date="2026-01-05", completed="x")\n'
                'print(r["status"])\n')
        proc = self.run_core('-c', code, str(self.vault))
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, 'frozen'), proc.stderr)
        self.assertFalse((self.vault / '.understory' / 'telemetry.sqlite').exists())


@unittest.skipIf(projection is None, 'projection manifest lives in field-kit')
class PartialInstallTests(unittest.TestCase):
    """Some telemetry modules present and one missing is a broken install, never a calendar fallback."""
    MISSING = 'ingest_biometrics.py'

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tree = Path(cls._tmp.name) / 'scripts'
        for rel in projection.EXPECTED_SYNC_FILES - {cls.MISSING}:
            dst = cls.tree / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SCRIPTS / rel, dst)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        import pulse_store
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        (self.vault / '.obsidian').mkdir()
        pulse_store.initialize(self.vault)
        pulse_store.point(self.vault, ts('2026-11-13T17:00:00'), 'awake')
        self.stamp = ts('2026-11-14T03:00:00')
        self.assertEqual(pulse_store.waking_day(self.vault, self.stamp), '2026-11-13')

    def run_tree(self, *argv):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'UNDERSTORY_VAULT')}
        return subprocess.run([sys.executable, *argv], cwd=self.tree, env=env,
                              capture_output=True, text=True, timeout=120)

    def assert_partial(self, proc):
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn('PartialTelemetryInstall', proc.stderr)
        self.assertIn(self.MISSING, proc.stderr)
        self.assertNotIn('2026-11-14', proc.stdout)

    def test_waking_day_raises_instead_of_falling_back(self):
        code = 'import sys, telemetry_port as p; print(p.waking_day(sys.argv[1], int(sys.argv[2])))'
        self.assert_partial(self.run_tree('-c', code, str(self.vault), str(self.stamp)))

    def test_day_resolver_and_available_raise(self):
        for code in ('import sys, telemetry_port as p\nwith p.day_resolver(sys.argv[1]) as o: print(o(int(sys.argv[2])))',
                     'import telemetry_port as p; print(p.available())'):
            self.assert_partial(self.run_tree('-c', code, str(self.vault), str(self.stamp)))

    def test_partial_install_is_not_telemetry_unavailable(self):
        code = ('import telemetry_port as p\n'
                'assert not issubclass(p.PartialTelemetryInstall, p.TelemetryUnavailable)\n'
                'p.require("pulse_store")')
        self.assert_partial(self.run_tree('-c', code))

    def test_day_boundary_fails_loudly(self):
        self.assert_partial(self.run_tree('-c', 'import day_boundary'))

    def test_study_cli_day_fails_loudly(self):
        self.assert_partial(self.run_tree('study_cli.py', 'day', '--vault', str(self.vault), '--now', str(self.stamp), '--json'))


@unittest.skipIf(projection is None, 'projection manifest lives in field-kit')
class FullTreeTests(unittest.TestCase):
    def setUp(self):
        import pulse_store
        self.pulse_store = pulse_store
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        (self.vault / '.obsidian').mkdir()

    def test_port_reports_telemetry_available(self):
        import telemetry_port
        self.assertTrue(telemetry_port.available())

    def test_port_names_exactly_the_telemetry_modules(self):
        import telemetry_port
        expected = {r[:-3] for r in projection.TELEMETRY_SYNC_FILES if r.endswith('.py') and '/' not in r}
        self.assertEqual(set(telemetry_port.MODULES), expected)

    def test_port_is_a_core_module(self):
        self.assertIn('telemetry_port.py', projection.CORE_SYNC_FILES)

    def test_max_session_seconds_mirrors_pulse_store(self):
        import telemetry_port
        self.assertEqual(telemetry_port.MAX_SESSION_SECONDS, self.pulse_store.MAX_SESSION_SECONDS)

    def test_waking_day_and_day_resolver_match_pulse_store(self):
        import telemetry_port
        stamps = [ts(t) for t in ('2026-11-13T16:00:00', '2026-11-13T18:00:00', '2026-11-14T03:00:00',
                                  '2026-11-14T17:00:00', '2026-11-14T18:00:00')]
        expected_without_store = [self.pulse_store.waking_day(self.vault, t) for t in stamps]
        self.assertEqual([telemetry_port.waking_day(self.vault, t) for t in stamps], expected_without_store)
        # The operator woke at 17:00 on 11-13 and is still up at 03:00: one Waking Day.
        self.pulse_store.initialize(self.vault)
        self.pulse_store.point(self.vault, ts('2026-11-13T17:00:00'), 'awake')
        self.pulse_store.point(self.vault, ts('2026-11-14T17:30:00'), 'awake')
        expected = [self.pulse_store.waking_day(self.vault, t) for t in stamps]
        self.assertEqual(expected[2], '2026-11-13')
        self.assertEqual([telemetry_port.waking_day(self.vault, t) for t in stamps], expected)
        with telemetry_port.day_resolver(self.vault) as owner, self.pulse_store.day_resolver(self.vault) as theirs:
            self.assertEqual([owner(t) for t in stamps], [theirs(t) for t in stamps])

    def test_compile_evidence_delegates_to_day_evidence(self):
        import day_evidence
        import telemetry_port
        self.assertEqual(telemetry_port.compile_evidence(self.vault, '2026-11-13', '2026-11-13'),
                         day_evidence.compile_evidence(self.vault, '2026-11-13', '2026-11-13'))

    def test_point_kinds_are_unchanged_with_telemetry(self):
        import argparse
        import understory_cli
        captured = {}
        real = argparse.ArgumentParser.parse_known_args

        def spy(parser, args=None, namespace=None):
            captured.setdefault('root', parser)
            raise SystemExit(0)
        argparse.ArgumentParser.parse_known_args = spy
        try:
            with self.assertRaises(SystemExit):
                understory_cli.main(['doctor'])
        finally:
            argparse.ArgumentParser.parse_known_args = real
        point = captured['root']._subparsers._group_actions[0].choices['point']
        kind = next(a for a in point._actions if a.dest == 'kind')
        self.assertEqual(kind.choices, ['awake', 'sleep', 'hard_work_start', 'off_the_rails', 'done', 'joint', 'ready_tomorrow',
                                        'water', 'supplements', 'brush', 'skin_care', 'pushup_set', 'squat_set', 'meal', 'snack'])

    def test_night_metrics_reads_the_derived_tables(self):
        import sqlite3
        import biometrics_nights
        import telemetry_port
        self.assertIsNone(telemetry_port.night_metrics(self.vault, '2026-11-26'))
        db = biometrics_nights.db_path(self.vault)
        db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db))
        conn.executescript(biometrics_nights.NIGHT_SLEEP_SQL + biometrics_nights.NIGHT_PHYSIOLOGY_SQL)
        for onset, total in ((1000, 30.0), (2000, 360.0)):  # a nap and the main sleep on one Waking Day
            conn.execute("INSERT INTO night_sleep (onset_ts_ms, wake_ts_ms, waking_day, total_sleep_min,"
                         " algo_version, source_hash) VALUES (?, ?, '2026-11-26', ?, '1', 'h')", (onset, onset + 1, total))
        conn.execute("INSERT INTO night_physiology (onset_ts_ms, hr_mean_bpm, beats_total, beats_kept,"
                     " algo_version, source_hash) VALUES (2000, 53.1, 10, 9, '1', 'h')")
        conn.commit()
        conn.close()
        row = telemetry_port.night_metrics(self.vault, '2026-11-26')
        self.assertEqual((row['onset_ts_ms'], row['total_sleep_min'], row['hr_mean_bpm']), (2000, 360.0, 53.1))
        self.assertIsNone(telemetry_port.night_metrics(self.vault, '2026-11-27'))

    def test_require_returns_the_module(self):
        import telemetry_port
        self.assertIs(telemetry_port.require('pulse_store'), self.pulse_store)


if __name__ == '__main__':
    unittest.main()

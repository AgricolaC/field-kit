"""Tests for voice_sessions storage (schema v2) and debrief voice CLI."""
import contextlib
import datetime as dt
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import pulse_store as store
import understory_cli

DAY = '2026-11-12'


def write_cast(vault, slugs, status='calibrated'):
    voices_dir = Path(vault) / '90_Meta' / 'Voices'
    voices_dir.mkdir(parents=True, exist_ok=True)
    for slug in slugs:
        (voices_dir / f'{slug}.md').write_text(
            f'---\ntype: voice\nvoice: {slug}\nsurfaces: [wake]\nstatus: {status}\nfit: test fit\n---\n# {slug}\n'
        )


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


class VoiceSessionCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        write_cast(self.v, ['abi', 'biographer', 'narrator', 'future-berk'])

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = understory_cli.main(['debrief', *args, '--vault', str(self.v), '--json'])
        return code, json.loads(output.getvalue())

    def test_voices_on_missing_store_does_not_create_db(self):
        shutil.rmtree(self.v / '90_Meta')
        code, out = self.call('voices')
        self.assertEqual(code, 0, out)
        self.assertEqual(out['voices']['voices'], {})
        self.assertEqual(out['voices']['cast_rank'], {'0': 0, '1': 0, '2': 0, '3': 0})
        self.assertEqual(out['voices']['cast'], [])
        self.assertEqual(out['voices']['cast_errors'], [])
        self.assertFalse((self.v / '.understory').exists())

    def test_voice_session_round_trips_through_voices_and_memory(self):
        store.initialize(self.v)
        code, out = self.call(
            'voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '2', '--fun', '4',
            '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1',
        )
        self.assertEqual(code, 0, out)
        self.assertIsInstance(out['id'], int)

        code, mem = self.call('memory')
        self.assertEqual(code, 0, mem)
        rows = mem['memory']['voice_sessions']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['cast_offered'], '["abi", "biographer", "narrator"]')
        self.assertEqual(rows[0]['peak_level'], 2)
        self.assertEqual(rows[0]['fun'], 4)
        self.assertEqual(rows[0]['cast_rank'], 1)

        code, voices = self.call('voices')
        self.assertEqual(code, 0, voices)
        self.assertEqual(voices['voices']['voices']['abi']['sessions'], 1)

    def test_invalid_voice_sessions_exit_nonzero_and_write_nothing(self):
        store.initialize(self.v)
        bad_calls = [
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '4', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--fun', '0', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '5'),
            ('voice-session', '--date', DAY, '--surface', 'night', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'Abi!', '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '0'),
            ('voice-session', '--date', DAY, '--surface', 'summon', '--voice', 'abi', '--peak-level', '1', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,abi,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'biographer', '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '0'),
        ]
        for args in bad_calls:
            with self.subTest(args=args):
                code, out = self.call(*args)
                self.assertEqual(code, 1, out)
                self.assertEqual(out['status'], 'fail')
        self.assertEqual(store.snapshot(self.v)['voice_sessions'], [])

    def test_summary_gates_means_below_min_sessions(self):
        store.initialize(self.v)
        for i, fun in enumerate((4, 5), start=1):
            code, out = self.call(
                'voice-session', '--date', f'2026-11-1{i}', '--surface', 'wake', '--voice', 'abi',
                '--peak-level', '1', '--fun', str(fun), '--flags', '1',
                '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1',
            )
            self.assertEqual(code, 0, out)

        code, out = self.call('voices', '--min-sessions', '3')
        self.assertEqual(code, 0, out)
        abi = out['voices']['voices']['abi']
        self.assertEqual(abi['sessions'], 2)
        self.assertEqual(abi['fun_n'], 2)
        self.assertEqual(abi['flags'], 2)
        self.assertIsNone(abi['mean_fun'])
        self.assertIsNone(abi['mean_passes_to_freeze'])
        self.assertIsNone(abi['flag_rate'])
        self.assertEqual(abi['reason'], 'too few sessions')

        code, out = self.call(
            'voice-session', '--date', '2026-11-13', '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '2', '--fun', '3',
            '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1',
        )
        self.assertEqual(code, 0, out)
        code, out = self.call('voices', '--min-sessions', '3')
        self.assertEqual(code, 0, out)
        abi = out['voices']['voices']['abi']
        self.assertEqual(abi['sessions'], 3)
        self.assertEqual(abi['mean_fun'], 4.0)
        self.assertEqual(abi['flag_rate'], 0.67)
        self.assertIsNone(abi['reason'])

    def test_passes_join_only_wake_sessions_with_freeze_metrics(self):
        store.initialize(self.v)
        self.assertEqual(self.call('freeze-metric', '--date', '2026-11-12', '--passes', '2', '--contradictions', '1')[0], 0)
        self.assertEqual(self.call('freeze-metric', '--date', '2026-11-13', '--passes', '4', '--contradictions', '1')[0], 0)

        for day, surface in (('2026-11-12', 'wake'), ('2026-11-13', 'weekly'), ('2026-11-14', 'wake')):
            code, out = self.call(
                'voice-session', '--date', day, '--surface', surface, '--voice', 'abi',
                '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1',
            )
            self.assertEqual(code, 0, out)

        code, out = self.call('voices', '--min-sessions', '1')
        self.assertEqual(code, 0, out)
        abi = out['voices']['voices']['abi']
        self.assertEqual(abi['passes_n'], 1)
        self.assertEqual(abi['mean_passes_to_freeze'], 2.0)

    def test_cast_rank_distribution_counts_all_keys(self):
        store.initialize(self.v)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-12', '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '1', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '1',
        )[0], 0)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-13', '--surface', 'wake', '--voice', 'biographer',
            '--peak-level', '1', '--cast-offered', 'biographer,abi,narrator', '--cast-rank', '1',
        )[0], 0)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-14', '--surface', 'wake', '--voice', 'plain',
            '--peak-level', '0', '--cast-offered', 'abi,biographer,narrator', '--cast-rank', '0',
        )[0], 0)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-15', '--surface', 'summon', '--voice', 'future-berk',
            '--peak-level', '1',
        )[0], 0)

        code, out = self.call('voices')
        self.assertEqual(code, 0, out)
        self.assertEqual(out['voices']['cast_rank'], {'0': 1, '1': 2, '2': 0, '3': 0})


    def test_cast_offered_accepts_1_to_3_distinct_slugs_and_rejects_invalid(self):
        store.initialize(self.v)
        # 1 slug, rank 1
        code, out = self.call(
            'voice-session', '--date', '2026-11-12', '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '1', '--cast-offered', 'abi', '--cast-rank', '1',
        )
        self.assertEqual(code, 0, out)
        # 2 slugs, rank 2
        code, out = self.call(
            'voice-session', '--date', '2026-11-13', '--surface', 'wake', '--voice', 'narrator',
            '--peak-level', '1', '--cast-offered', 'abi,narrator', '--cast-rank', '2',
        )
        self.assertEqual(code, 0, out)
        # rank 0 with write-in voice not in cast_offered
        code, out = self.call(
            'voice-session', '--date', '2026-11-14', '--surface', 'weekly', '--voice', 'future-berk',
            '--peak-level', '2', '--cast-offered', 'abi,narrator', '--cast-rank', '0',
        )
        self.assertEqual(code, 0, out)
        # rank 0 with plain and 1 offered voice
        code, out = self.call(
            'voice-session', '--date', '2026-11-15', '--surface', 'reentry', '--voice', 'plain',
            '--peak-level', '0', '--cast-offered', 'abi', '--cast-rank', '0',
        )
        self.assertEqual(code, 0, out)

        before_count = len(store.snapshot(self.v)['voice_sessions'])
        invalid_casts = [
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', '', '--cast-rank', '0'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,biographer,future-berk,narrator', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,abi', '--cast-rank', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '0', '--cast-offered', 'abi,plain', '--cast-rank', '2'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '0', '--cast-offered', 'plain', '--cast-rank', '0'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi', '--cast-rank', '2'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'narrator', '--peak-level', '1', '--cast-offered', 'abi,narrator', '--cast-rank', '3'),
        ]
        for args in invalid_casts:
            with self.subTest(args=args):
                code, out = self.call(*args)
                self.assertEqual(code, 1, out)
                self.assertEqual(out['status'], 'fail')
        self.assertEqual(len(store.snapshot(self.v)['voice_sessions']), before_count)

    def test_plain_requires_level_zero_and_allows_uncast_on_non_summon(self):
        store.initialize(self.v)
        for surface, day in (('wake', '2026-11-12'), ('weekly', '2026-11-13'), ('reentry', '2026-11-14')):
            code, out = self.call(
                'voice-session', '--date', day, '--surface', surface,
                '--voice', 'plain', '--peak-level', '0', '--fun', '3',
            )
            self.assertEqual(code, 0, out)
        rows = store.snapshot(self.v)['voice_sessions']
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r['cast_offered'] is None and r['cast_rank'] is None for r in rows))

        bad_plain = [
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '2', '--cast-offered', 'abi', '--cast-rank', '0'),
            ('voice-session', '--date', DAY, '--surface', 'summon', '--voice', 'plain', '--peak-level', '1'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '0', '--cast-offered', 'abi'),
            ('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'plain', '--peak-level', '0', '--cast-rank', '0'),
        ]
        for args in bad_plain:
            with self.subTest(args=args):
                code, out = self.call(*args)
                self.assertEqual(code, 1, out)
                self.assertEqual(out['status'], 'fail')
        self.assertEqual(len(store.snapshot(self.v)['voice_sessions']), 3)

    def test_flag_rate_is_share_of_sessions_with_at_least_one_flag(self):
        store.initialize(self.v)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-12', '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '1', '--flags', '3', '--cast-offered', 'abi', '--cast-rank', '1',
        )[0], 0)
        self.assertEqual(self.call(
            'voice-session', '--date', '2026-11-13', '--surface', 'wake', '--voice', 'abi',
            '--peak-level', '1', '--flags', '0', '--cast-offered', 'abi', '--cast-rank', '1',
        )[0], 0)
        code, out = self.call('voices', '--min-sessions', '1')
        self.assertEqual(code, 0, out)
        abi = out['voices']['voices']['abi']
        self.assertEqual(abi['flags'], 3)
        self.assertEqual(abi['flag_rate'], 0.5)
        self.assertLessEqual(abi['flag_rate'], 1.0)

    def test_voices_reads_cast_frontmatter_and_reports_malformed_in_cast_errors(self):
        shutil.rmtree(self.v / '90_Meta')
        voices_dir = self.v / '90_Meta' / 'Voices'
        voices_dir.mkdir(parents=True)
        (voices_dir / 'Narrator.md').write_text(
            '---\ntype: voice\nvoice: narrator\nsurfaces: [weekly]\nstatus: calibrated\nfit: weekly patterns\n---\n# Narrator\nBody\n'
        )
        (voices_dir / 'Abi.md').write_text(
            '---\ntype: voice\nvoice: abi\nsurfaces: [wake, weekly, reentry]\nstatus: draft\n---\n# Abi\n'
        )
        (voices_dir / 'BrokenYaml.md').write_text(
            '---\nvoice: broken\nsurfaces: [wake\nstatus: draft\n---\n# Broken\n'
        )
        (voices_dir / 'NoFrontmatter.md').write_text('# Missing delimiters\n')
        (voices_dir / 'MissingVoice.md').write_text('---\nstatus: draft\nsurfaces: [wake]\n---\n')

        code, out = self.call('voices')
        self.assertEqual(code, 0, out)
        self.assertEqual(out['voices']['cast'], [
            {'voice': 'abi', 'status': 'draft', 'surfaces': ['wake', 'weekly', 'reentry'], 'fit': None},
            {'voice': 'narrator', 'status': 'calibrated', 'surfaces': ['weekly'], 'fit': 'weekly patterns'},
        ])
        error_files = {e['file'] for e in out['voices']['cast_errors']}
        self.assertEqual(error_files, {'BrokenYaml.md', 'MissingVoice.md', 'NoFrontmatter.md'})
        self.assertFalse((self.v / '.understory').exists())


class VoiceSessionCalibrationGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        write_cast(self.v, ['abi'])
        write_cast(self.v, ['narrator'], status='draft')

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = understory_cli.main(['debrief', *args, '--vault', str(self.v), '--json'])
        return code, json.loads(output.getvalue())

    def test_draft_unknown_and_uncalibrated_cast_are_rejected_and_write_nothing(self):
        bad_calls = [
            ('--voice', 'narrator', '--peak-level', '1', '--cast-offered', 'narrator', '--cast-rank', '1'),
            ('--voice', 'ghost', '--peak-level', '1', '--cast-offered', 'ghost', '--cast-rank', '1'),
            ('--voice', 'abi', '--peak-level', '1', '--cast-offered', 'abi,narrator', '--cast-rank', '1'),
            ('--voice', 'plain', '--peak-level', '0', '--cast-offered', 'narrator', '--cast-rank', '0'),
        ]
        for args in bad_calls:
            with self.subTest(args=args):
                code, out = self.call('voice-session', '--date', DAY, '--surface', 'wake', *args)
                self.assertEqual(code, 1, out)
                self.assertEqual(out['status'], 'fail')
        self.assertEqual(store.snapshot(self.v)['voice_sessions'], [])

    def test_calibrated_voice_and_uncast_plain_are_accepted(self):
        code, out = self.call('voice-session', '--date', DAY, '--surface', 'wake', '--voice', 'abi',
                              '--peak-level', '1', '--cast-offered', 'abi', '--cast-rank', '1')
        self.assertEqual(code, 0, out)
        code, out = self.call('voice-session', '--date', DAY, '--surface', 'weekly', '--voice', 'plain',
                              '--peak-level', '0', '--fun', '3')
        self.assertEqual(code, 0, out)
        self.assertEqual(len(store.snapshot(self.v)['voice_sessions']), 2)

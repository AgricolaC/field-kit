"""Round-2 regressions from the Opus 5.5 re-review of Pulse / Evidence / Wake-Debrief.

Disposable stores only; no live launchd, Telegram, Whisper or browser files.
"""
import contextlib
import datetime as dt
import io
import json
import logging
import os
import plistlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import day_evidence
import horizon
import pulse_daemon as daemon
import pulse_sources as sources
import pulse_store as store
import pulse_telegram as telegram
import wake_debrief
from frontmatter import parse_note_header
from pulse_daemon import Sampler

SCRIPTS = Path(__file__).resolve().parents[1]
DAY = '2026-11-12'
MINIMAL_LAUNCHD_PATH = '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin'
FULL_PATH = MINIMAL_LAUNCHD_PATH + ':/usr/sbin:/sbin'


def ts(hour, day=DAY, minute=0, second=0):
    return int(dt.datetime.fromisoformat(f'{day}T{hour}:{minute:02d}:{second:02d}').timestamp())


class FakeTelegram:
    def __init__(self):
        self.files = []

    def call(self, method, payload):
        if method == 'getFile':
            self.files.append(payload['file_id'])
            return {'file_path': 'voice/test.oga'}
        return [] if method == 'getUpdates' else {}

    def download(self, path):
        return b'fake audio'


class Vault(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def note(self, frontmatter, body='', day=DAY):
        path = self.v / f'40_Journal/{day}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\n' + frontmatter + '---\n' + body, encoding='utf-8')
        return path

    def compile(self, **kw):
        return day_evidence.compile_evidence(self.v, DAY, DAY, as_of=kw.pop('as_of', ts('20')), **kw)

    def ids(self, **kw):
        return [c['id'] for c in self.compile(**kw)['contradictions']]


class LaunchdPathTests(unittest.TestCase):
    """[BLOCK 1] launchd's PATH has no /usr/sbin; ioreg must still resolve."""

    def test_plist_and_template_carry_sbin_in_path(self):
        template = plistlib.loads((SCRIPTS / 'templates/com.berkcalisir.fieldkit.pulse.plist').read_bytes())
        self.assertEqual(template['EnvironmentVariables']['PATH'], FULL_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            rendered = plistlib.loads(daemon.launchagent(Path(tmp), '/opt/homebrew/bin/python3'))
        self.assertEqual(rendered['EnvironmentVariables']['PATH'], FULL_PATH)

    def test_system_tools_are_invoked_by_absolute_path(self):
        seen = []

        def run(args, **kwargs):
            seen.append(args[0])
            return subprocess.CompletedProcess(args, 0, '"HIDIdleTime" = 4000000000\n' if 'ioreg' in args[0] else '', '')
        with patch('subprocess.run', side_effect=run):
            self.assertEqual(sources.hid_idle_seconds(), 4.0)
            sources.process_table()
        self.assertEqual(seen, ['/usr/sbin/ioreg', '/bin/ps'])

    @unittest.skipUnless(Path('/usr/sbin/ioreg').exists(), 'macOS only')
    def test_idle_check_works_under_launchds_minimal_path(self):
        env = {'PATH': MINIMAL_LAUNCHD_PATH, 'PYTHONPATH': str(SCRIPTS), 'PYTHONDONTWRITEBYTECODE': '1'}
        result = subprocess.run([sys.executable, '-c', 'import pulse_sources as s; print(s.hid_idle_seconds()); print(len(s.process_table()))'],
                                env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        idle, processes = result.stdout.split()
        self.assertGreaterEqual(float(idle), 0)
        self.assertGreater(int(processes), 10)


class PmsetRealLineTests(unittest.TestCase):
    """[BLOCK 3] Real lines from this Mac that the first parser dropped."""

    LINES = '\n'.join([
        '2026-11-11 15:26:03 +0100 Wake                \tDarkWake to FullWake from Deep Idle [CDNVA] : due to UserActivity Assertion Using BATT (Charge:80%)           ',
        "2026-11-11 15:26:24 +0100 Sleep               \tEntering DarkWake state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:80%)           ",
        "2026-11-11 15:40:00 +0100 Sleep               \tEntering DarkWake state due to 'Maintenance Sleep':TCPKeepAlive=active Using AC (Charge:100%)",
        '2026-11-11 20:29:59 +0100 Wake                \tWake from Hibernate [CDNVA] : due to RTC/Maintenance Using BATT (Charge:77%) 9 secs',
        '2026-11-11 20:30:00 +0100 Wake Requests       \t[process=dasd request=SleepService deltaSecs=999 wakeAt=2026-11-13 16:18:27 info="com.apple.dasd:501:com.apple.searchd.heartbeat"] [*process=powerd request=UserWake deltaSecs=24510 wakeAt=2026-11-13 22:50:18 info="x,14793"]',
        '2026-11-12 09:01:00 +0100 Wake                \tWake from Deep Idle [CDNVA] : due to EC.LidOpen/Lid Open Using AC (Charge:100%) 7 secs',
        '2026-11-12 09:01:30 +0100 DarkWake            \tDarkWake from Deep Idle [CDN] : due to NUB.SPMISw3IRQ nub-spmi0.0x02 rtc/Network Using AC (Charge:100%) 5 secs',
        "2026-11-12 23:41:11 +0100 Sleep               \tEntering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:61%) 12 secs",
    ])

    def test_fullwake_and_clamshell_darkwake_sleep_are_state_transitions(self):
        events = sources.parse_pmset(self.LINES)
        rendered = [(dt.datetime.fromtimestamp(e['event_ts']).strftime('%m-%d %H:%M:%S'), e['event_type']) for e in events]
        self.assertEqual(rendered, [
            ('11-11 15:26:03', 'UserWake'),   # DarkWake to FullWake due to UserActivity
            ('11-11 15:26:24', 'Sleep'),      # Entering DarkWake state due to Clamshell Sleep
            ('11-11 20:29:59', 'UserWake'),
            ('11-12 09:01:00', 'UserWake'),
            ('11-12 09:01:30', 'DarkWake'),
            ('11-12 23:41:11', 'Sleep')])
        self.assertTrue(all('Wake Requests' not in e['source_line'] for e in events))

    def test_nov_11_thesis_day_wake_becomes_a_boundary_after_clamshell_sleep(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            lines = "\n".join([
                "2026-11-11 05:00:00 +0100 Sleep               \tEntering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:80%)",
                '2026-11-11 15:26:03 +0100 Wake                \tDarkWake to FullWake from Deep Idle [CDNVA] : due to UserActivity Assertion Using BATT (Charge:80%)'])
            store.power(root, sources.parse_pmset(lines))
            sampler = Sampler(root)
            sampler.tick(ts('15', '2026-11-11', 27), 'a', 'A', 0, 'other')
            sampler.tick(ts('15', '2026-11-11', 28), 'a', 'A', 0, 'other')
            sampler.close('shutdown')
            self.assertEqual([dt.datetime.fromtimestamp(t).strftime('%H:%M:%S') for t in store.boundaries(store.snapshot(root))], ['15:26:03'])


class VoiceScaffoldTests(Vault):
    """[BLOCK 2] A voice-created day note must not invent a wake time or habits."""

    def ingest(self, day_ts):
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        bot.drain([{'update_id': 1, 'message': {'message_id': 5, 'date': day_ts, 'chat': {'id': 42}, 'voice': {'file_id': 'v'}}}], day_ts + 60)
        return self.v / f'40_Journal/{DAY}.md'

    def test_scaffolded_defaults_are_null_not_fake_observations(self):
        path = self.ingest(ts('21'))
        text = path.read_text(encoding='utf-8')
        fm = parse_note_header(text).frontmatter
        self.assertIsNone(fm['biometrics']['wake-time'])
        for habit, value in fm['habits'].items():
            self.assertIsNone(value, habit)
        for sprint, value in (fm.get('pursuit-sprints') or {}).items():
            self.assertIsNone(value, sprint)
        self.assertNotIn('"08:30"', text)
        self.assertIn('merhaba', text)
        self.assertEqual(fm['status'], 'active')

    def test_scaffold_comments_survive_nulling(self):
        text = self.ingest(ts('21')).read_text(encoding='utf-8')
        self.assertIn('# Wake anchor held; circadian walkback respected', text)

    def test_wake_prefill_later_fills_real_observations(self):
        path = self.ingest(ts('21'))
        store.point(self.v, ts('08'), 'awake')
        wake_debrief.write_prefill(self.v, DAY)
        fm = parse_note_header(path.read_text(encoding='utf-8')).frontmatter
        self.assertEqual(fm['biometrics']['wake-time'], '08:00')  # observed, not 08:30

    def test_existing_note_values_are_never_nulled(self):
        path = self.note('status: active\nbiometrics:\n  wake-time: "13:00" # confirmed\nhabits:\n  deep-focus: false # honest no\n')
        before = path.read_text(encoding='utf-8')
        self.ingest(ts('21'))
        after = path.read_text(encoding='utf-8')
        self.assertTrue(after.startswith(before.split('---\n', 2)[0] + '---\n' + before.split('---\n', 2)[1] + '---\n'))


class OutputClaimTests(Vault):
    """[HIGH 4] Chores and meals are not study-output claims."""

    def test_ordinary_chores_never_claim_output(self):
        for text in ('Yemek yaptım, sonra LoL oynadım', 'I did laundry', 'did skincare', 'Bulaşıkları yıkadım, yemek yaptım.',
                     'I finished dinner and cleaned the kitchen'):
            self.assertFalse(day_evidence.claims_output(text), text)

    def test_study_and_pursuit_completion_claims_do_fire(self):
        for text in ('I finished the GRE vocab drills', 'GRE kelime çalıştım', 'Tez için makale okuma işini bitirdim',
                     'I solved the practice exam', 'Problem setini bitirdim'):
            self.assertTrue(day_evidence.claims_output(text), text)

    def test_authored_study_output_and_pursuit_terms_extend_the_vocabulary(self):
        self.assertFalse(day_evidence.claims_output('I finished the eigenvalue write-up'))
        self.assertTrue(day_evidence.claims_output('I finished the eigenvalue write-up', terms={'eigenvalue'}))
        self.assertFalse(day_evidence.claims_output('Did the polito thing', terms=set()))
        self.assertTrue(day_evidence.claims_output('Did the polito thing', terms={'polito'}))

    def test_negation_still_wins_over_study_terms(self):
        self.assertFalse(day_evidence.claims_output("I didn't do any GRE today"))
        self.assertFalse(day_evidence.claims_output('GRE çalışmadım, hiçbir şey yapmadım'))

    def test_rule_1_ignores_a_chore_voice_dump_but_fires_on_authored_output_terms(self):
        self.note('status: active\nstudy-output: Prove the spectral theorem\n', '## Voice dump\n[10:00 · tr] Yemek yaptım, sonra LoL oynadım\n')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())
        self.note('status: active\nstudy-output: Prove the spectral theorem\n', '## Voice dump\n[10:00 · en] I finished the spectral theorem proof\n')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_pursuit_folder_names_and_aliases_are_claim_terms(self):
        pursuit = self.v / '30_Academic Operations/ECAI/PURSUIT.md'
        pursuit.parent.mkdir(parents=True)
        pursuit.write_text('---\ntype: pursuit\nstatus: active\npursuit-id: "ECAI-2026"\naliases: [Embedded AI]\n---\n')
        os.utime(pursuit, (ts('09', '2026-10-01'), ts('09', '2026-10-01')))
        self.note('status: active\n', '## Voice dump\n[10:00 · en] I completed the embedded ai lab\n')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())


class AiWorkspaceClassificationTests(Vault):
    """[HIGH 5] ADR-0028: Deep study happens in T3 threads; do not call it Build."""

    def test_t3_and_claude_are_ai_deep_while_terminals_and_editors_stay_build(self):
        for bundle in ('com.t3tools.t3code', 'com.anthropic.claudefordesktop', 'com.openai.codex', 'com.openai.chat', 'com.google.antigravity'):
            self.assertEqual(sources.classify(bundle, False, {}), 'ai_deep', bundle)
        for bundle in ('com.apple.Terminal', 'com.googlecode.iterm2', 'com.microsoft.VSCode'):
            self.assertEqual(sources.classify(bundle, False, {}), 'build', bundle)

    def span(self, bundle, category, start_hour='09', minutes=10):
        sampler = Sampler(self.v)
        for minute in range(minutes + 1):
            sampler.tick(ts(start_hour, minute=0) + 60 * minute, bundle, bundle, 0, category)
        sampler.close('shutdown')

    def test_t3_reading_alone_is_unverified_deep_and_never_fires_build_before_study(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.span('com.t3tools.t3code', 'ai_deep')
        out = self.compile()
        self.assertNotIn('CON_BUILD_BEFORE_STUDY', [c['id'] for c in out['contradictions']])
        self.assertEqual(out['actuals']['containers']['unverified_deep'], 10)  # settled in the wake interview, not assumed Deep
        self.assertEqual(out['actuals']['containers']['deep'], 0)
        self.assertEqual(out['actuals']['containers']['build'], 0)
        self.assertTrue(any('AI workspace' in str(s) for s in out['actuals']['sources']['unverified_deep']))

    def test_t3_span_with_overlapping_repo_edit_becomes_build_and_can_fire_rule_2(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        edit = self.v / 'docs/spec.md'
        edit.parent.mkdir()
        edit.write_text('x')
        os.utime(edit, (ts('09', minute=5), ts('09', minute=5)))
        self.span('com.t3tools.t3code', 'ai_deep')
        out = self.compile()
        self.assertIn('CON_BUILD_BEFORE_STUDY', [c['id'] for c in out['contradictions']])
        self.assertEqual(out['actuals']['containers']['deep'], 0)
        self.assertEqual(out['actuals']['containers']['build'], 10)

    def test_t3_reading_after_a_build_edit_still_flags_cockpit_tweaking_first(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        edit = self.v / 'plugins/x.py'
        edit.parent.mkdir()
        edit.write_text('x')
        os.utime(edit, (ts('08', minute=30), ts('08', minute=30)))
        self.span('com.t3tools.t3code', 'ai_deep')
        self.assertIn('CON_BUILD_BEFORE_STUDY', self.ids())


class BrowserAttributionScaleTests(Vault):
    """[HIGH 6] attribute_browser must be range-bounded, not visits x spans."""

    def build(self, days=90, spans_per_day=150):
        start = dt.datetime(2026, 8, 15, 12, 0)
        rows, visits = [], []
        for d in range(days):
            wake = int((start + dt.timedelta(days=d)).timestamp())
            day = (start + dt.timedelta(days=d)).date().isoformat()
            for k in range(spans_per_day):
                s = wake + k * 300
                rows.append(('org.mozilla.firefox', 'Firefox', 'browser', 0, s, s + 280, 280, day, 'app_switch'))
                visits += [(s + 50) * 1000000, (s + 150) * 1000000]
        with contextlib.closing(sqlite3.connect(store.db_path(self.v))) as db:
            db.executemany('INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES(?,?,?,?,?,?,?,?,?)', rows)
            db.commit()
        history = self.v / 'places.sqlite'
        with contextlib.closing(sqlite3.connect(history)) as db:
            db.executescript('CREATE TABLE moz_places(id INTEGER PRIMARY KEY,url TEXT); CREATE TABLE moz_historyvisits(place_id INTEGER,visit_date INTEGER);')
            db.executemany('INSERT INTO moz_places VALUES(?,?)', [(n, f'https://site{n}.example/private/path?q=secret') for n in range(1, 41)])
            db.executemany('INSERT INTO moz_historyvisits VALUES(?,?)', [((i % 40) + 1, v) for i, v in enumerate(visits)])
            db.commit()
        return history, len(visits)

    def test_ninety_day_attribution_is_fast_and_exact(self):
        history, expected = self.build()
        began = time.perf_counter()
        count = sources.attribute_browser(self.v, 'firefox', history)
        cold_ms = 1000 * (time.perf_counter() - began)
        self.assertEqual(count, expected)
        began = time.perf_counter()
        again = sources.attribute_browser(self.v, 'firefox', history)
        warm_ms = 1000 * (time.perf_counter() - began)
        self.assertEqual(again, 0)
        self.assertLess(warm_ms, 100, f'steady-state attribution took {warm_ms:.0f} ms')
        self.assertLess(cold_ms, 200, f'90-day backfill took {cold_ms:.0f} ms')
        with store.existing(store.db_path(self.v)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM inferred_domains').fetchone()[0], expected)
            self.assertEqual(db.execute("SELECT COUNT(DISTINCT domain) FROM inferred_domains").fetchone()[0], 40)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM inferred_domains WHERE domain LIKE '%/%' OR domain LIKE '%?%'").fetchone()[0], 0)

    def test_new_visits_in_new_spans_are_picked_up_after_the_watermark(self):
        history, _ = self.build(days=2, spans_per_day=3)
        sources.attribute_browser(self.v, 'firefox', history)
        later = int(dt.datetime(2026, 8, 20, 12, 0).timestamp())
        with store.writer(self.v) as db:
            db.execute("INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES('org.mozilla.firefox','Firefox','browser',0,?,?,100,'2026-08-20','open')", (later, later + 100))
        with contextlib.closing(sqlite3.connect(history)) as db:
            db.execute('INSERT INTO moz_historyvisits VALUES(1,?)', ((later + 40) * 1000000,))
            db.commit()
        self.assertEqual(sources.attribute_browser(self.v, 'firefox', history), 1)

    def test_visit_just_before_a_span_start_still_matches_within_sixty_seconds(self):
        history, _ = self.build(days=1, spans_per_day=1)
        first = int(dt.datetime(2026, 8, 15, 12, 0).timestamp())
        with contextlib.closing(sqlite3.connect(history)) as db:
            db.execute('INSERT INTO moz_historyvisits VALUES(2,?)', ((first - 45) * 1000000,))
            db.execute('INSERT INTO moz_historyvisits VALUES(3,?)', ((first - 90) * 1000000,))
            db.commit()
        self.assertEqual(sources.attribute_browser(self.v, 'firefox', history), 3)


class SilentVoiceTests(Vault):
    """[HIGH 7] A silent clip is marked empty once, not re-transcribed forever."""

    def test_empty_transcription_is_recorded_and_never_retried(self):
        calls = []

        def silent(path):
            calls.append(path)
            return '   ', 'en'
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=silent)
        bot.drain([{'update_id': 1, 'message': {'message_id': 10, 'date': ts('10'), 'chat': {'id': 42}, 'voice': {'file_id': 'f'}}}], ts('10'))
        for _ in range(5):
            bot.retry_voice()
        self.assertEqual(len(calls), 1)
        self.assertIsNotNone(store.state(self.v, 'voice_empty:10'))
        row = store.snapshot(self.v)['voice_dumps'][0]
        self.assertEqual(row['appended_to_note'], 0)
        self.assertFalse((self.v / row['audio_path']).exists())  # nothing to confirm; audio is released
        fresh = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=silent)
        fresh.retry_voice()
        self.assertEqual(len(calls), 1)  # survives restarts


class TransientFailureBudgetTests(Vault):
    """[HIGH 8] Network/5xx/timeouts retry without burning the quarantine budget."""

    def updates(self, file_id):
        return [{'update_id': 1, 'message': {'message_id': 1, 'date': ts('10'), 'chat': {'id': 42}, 'voice': {'file_id': file_id}}}]

    def transport(self, error):
        class Failing(FakeTelegram):
            def call(self, method, payload):
                if method == 'getFile':
                    raise error
                return super().call(method, payload)
        return Failing()

    def drain_many(self, bot, count):
        with contextlib.redirect_stderr(io.StringIO()):
            bot.drain(self.updates('x'), ts('11'))
            for _ in range(count - 1):
                bot.drain([], ts('11'))

    def test_network_errors_and_5xx_never_burn_the_permanent_budget(self):
        for error in (OSError('connection reset'), TimeoutError(), telegram.TelegramError('Bad Gateway', 502), telegram.TelegramError('Too Many Requests', 429)):
            with self.subTest(error=type(error).__name__):
                with store.writer(self.v) as db:
                    db.execute("DELETE FROM pulse_state")
                self.drain_many(telegram.Telegram(self.v, {42}, self.transport(error), transcribe=lambda p: ('x', 'en')), 7)
                self.assertIsNone(store.state(self.v, 'quarantine:1'))
                self.assertIsNone(store.state(self.v, 'inbox_failures:1'))
                self.assertEqual(store.state(self.v, 'inbox_transient:1'), '7')

    def test_transient_retries_are_still_capped_explicitly(self):
        with patch.object(telegram, 'MAX_TRANSIENT_ATTEMPTS', 4):
            self.drain_many(telegram.Telegram(self.v, {42}, self.transport(OSError('down')), transcribe=lambda p: ('x', 'en')), 6)
        quarantined = json.loads(store.state(self.v, 'quarantine:1'))
        self.assertIn('transient', quarantined['reason'])
        self.assertEqual(quarantined['attempts'], 4)

    def test_non_transient_errors_still_quarantine_after_three(self):
        self.drain_many(telegram.Telegram(self.v, {42}, self.transport(ValueError('bad payload')), transcribe=lambda p: ('x', 'en')), 3)
        self.assertIsNotNone(store.state(self.v, 'quarantine:1'))


class VoiceIssueSurfaceTests(Vault):
    """[HIGH 8] The wake packet and the interview skill name every lost dump."""

    def test_quarantine_failed_empty_and_unavailable_are_in_the_packet(self):
        store.state(self.v, 'quarantine:7', json.dumps({'reason': 'TelegramError: file is too big', 'attempts': 1, 'ts': ts('10'),
                                                       'update': {'update_id': 7, 'message': {'message_id': 70, 'date': ts('09')}}}))
        store.state(self.v, 'voice_failed:11', json.dumps({'reason': 'invalid media: bad data', 'ts': ts('10')}))
        store.state(self.v, 'voice_empty:12', json.dumps({'ts': ts('10')}))
        store.state(self.v, 'transcription_unavailable', json.dumps({'reason': 'missing whisper-cli', 'ts': ts('10')}))
        issues = {(i['kind'], i['id']): i for i in self.compile()['voice_issues']}
        self.assertEqual(set(issues), {('quarantined_update', '7'), ('voice_failed', '11'), ('voice_empty', '12'), ('transcription_unavailable', '')})
        self.assertIn('too big', issues[('quarantined_update', '7')]['reason'])
        out = self.compile()
        self.assertTrue(any('re-send' in text for text in out['limitations']))

    def test_clean_store_has_no_issues_and_the_read_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = day_evidence.compile_evidence(Path(tmp), DAY, DAY, as_of=ts('20'))
            self.assertEqual(out['voice_issues'], [])
            self.assertFalse((Path(tmp) / '.understory').exists())

    def test_life_interview_skill_tells_the_agent_to_surface_them(self):
        skill = (SCRIPTS.parent / 'skills/life-interview/SKILL.md').read_text(encoding='utf-8')
        for required in ('voice_issues', 'quarantine', 're-send'):
            self.assertIn(required, skill)


class EditAttributionRound2Tests(Vault):
    """[HIGH 9] Only provable user edits corroborate; agent bursts never do."""

    def setUp(self):
        super().setUp()
        self.note('status: active\nstudy-output: Solve\nstudy-output-claimed: true\n')
        store.point(self.v, ts('08'), 'awake')

    def touch(self, relative, hour, minute=0, second=0):
        path = self.v / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x')
        stamp = ts(hour, minute=minute, second=second)
        os.utime(path, (stamp, stamp))

    def spans(self, *blocks):
        sampler = Sampler(self.v)
        for bundle, category, game, start, end in blocks:
            t = start
            while t <= end:
                sampler.tick(t, bundle, bundle, 0, category, game)
                t += 20
            sampler.close('shutdown')

    def tags(self):
        edits = day_evidence.edit_evidence(self.v, ts('00'), ts('23'))
        data = store.snapshot(self.v)
        return {e['path']: e['attribution'] for e in day_evidence.attribute_edits(edits, data['heartbeat_spans'])}

    def test_obsidian_edit_seconds_after_a_t3_agent_span_is_agent_not_user(self):
        self.touch('30_Academic Operations/GRE/Notes.md', '10', 0, 3)
        self.spans(('com.t3tools.t3code', 'ai_deep', False, ts('09', minute=59, second=0), ts('10', second=0)),
                   ('md.obsidian', 'other', False, ts('10', second=10), ts('10', second=40)))
        self.assertEqual(self.tags()['30_Academic Operations/GRE/Notes.md'], 'agent')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_edit_while_a_game_was_in_front_is_unattributed_and_never_corroborates(self):
        self.touch('30_Academic Operations/GRE/Notes.md', '10', 0, 20)
        self.spans(('game.app', 'game', True, ts('09', minute=58), ts('10', second=40)))
        self.assertEqual(self.tags()['30_Academic Operations/GRE/Notes.md'], 'unattributed')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_three_file_burst_is_an_agent_write_even_with_obsidian_in_front(self):
        for n in range(3):
            self.touch(f'30_Academic Operations/GRE/N{n}.md', '10', 0, 20 + n)
        self.spans(('md.obsidian', 'other', False, ts('09', minute=59), ts('10', second=50)))
        self.assertTrue(all(tag in ('agent', 'bulk') for tag in self.tags().values()))
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_lone_obsidian_edit_with_no_agent_nearby_is_user_and_corroborates(self):
        self.touch('30_Academic Operations/GRE/Notes.md', '10', 0, 20)
        self.spans(('md.obsidian', 'other', False, ts('09', minute=58), ts('10', second=40)))
        self.assertEqual(self.tags()['30_Academic Operations/GRE/Notes.md'], 'user')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_edit_with_no_pulse_coverage_is_labelled_uncovered_and_flagged(self):
        self.touch('20_Concepts/Proof.md', '09')
        self.assertEqual(self.tags()['20_Concepts/Proof.md'], 'uncovered')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())
        self.assertTrue(any('uncovered' in text for text in self.compile()['limitations']))

    def test_unattributed_is_not_user_evidence(self):
        edits = [{'path': '20_Concepts/A.md', 'ts': 1, 'attribution': 'unattributed'},
                 {'path': '20_Concepts/B.md', 'ts': 2, 'attribution': 'user'},
                 {'path': '20_Concepts/C.md', 'ts': 3, 'attribution': 'uncovered'}]
        self.assertEqual([e['path'] for e in day_evidence.user_evidence(edits)], ['20_Concepts/B.md', '20_Concepts/C.md'])


class HorizonLinePriorityTests(unittest.TestCase):
    """[ADVISE] Academic and seat-booking items outrank personal chores on ties."""

    def test_academic_milestone_beats_family_contact_at_the_same_distance(self):
        items = [{'title': 'Relational', 'rel_path': '50_Personal/Relational/PURSUIT.md', 'event': 'Sunday Family Contact Cadence', 'date': '2026-11-08', 'days_remaining': -5, 'is_overdue': True, 'domain': 'domain/personal/relational'},
                 {'title': 'GRE General', 'rel_path': '30_Academic Operations/GRE/PURSUIT.md', 'event': 'Purchase Official ETS GRE Test Seat Online', 'date': '2026-11-08', 'days_remaining': -5, 'is_overdue': True, 'domain': 'domain/standardized-testing/gre'}]
        line = daemon.horizon_line(items)
        self.assertIn('Purchase Official ETS GRE Test Seat Online', line)
        self.assertNotIn('Family', line)

    def test_academic_item_wins_even_when_a_personal_item_is_closer(self):
        items = [{'title': 'Health', 'rel_path': '60_Projects/health/PURSUIT.md', 'event': 'Restock', 'date': '2026-11-13', 'days_remaining': 0, 'is_overdue': False, 'domain': 'domain/biogenic/health'},
                 {'title': 'PoliTO', 'rel_path': '30_Academic Operations/PoliTO/PURSUIT.md', 'event': 'ECAI HW1 Delivery', 'date': '2026-12-02', 'days_remaining': 19, 'is_overdue': False, 'domain': 'academic'}]
        self.assertIn('ECAI HW1 Delivery', daemon.horizon_line(items))

    def test_without_academic_items_the_nearest_item_is_used(self):
        items = [{'title': 'A', 'rel_path': '60_Projects/a.md', 'event': 'later', 'date': 'd', 'days_remaining': 9, 'is_overdue': False},
                 {'title': 'B', 'rel_path': '60_Projects/b.md', 'event': 'sooner', 'date': 'd', 'days_remaining': 2, 'is_overdue': False}]
        self.assertIn('sooner', daemon.horizon_line(items))

    def test_horizon_milestones_expose_their_domain(self):
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / 'P.md'
            note.write_text('---\ndomain: academic\nstatus: active\nmilestones:\n  - date: 2026-11-14\n    event: X\n---\n')
            out = horizon.scan_horizon(Path(tmp), reference_date=dt.date(2026, 11, 13))
            self.assertEqual(out['milestones'][0]['domain'], 'academic')


class PlaceholderCommentTests(Vault):
    """[ADVISE] A filled slot drops its stale 'not yet' note; real comments stay."""

    def test_placeholder_comment_is_dropped_on_the_filled_line_only(self):
        text = ('---\nstatus: active\nbiometrics:\n'
                '  wake-time: "13:00" # gerçek açıklama: partneri uyandırdı\n'
                '  sleep-time: null # Henüz uyunmadı (23:46 CET çalışma bloğu)\n'
                '---\nbody\n')
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        store.point(self.v, ts('08'), 'awake')
        store.power(self.v, [{'event_ts': ts('23'), 'event_type': 'Sleep', 'source_line': 's'}])
        store.point(self.v, ts('08', '2026-11-13'), 'awake')
        wake_debrief.write_prefill(self.v, DAY)
        after = path.read_text(encoding='utf-8')
        self.assertIn('  sleep-time: "23:00" # (23:46 CET çalışma bloğu)\n', after)
        self.assertNotIn('Henüz', after)
        self.assertIn('wake-time: "13:00" # gerçek açıklama: partneri uyandırdı', after)

    def test_explanatory_comments_on_filled_lines_are_preserved(self):
        text = '---\nstatus: active\nhabits:\n  deep-focus: null # tahmini; kesin değil\n  sleep-anchor: null # not yet reported\n---\nbody\n'
        out = wake_debrief.apply_prefill(text, {'deep-focus': True, 'sleep-anchor': False})
        self.assertIn('deep-focus: true # tahmini; kesin değil', out)
        self.assertIn('sleep-anchor: false\n', out)
        self.assertNotIn('not yet', out)


class LongSessionTests(Vault):
    """[ADVISE] A continuous session is not split at 24h; idle gaps and 30h are."""

    def spans(self, start, end, step=120, reason='app_switch'):
        rows = [('a', 'A', 'other', 0, t, t + step - 10, step - 10, 'x', reason) for t in range(start, end, step)]
        with contextlib.closing(sqlite3.connect(store.db_path(self.v))) as db:
            db.executemany('INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES(?,?,?,?,?,?,?,?,?)', rows)
            db.commit()

    def day(self, timestamp):
        direct = store.waking_day(self.v, timestamp)
        self.assertEqual(direct, store.waking_day(self.v, timestamp, store.snapshot(self.v)))
        return direct

    def test_continuous_activity_carries_past_24h_until_the_hard_cap(self):
        wake = ts('10', '2026-11-10')
        store.point(self.v, wake, 'awake')
        self.spans(wake, wake + 29 * 3600)
        self.assertEqual(self.day(wake + 25 * 3600), '2026-11-10')
        self.assertEqual(self.day(wake + 28 * 3600), '2026-11-10')

    def test_hard_cap_rolls_over_even_if_activity_never_stops(self):
        wake = ts('10', '2026-11-10')
        store.point(self.v, wake, 'awake')
        self.spans(wake, wake + 32 * 3600)
        self.assertEqual(self.day(wake + 31 * 3600), dt.datetime.fromtimestamp(wake + 31 * 3600).date().isoformat())

    def test_a_thirty_minute_gap_after_24h_rolls_the_day_over(self):
        wake = ts('10', '2026-11-10')
        store.point(self.v, wake, 'awake')
        self.spans(wake, wake + 25 * 3600)
        self.spans(wake + 25 * 3600 + 3600, wake + 27 * 3600)
        after_gap = wake + 27 * 3600 - 300
        self.assertEqual(self.day(after_gap), dt.datetime.fromtimestamp(after_gap).date().isoformat())
        self.assertEqual(self.day(wake + 23 * 3600), '2026-11-10')  # before the 24h mark nothing changes

    def test_short_idle_blips_do_not_split_a_long_session(self):
        wake = ts('10', '2026-11-10')
        store.point(self.v, wake, 'awake')
        self.spans(wake, wake + 24 * 3600 + 600)
        self.spans(wake + 24 * 3600 + 600 + 600, wake + 27 * 3600)  # 10 minute blip
        self.assertEqual(self.day(wake + 26 * 3600), '2026-11-10')

    def test_a_missing_awake_tap_still_rolls_over_after_24h_without_activity(self):
        wake = ts('13', '2026-11-10')
        store.point(self.v, wake, 'awake')
        self.assertEqual(self.day(wake + 26 * 3600), '2026-11-11')


class LogRotationTests(unittest.TestCase):
    """[ADVISE] Daemon logs are bounded."""

    def test_rotating_stream_keeps_two_backups_under_the_size_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'pulse.log'
            stream = daemon.RotatingStream(path, max_bytes=400, backups=2)
            for n in range(200):
                stream.write(f'line {n} ' + 'x' * 30 + '\n')
            stream.close()
            names = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(names, ['pulse.log', 'pulse.log.1', 'pulse.log.2'])
            self.assertTrue(all(p.stat().st_size <= 400 + 80 for p in Path(tmp).iterdir()))
            self.assertIn('line 199', path.read_text())

    def test_launchd_redirect_files_are_rotated_when_oversized(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            logs = vault / '.understory/logs'
            logs.mkdir(parents=True)
            (logs / 'pulse.err.log').write_text('e' * 5000)
            (logs / 'pulse.out.log').write_text('small')
            daemon.rotate_launchd_logs(vault, max_bytes=2000)
            self.assertEqual((logs / 'pulse.err.log').stat().st_size, 0)
            self.assertEqual((logs / 'pulse.err.log.1').stat().st_size, 5000)
            self.assertEqual((logs / 'pulse.out.log').read_text(), 'small')
            self.assertFalse((logs / 'pulse.out.log.1').exists())

    def test_run_installs_the_rotating_stream_for_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            (vault / '.understory/logs').mkdir(parents=True)
            original = sys.stderr
            try:
                stream = daemon.install_logging(vault)
                print('Pulse: diagnostic', file=sys.stderr)
                stream.flush()
                self.assertIn('Pulse: diagnostic', (vault / '.understory/logs/pulse.log').read_text())
            finally:
                sys.stderr = original
                sys.stdout = sys.__stdout__


if __name__ == '__main__':
    unittest.main()

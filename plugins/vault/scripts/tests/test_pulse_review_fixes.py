"""Regressions for the Opus 5.5 review of Pulse / Evidence / Wake-Debrief.

Each class names the review item it pins. Stores are disposable; no live OS,
network, Whisper, or launchd calls are made.
"""
import contextlib
import datetime as dt
import fcntl
import importlib
import json
import os
import plistlib
import random
import re
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import horizon
import pulse_store as store
import pulse_sources as sources
import pulse_telegram as telegram
import pulse_daemon as daemon
import day_evidence
import wake_debrief
from frontmatter import parse_note_header
from pulse_daemon import Sampler
from study import ledger

DAY = '2026-11-12'


def ts(hour, day=DAY, minute=0):
    return int(dt.datetime.fromisoformat(f'{day}T{hour}:{minute:02d}:00').timestamp())


# Faithful trimmed copy of the live comment-rich 40_Journal/2026-11-09.md header
# (ADR-0033 trailing comments, confirmed wake-time, deep-focus true, gear-5).
COMMENT_RICH = '''---
type: daily-cockpit
date: 2026-11-09
status: active

# Biogenic Ground Truth (ADR 0021)
biometrics:
  wake-time: "13:00" # 8'i 9'a bağlayan gece 05:00 yatışı sonrası partneri tarafından 13:00'te uyandırıldı
  sleep-time: null # Henüz uyunmadı (23:46 CET çalışma bloğu)
  sleep-duration-hours: 8.0 # 05:00 - 13:00 uyku süresi
  sleep-quality: good

habits:
  sleep-anchor: false # Sirkadiyen kayma: 05:00 yatış, 13:00 uyanış
  deep-focus: true # Gece bloğunda 66 dakikalık tam süreli ETS GRE simülasyonu
  physical-movement: false # Gün içi planlı hareket/egzersiz yok
  concept-synthesis: true # Perjury kartı eklendi
  oral-hygiene: null # Gece yatış rutini henüz gerçekleşmedi
  scalp-routine: null # Gece yatış rutini henüz gerçekleşmedi
  finasteride: null # Henüz alınmadı
  supplements: null # Henüz alınmadı
  skin-care: null # Gece yatış rutini henüz gerçekleşmedi

pursuit-sprints:
  polito-drills: false # ECAI dersi ve çalışması yapılmadı
  gre-quant-set: true # ETS Practice Test 3 Quant bölümü 25/27
  phd-faculty-action: true # Prof. Lazarescu'dan resmi JEPA tez kabulü BUGÜN geldi

gear-5:
  study-minutes: 100 # 66 dk tam süreli sınav simülasyonu + 34 dk soru analizi
  fsrs-cards: 110 # srs_reviews içinde 9 Kasım tarihine kaydedilmiş tekrar sayısı
  cannabis-doses: 0 # Gün içi kullanım bildirilmedi

effort-telemetry:
  vitality:
    score: 5
    proof: "05:00-13:00 arası 8.0 saat dinlendirici uyku alındı."
---

# Günlük — 9 Kasım 2026, Pazartesi

Gövde metni aynen korunmalı.
'''


def comments(text):
    return sorted(m.group(0).strip() for line in text.splitlines() for m in [re.search(r'(?:^|\s)#.*$', line)] if m)


class SurgicalPrefillTests(unittest.TestCase):
    """[BLOCK 1] Line-preserving frontmatter; never clobber confirmed values."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def write(self, text, day=DAY):
        path = self.v / f'40_Journal/{day}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def observe_full_day(self):
        store.point(self.v, ts('08'), 'awake')
        store.point(self.v, ts('09'), 'hard_work_start')
        store.point(self.v, ts('12'), 'done')
        store.power(self.v, [{'event_ts': ts('23'), 'event_type': 'Sleep', 'source_line': 'sleep'}])
        store.point(self.v, ts('08', '2026-11-13'), 'awake')

    def test_comment_rich_note_with_confirmed_values_is_byte_identical(self):
        text = COMMENT_RICH.replace('2026-11-09', DAY)
        path = self.write(text)
        self.observe_full_day()
        wake_debrief.write_prefill(self.v, DAY)
        after = path.read_text(encoding='utf-8')
        # Observed wake 08:00, deep 180 and study 180 must NOT replace confirmed
        # "13:00" / deep-focus true / study-minutes 100 / fsrs-cards 110.
        self.assertIn('wake-time: "13:00" # 8\'i 9\'a', after)
        self.assertIn('deep-focus: true # Gece bloğunda', after)
        self.assertIn('study-minutes: 100 # 66 dk', after)
        self.assertGreaterEqual(len(comments(text)), 18)
        # Every explanatory ADR-0033 comment survives; only the stale "Henüz uyunmadı"
        # placeholder on the slot that was just filled is dropped.
        stale = "# Henüz uyunmadı (23:46 CET çalışma bloğu)"
        self.assertEqual(comments(after), sorted([c for c in comments(text) if c != stale] + ["# (23:46 CET çalışma bloğu)"]))
        # Only the single null slot with an observation (sleep-time) may differ.
        changed = [(a, b) for a, b in zip(text.splitlines(), after.splitlines()) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertTrue(changed[0][0].lstrip().startswith('sleep-time: null #'))
        self.assertEqual(changed[0][1], '  sleep-time: "23:00" # (23:46 CET çalışma bloğu)')
        self.assertEqual(len(text.splitlines()), len(after.splitlines()))
        self.assertTrue(after.endswith('Gövde metni aynen korunmalı.\n'))

    def test_copy_with_no_observation_is_never_rewritten(self):
        path = self.write(COMMENT_RICH.replace('2026-11-09', DAY))
        before = path.read_bytes()
        wake_debrief.write_prefill(self.v, DAY)
        self.assertEqual(path.read_bytes(), before)

    def test_null_slots_fill_keep_comments_and_use_gear_5(self):
        text = '''---
status: active
biometrics:
  wake-time: null # tahmini
  sleep-time:
habits:
  deep-focus: null # raporlandı
  sleep-anchor: # boş
gear-5:
  study-minutes: null # kesin değil
  fsrs-cards: null
  cannabis-doses: null # dokunma
---
body
'''
        path = self.write(text)
        self.observe_full_day()
        con = sqlite3.connect(self.v / '.understory/srs.sqlite')
        con.executescript("CREATE TABLE srs_cards(card_id TEXT,kind TEXT,deck TEXT,doc_path TEXT); CREATE TABLE srs_reviews(card_id TEXT,review_timestamp INTEGER,review_latency_ms INTEGER); INSERT INTO srs_cards VALUES('c','card','D','20_Concepts/P.md');")
        con.execute("INSERT INTO srs_reviews VALUES('c',?,60000)", (ts('10'),))
        con.commit(); con.close()
        wake_debrief.write_prefill(self.v, DAY)
        after = path.read_text(encoding='utf-8')
        fm = parse_note_header(after).frontmatter
        self.assertEqual(fm['biometrics']['wake-time'], '08:00')
        self.assertEqual(fm['biometrics']['sleep-time'], '23:00')
        self.assertEqual(fm['gear-5']['study-minutes'], 181)
        self.assertEqual(fm['gear-5']['fsrs-cards'], 1)
        self.assertIsNone(fm['gear-5']['cannabis-doses'])
        self.assertIn('wake-time: "08:00" # tahmini', after)
        self.assertIn('study-minutes: 181 # kesin değil', after)
        self.assertIn('cannabis-doses: null # dokunma', after)
        self.assertIn('deep-focus: true # raporlandı', after)
        self.assertIn('sleep-anchor: # boş', after)  # nothing observed: untouched
        self.assertNotRegex(after, r'(?m)^(study-minutes|fsrs-cards):')
        self.assertEqual(after.count('study-minutes'), 1)

    def test_missing_gear_5_block_is_created_without_top_level_duplicates(self):
        path = self.write('---\nstatus: active # aktif\nbiometrics:\n  wake-time: null\n---\nbody\n')
        self.observe_full_day()
        wake_debrief.write_prefill(self.v, DAY)
        after = path.read_text(encoding='utf-8')
        fm = parse_note_header(after).frontmatter
        self.assertEqual(fm['gear-5']['study-minutes'], 180)
        self.assertNotIn('study-minutes', {k for k in fm if k != 'gear-5'})
        self.assertIn('status: active # aktif', after)
        self.assertTrue(after.endswith('---\nbody\n'))

    def test_existing_top_level_study_minutes_are_not_duplicated_into_gear_5(self):
        path = self.write('---\nstatus: active\nstudy-minutes: null # eski şema\n---\nbody\n')
        self.observe_full_day()
        wake_debrief.write_prefill(self.v, DAY)
        self.assertEqual(path.read_text(encoding='utf-8').count('study-minutes'), 1)

    def test_frozen_note_still_refuses(self):
        path = self.write('---\nstatus: frozen\n---\nx\n')
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            wake_debrief.write_prefill(self.v, DAY)
        self.assertEqual(path.read_bytes(), before)

    def test_voice_ingest_never_calls_prefill_and_only_appends_voice_section(self):
        text = COMMENT_RICH.replace('2026-11-09', DAY)
        path = self.write(text)
        before_frontmatter = text.split('---\n', 2)[1]
        self.observe_full_day()
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        with patch.object(wake_debrief, 'write_prefill', side_effect=AssertionError('voice ingest must not prefill')):
            bot.drain([{'update_id': 1, 'message': {'message_id': 5, 'date': ts('21'), 'chat': {'id': 42}, 'voice': {'file_id': 'v'}}}], ts('22'))
        after = path.read_text(encoding='utf-8')
        self.assertEqual(after.split('---\n', 2)[1], before_frontmatter)
        self.assertIn('## Voice dump', after)
        self.assertIn('merhaba', after)
        self.assertEqual(comments(after.split('---\n', 2)[1]), comments(before_frontmatter))

    def test_new_scaffolded_note_for_voice_keeps_scaffold_frontmatter(self):
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        with patch.object(wake_debrief, 'write_prefill', side_effect=AssertionError('no prefill')):
            bot.drain([{'update_id': 1, 'message': {'message_id': 5, 'date': ts('21'), 'chat': {'id': 42}, 'voice': {'file_id': 'v'}}}], ts('22'))
        self.assertIn('merhaba', (self.v / f'40_Journal/{DAY}.md').read_text(encoding='utf-8'))


class FakeTelegram:
    def __init__(self):
        self.files = []
        self.sent = []

    def call(self, method, payload):
        if method == 'getFile':
            self.files.append(payload['file_id'])
            return {'file_path': 'voice/test.oga'}
        if method == 'getUpdates':
            return []
        self.sent.append((method, payload))
        return {}

    def download(self, path):
        return b'fake audio'


class HorizonMilestoneTests(unittest.TestCase):
    """[BLOCK 2] sitting-status gates only target-date, never dated milestones."""

    def make(self, root, status):
        folder = root / f'30_Academic Operations/{status}'
        folder.mkdir(parents=True)
        (folder / 'PURSUIT.md').write_text(
            f'---\nstatus: active\nsitting-status: {status}\ntarget-date: 2026-11-18\nmilestones:\n'
            '  - date: 2026-11-08\n    event: "Purchase Official ETS GRE Test Seat Online"\n    done: false\n---\n')
        os.utime(folder / 'PURSUIT.md', (ts('09', '2026-10-01'), ts('09', '2026-10-01')))

    def test_aspirational_milestones_survive_while_target_date_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for status in ('aspirational', 'unbooked', 'booked'):
                self.make(root, status)
            out = horizon.scan_horizon(root, reference_date=dt.date(2026, 11, 13))
            self.assertEqual([r['rel_path'] for r in out['deadlines']], ['30_Academic Operations/booked/PURSUIT.md'])
            self.assertEqual(sorted(r['rel_path'] for r in out['milestones']),
                             ['30_Academic Operations/aspirational/PURSUIT.md', '30_Academic Operations/booked/PURSUIT.md',
                              '30_Academic Operations/unbooked/PURSUIT.md'])
            self.assertTrue(all(r['event'].startswith('Purchase Official ETS') and r['is_overdue'] for r in out['milestones']))

    def test_overdue_aspirational_milestone_fires_stale_milestone_but_target_date_does_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make(root, 'aspirational')
            out = day_evidence.compile_evidence(root, DAY, DAY, today=dt.date(2026, 11, 13), as_of=ts('20'))
            self.assertEqual([m['event'] for m in out['horizon']['milestones']], ['Purchase Official ETS GRE Test Seat Online'])
            self.assertEqual(out['horizon']['deadlines'], [])
            stale = [c for c in out['contradictions'] if c['id'] == 'CON_STALE_MILESTONE']
            self.assertEqual(len(stale), 1)
            self.assertEqual(stale[0]['sources'], ['30_Academic Operations/aspirational/PURSUIT.md'])


class WakingDayScaleTests(unittest.TestCase):
    """[BLOCK 3 + 5] Bounded indexed waking_day(); stale wake never swallows days."""

    def build_90_days(self, root):
        store.initialize(root)
        start = dt.datetime(2026, 8, 15, 12, 0)
        spans, power, points = [], [], []
        for d in range(90):
            wake = start + dt.timedelta(days=d)
            wake_ts = int(wake.timestamp())
            day = wake.date().isoformat()
            power.append((wake_ts - 28800, 'Sleep', 'sleep'))
            power.append((wake_ts, 'UserWake', 'wake'))
            for k in range(1, 11):
                power.append((wake_ts + k * 5400, 'DarkWake', 'dark'))
            points.append((wake_ts, 'telegram_button', 'awake', day, None, f'a{d}'))
            for k in range(6):
                points.append((wake_ts + 3600 * (k + 1), 'cli', 'off_the_rails', day, None, f'p{d}-{k}'))
            for k in range(480):  # one span / 2 minutes across a 16h awake day
                s = wake_ts + k * 120
                spans.append((f'bundle.{k % 7}', 'App', 'other', 0, s, s + 110, 110, day, 'app_switch'))
        with contextlib.closing(sqlite3.connect(store.db_path(root))) as db:
            db.executemany('INSERT INTO power_events(event_ts,event_type,source_line) VALUES(?,?,?)', power)
            db.executemany('INSERT INTO point_events(event_ts,source,event_kind,waking_day,payload_json,external_key) VALUES(?,?,?,?,?,?)', points)
            db.executemany('INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES(?,?,?,?,?,?,?,?,?)', spans)
            db.commit()
        return start

    def test_waking_day_runs_in_milliseconds_at_90_days_of_realistic_density(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            start = self.build_90_days(root)
            probes = [int((start + dt.timedelta(days=89, hours=h)).timestamp()) for h in (1, 3, 6, 9, 12, 15)]
            probes += [int((start + dt.timedelta(days=d, hours=2)).timestamp()) for d in (0, 17, 44, 71, 88)]
            store.waking_day(root, probes[0])  # warm SQLite page cache and imports
            elapsed = []
            for probe in probes * 2:
                began = time.perf_counter()
                store.waking_day(root, probe)
                elapsed.append(time.perf_counter() - began)
            average_ms = 1000 * sum(elapsed) / len(elapsed)
            self.assertLess(average_ms, 50, f'waking_day averaged {average_ms:.1f} ms')
            self.assertLess(1000 * max(elapsed), 250)

    def test_indexed_waking_day_matches_in_memory_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            start = self.build_90_days(root)
            data = store.snapshot(root)
            rng = random.Random(7)
            lo, hi = int(start.timestamp()), int((start + dt.timedelta(days=90)).timestamp())
            for _ in range(40):
                probe = rng.randrange(lo, hi)
                self.assertEqual(store.waking_day(root, probe), store.waking_day(root, probe, data), probe)

    def test_boundaries_scale_linearithmically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_90_days(root)
            data = store.snapshot(root)
            began = time.perf_counter()
            found = store.boundaries(data)
            self.assertLess(time.perf_counter() - began, 1.0)
            self.assertEqual(len(found), 90)

    def test_stale_wake_does_not_collapse_following_days_without_awake_or_sleep_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            store.point(root, ts('13', '2026-11-10'), 'awake')
            sampler = Sampler(root)
            for day in ('2026-11-10', '2026-11-11', '2026-11-12'):
                for minute in (0, 1):
                    sampler.tick(ts('15', day, minute), 'study.app', 'Study', 0, 'study')
                sampler.close('sleep')
            spans = store.snapshot(root)['heartbeat_spans']
            self.assertEqual([s['waking_day'] for s in spans], ['2026-11-10', '2026-11-11', '2026-11-12'])

    def test_after_midnight_carry_still_attaches_to_open_day_within_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            store.point(root, ts('12'), 'awake')
            self.assertEqual(store.waking_day(root, ts('03', '2026-11-13', 20)), DAY)
            self.assertEqual(store.waking_day(root, ts('23', DAY)), DAY)
            self.assertEqual(store.waking_day(root, ts('13', '2026-11-13')), '2026-11-13')  # 25h later

    def test_sampler_caches_day_and_invalidates_on_new_boundary_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            store.point(root, ts('12'), 'awake')
            sampler = Sampler(root)
            with patch.object(store, 'waking_day', wraps=store.waking_day) as spy:
                for k in range(10):
                    sampler.tick(ts('13') + 5 * k, 'a', 'A', 0, 'other')
                self.assertEqual(spy.call_count, 1)
                store.point(root, ts('13', minute=30), 'awake')
                sampler.tick(ts('13') + 50, 'a', 'A', 0, 'other')
                self.assertEqual(spy.call_count, 2)

    def test_nudge_does_not_reload_whole_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            store.point(root, ts('12'), 'awake')
            with patch.object(store, 'snapshot', side_effect=AssertionError('nudge must use bounded queries')):
                self.assertFalse(daemon.nudge(root, ts('12', minute=5), lambda text: None))


class PmsetParsingTests(unittest.TestCase):
    """[BLOCK 4] Wake Requests scheduling lines are not wake transitions."""

    REAL = '\n'.join([
        '2026-11-12 11:59:58 +0100 Assertions          \tPID 123(powerd) Created InternalPreventSleep "com.apple.powermanagement.tcpkeepalive" 00:00:00 id:0x0',
        '2026-11-12 12:00:00 +0100 Wake                \tWake from Deep Idle [CDNVA] : due to EC.LidOpen/Lid Open Using AC (Charge:100%) 8 secs',
        '2026-11-12 12:00:09 +0100 Wake Requests       \t[process=mDNSResponder request=Maintenance deltaSecs=3600 wakeAt=2026-11-12 13:00:09 info="com.apple.mDNSResponder.maintenance"]',
        '2026-11-12 12:00:10 +0100 Wake Requests       \t[process=powerd request=TimerPlugin deltaSecs=7200 wakeAt=2026-11-12 14:00:10 info="com.apple.alarm.user-visible-Weekly"]',
        '2026-11-12 13:30:02 +0100 DarkWake            \tDarkWake from Deep Idle [CDN] : due to NUB.SPMISw3IRQ nub-spmi0.0x02 rtc/Network Using AC (Charge:100%) 5 secs',
        '2026-11-12 13:30:40 +0100 Sleep               \tEntering Sleep state due to \'Maintenance Sleep\':TCPKeepAlive=active Using AC (Charge:100%) 2 secs',
        '2026-11-12 23:41:11 +0100 Sleep               \tEntering Sleep state due to \'Clamshell Sleep\':TCPKeepAlive=active Using Batt (Charge:61%) 12 secs',
        '2026-11-13 08:02:00 +0100 Wake Requests       \t[process=kernel_task request=UserWake deltaSecs=0 wakeAt=2026-11-13 08:02:00 info="x"]',
        '2026-11-13 08:02:05 +0100 Wake                \tWake from Normal Sleep [CDNVA] : due to EC.LidOpen/Lid Open Using Batt (Charge:61%) 6 secs',
        'garbage line without timestamp',
    ])

    def test_only_timestamped_state_transitions_are_parsed(self):
        events = sources.parse_pmset(self.REAL)
        self.assertEqual([(dt.datetime.fromtimestamp(e['event_ts']).strftime('%m-%d %H:%M:%S'), e['event_type']) for e in events], [
            ('11-12 12:00:00', 'UserWake'), ('11-12 13:30:02', 'DarkWake'), ('11-12 13:30:40', 'Sleep'),
            ('11-12 23:41:11', 'Sleep'), ('11-13 08:02:05', 'UserWake')])
        self.assertTrue(all('Wake Requests' not in e['source_line'] for e in events))

    def test_wake_requests_never_create_waking_day_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            store.power(root, sources.parse_pmset(self.REAL))
            sampler = Sampler(root)
            sampler.tick(ts('12', minute=1), 'a', 'A', 0, 'other')
            sampler.tick(ts('12', minute=2), 'a', 'A', 0, 'other')
            sampler.close('shutdown')
            wake_times = [dt.datetime.fromtimestamp(t).strftime('%H:%M:%S') for t in store.boundaries(store.snapshot(root))]
            self.assertNotIn('08:02:00', wake_times)
            self.assertEqual(len(store.snapshot(root)['power_events']), 5)


class GameDetectionTests(unittest.TestCase):
    """[HIGH 7] Check bundle_id before the macOS localized app name."""

    def test_league_lobby_bundle_is_excluded_even_when_name_is_league_of_legends(self):
        detect = sources.is_game
        for bundle in ('com.riotgames.LeagueofLegends.LeagueClientUx', 'com.riotgames.LeagueofLegends.LeagueClient',
                       'com.riotgames.RiotClientServices'):
            self.assertFalse(detect(bundle, 'League of Legends', '', [], {}), bundle)
        self.assertFalse(detect('com.riotgames.LeagueofLegends.LeagueClientUx', 'League of Legends', '',
                                ['/Applications/League of Legends.app/Contents/LoL/LeagueofLegends'], {}))
        self.assertTrue(detect('com.riotgames.LeagueofLegends.LeagueofLegends', 'LeagueofLegends', '', [], {}))
        self.assertTrue(detect('com.riotgames.RiotClient', 'Riot Client', '', [], {}))


class ClassificationTests(unittest.TestCase):
    """[ADVISE] T3 Code / terminal / editor are build tools, not `other`."""

    def test_dev_workbench_apps_classify_as_build(self):
        for bundle in ('com.apple.Terminal', 'com.googlecode.iterm2', 'com.mitchellh.ghostty',
                       'com.microsoft.VSCode', 'com.todesktop.230313mzl4w4u92', 'dev.zed.Zed'):
            self.assertEqual(sources.classify(bundle, False, {}), 'build', bundle)
        for bundle in ('com.t3tools.t3code', 'com.openai.codex', 'com.openai.chat', 'com.google.antigravity'):
            self.assertEqual(sources.classify(bundle, False, {}), 'ai_deep', bundle)  # ADR-0028: Deep study lives in AI threads
        self.assertEqual(sources.classify('md.obsidian', False, {}), 'learning_adjacent')
        self.assertEqual(sources.classify('net.whatsapp.WhatsApp', False, {}), 'comms')
        self.assertEqual(sources.classify('com.t3tools.t3code', False, {'bundle_categories': {'com.t3tools.t3code': 'study'}}), 'study')
        self.assertEqual(sources.classify('x', True, {}), 'game')
        self.assertEqual(sources.classify('org.mozilla.firefox', False, {}), 'browser')


class LaunchAgentTests(unittest.TestCase):
    """[HIGH 8] GUI-session plist with PATH and log destinations."""

    def test_rendered_plist_has_path_logs_and_aqua_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            decoded = plistlib.loads(daemon.launchagent(Path(tmp), '/opt/homebrew/bin/python3'))
            self.assertEqual(decoded['LimitLoadToSessionType'], 'Aqua')
            self.assertNotIn('ProcessType', decoded)
            self.assertEqual(decoded['EnvironmentVariables']['PATH'], '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin')
            logs = (Path(tmp).resolve() / '.understory/logs')
            self.assertEqual(Path(decoded['StandardOutPath']).parent, logs)
            self.assertEqual(Path(decoded['StandardErrorPath']).parent, logs)
            self.assertNotEqual(decoded['StandardOutPath'], decoded['StandardErrorPath'])
            self.assertTrue(decoded['KeepAlive'])
            self.assertFalse((Path(tmp) / '.understory').exists())

    def test_template_declares_the_same_keys(self):
        template = plistlib.loads((Path(__file__).parents[1] / 'templates/com.berkcalisir.fieldkit.pulse.plist').read_bytes())
        self.assertEqual(template['LimitLoadToSessionType'], 'Aqua')
        self.assertIn('PATH', template['EnvironmentVariables'])
        self.assertNotIn('ProcessType', template)

    def test_init_creates_the_log_directory_launchd_will_write_to(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(__import__('io').StringIO()):
                daemon.main(['init', '--vault', tmp])
            self.assertTrue((Path(tmp) / '.understory/logs').is_dir())


class TranscriptionFailureTests(unittest.TestCase):
    """[HIGH 8] Permanent transcription errors are diagnosed once, not retried forever."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def voice(self, bot, uid, mid):
        bot.drain([{'update_id': uid, 'message': {'message_id': mid, 'date': ts('10'), 'chat': {'id': 42}, 'voice': {'file_id': f'f{mid}'}}}], ts('10'))

    def test_missing_tooling_is_logged_once_and_not_retried_every_poll(self):
        calls = []

        def missing(path):
            calls.append(path)
            raise telegram.TranscriptionUnavailable('whisper-cli/ffmpeg not installed')
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=missing)
        stderr = __import__('io').StringIO()
        with contextlib.redirect_stderr(stderr):
            self.voice(bot, 1, 10)
            self.voice(bot, 2, 11)
            for _ in range(5):
                bot.retry_voice()
        self.assertEqual(len(calls), 1)
        self.assertEqual(stderr.getvalue().count('transcription unavailable'), 1)
        self.assertIn('whisper-cli/ffmpeg not installed', stderr.getvalue())
        self.assertIsNotNone(store.state(self.v, 'transcription_unavailable'))
        self.assertTrue(all(r['transcript'] == '' and (self.v / r['audio_path']).exists() for r in store.snapshot(self.v)['voice_dumps']))
        # A fresh process may try again once (the operator may have installed it).
        retry = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        retry.retry_voice()
        self.assertEqual(sorted(r['transcript'] for r in store.snapshot(self.v)['voice_dumps']), ['merhaba', 'merhaba'])

    def test_invalid_media_is_marked_permanent_and_skipped_on_later_polls(self):
        calls = []

        def invalid(path):
            calls.append(path)
            raise subprocess.CalledProcessError(1, ['ffmpeg'], stderr='Invalid data found when processing input')
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=invalid)
        stderr = __import__('io').StringIO()
        with contextlib.redirect_stderr(stderr):
            self.voice(bot, 1, 10)
            for _ in range(4):
                bot.retry_voice()
        self.assertEqual(len(calls), 1)
        failed = store.state(self.v, 'voice_failed:10')
        self.assertIn('invalid media', json.loads(failed)['reason'])
        self.assertIn('voice 10', stderr.getvalue())
        self.assertNotIn('secret', stderr.getvalue())

    def test_transient_timeouts_stop_after_three_attempts(self):
        calls = []

        def slow(path):
            calls.append(path)
            raise subprocess.TimeoutExpired('whisper-cli', 600)
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=slow)
        with contextlib.redirect_stderr(__import__('io').StringIO()):
            self.voice(bot, 1, 10)
            for _ in range(6):
                bot.retry_voice()
        self.assertEqual(len(calls), 3)
        self.assertIsNotNone(store.state(self.v, 'voice_failed:10'))

    def test_transcribe_local_raises_unavailable_without_tooling(self):
        with patch('importlib.util.find_spec', return_value=None), patch('shutil.which', return_value=None):
            with self.assertRaises(telegram.TranscriptionUnavailable):
                telegram.transcribe_local(Path('/nonexistent.ogg'))


class DrainResilienceTests(unittest.TestCase):
    """[HIGH 9] One bad update cannot stall later taps and voice dumps."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def updates(self):
        chat = {'id': 42}
        return [
            {'update_id': 1, 'message': {'message_id': 1, 'date': ts('10'), 'chat': chat, 'voice': {'file_id': 'broken'}}},
            {'update_id': 2, 'message': {'message_id': 2, 'date': ts('10', minute=1), 'chat': chat, 'text': 'Awake'}},
            {'update_id': 3, 'message': {'message_id': 3, 'date': ts('10', minute=2), 'chat': chat, 'voice': {'file_id': 'good'}}},
            {'update_id': 4, 'message': {'message_id': 4, 'date': ts('10', minute=3), 'chat': chat, 'text': 'Done'}},
        ]

    def bot(self, transport):
        return telegram.Telegram(self.v, {42}, transport, transcribe=lambda p: ('merhaba', 'tr'))

    def test_failed_getfile_does_not_abort_later_updates_and_is_quarantined(self):
        class Flaky(FakeTelegram):
            def call(self, method, payload):
                if method == 'getFile' and payload['file_id'] == 'broken':
                    raise RuntimeError('Telegram request failed')
                return super().call(method, payload)
        bot = self.bot(Flaky())
        with contextlib.redirect_stderr(__import__('io').StringIO()):
            bot.drain(self.updates(), ts('11'))
            snap = store.snapshot(self.v)
            self.assertEqual([p['event_kind'] for p in snap['point_events'] if p['event_kind'] in ('awake', 'done')], ['awake', 'done'])
            self.assertEqual([v['telegram_message_id'] for v in snap['voice_dumps']], [3])
            self.assertEqual(store.state(self.v, 'telegram_offset'), '5')
            self.assertIsNone(store.state(self.v, 'quarantine:1'))  # transient: still retryable
            for _ in range(2):
                bot.drain([], ts('11'))
        quarantined = json.loads(store.state(self.v, 'quarantine:1'))
        self.assertEqual(quarantined['update']['update_id'], 1)
        self.assertIn('RuntimeError', quarantined['reason'])
        with store.existing(store.db_path(self.v)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM pulse_state WHERE key LIKE 'inbox:%'").fetchone()[0], 0)
        self.assertEqual(store.state(self.v, 'telegram_offset'), '5')

    def test_permanent_client_error_is_quarantined_immediately(self):
        class TooBig(FakeTelegram):
            def call(self, method, payload):
                if method == 'getFile' and payload['file_id'] == 'broken':
                    raise telegram.TelegramError('file is too big', 400)
                return super().call(method, payload)
        bot = self.bot(TooBig())
        with contextlib.redirect_stderr(__import__('io').StringIO()):
            bot.drain(self.updates(), ts('11'))
        self.assertIn('too big', json.loads(store.state(self.v, 'quarantine:1'))['reason'])
        self.assertEqual(len(store.snapshot(self.v)['voice_dumps']), 1)

    def test_download_failure_is_also_isolated(self):
        class BadDownload(FakeTelegram):
            def call(self, method, payload):
                if method == 'getFile':
                    return {'file_path': payload['file_id']}
                return super().call(method, payload)

            def download(self, path):
                if path == 'broken':
                    raise OSError('connection reset')
                return b'ok'
        with contextlib.redirect_stderr(__import__('io').StringIO()):
            self.bot(BadDownload()).drain(self.updates(), ts('11'))
        self.assertEqual([v['telegram_message_id'] for v in store.snapshot(self.v)['voice_dumps']], [3])

    def test_callback_queries_are_not_requested_or_handled(self):
        seen = []

        class Spy(FakeTelegram):
            def call(self, method, payload):
                seen.append((method, payload))
                return super().call(method, payload)
        bot = self.bot(Spy())
        bot.poll()
        poll = next(p for m, p in seen if m == 'getUpdates')
        self.assertEqual(poll['allowed_updates'], ['message'])
        self.assertNotIn('callback_query', Path(telegram.__file__).read_text(encoding='utf-8'))


class AtomicJournalAppendTests(unittest.TestCase):
    """[HIGH 10] flock + same-directory temp + os.replace for journal appends."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        self.note = self.v / f'40_Journal/{DAY}.md'
        self.note.parent.mkdir(parents=True)
        self.note.write_text('---\nstatus: active\n---\n## Voice dump\n', encoding='utf-8')

    def voice(self, bot, uid, mid, minute):
        bot.drain([{'update_id': uid, 'message': {'message_id': mid, 'date': ts('10', minute=minute), 'chat': {'id': 42}, 'voice': {'file_id': f'f{mid}'}}}], ts('11'))

    def test_append_uses_same_directory_temp_file_and_os_replace(self):
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        replacements = []
        real = os.replace

        def spy(src, dst, *a, **k):
            replacements.append((Path(src), Path(dst)))
            return real(src, dst, *a, **k)
        with patch('os.replace', side_effect=spy):
            self.voice(bot, 1, 10, 0)
        self.assertEqual(len(replacements), 1)
        src, dst = replacements[0]
        self.assertEqual(src.parent, dst.parent)
        self.assertEqual(dst.resolve(), self.note.resolve())
        self.assertEqual([p.name for p in self.note.parent.iterdir()], [self.note.name])
        self.assertIn('merhaba', self.note.read_text(encoding='utf-8'))

    def test_stale_snapshot_is_detected_before_replace(self):
        original = self.note.read_bytes()
        changed = []

        def transform(text):
            if not changed:
                changed.append(True)
                self.note.write_text(text + 'racing edit\n', encoding='utf-8')
            return text + 'appended\n'
        store.update_note(self.v, self.note, transform)
        text = self.note.read_text(encoding='utf-8')
        self.assertIn('racing edit', text)
        self.assertIn('appended', text)
        self.assertNotEqual(self.note.read_bytes(), original)

    def test_flock_serializes_writers(self):
        entered = threading.Event()
        released = threading.Event()
        order = []

        def holder():
            with store.journal_lock(self.v):
                entered.set()
                released.wait(5)
                order.append('holder-done')
        thread = threading.Thread(target=holder)
        thread.start()
        entered.wait(5)

        def contender():
            store.update_note(self.v, self.note, lambda text: text + 'second\n')
            order.append('contender-done')
        other = threading.Thread(target=contender)
        other.start()
        time.sleep(0.3)
        self.assertEqual(order, [])
        released.set()
        thread.join(5)
        other.join(5)
        self.assertEqual(order, ['holder-done', 'contender-done'])
        lock = self.v / '.understory/journal.lock'
        self.assertTrue(lock.is_file())
        with lock.open('w') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)  # released

    def test_frozen_note_is_left_alone_and_transcript_stays_in_store(self):
        self.note.write_text('---\nstatus: frozen\n---\nx\n', encoding='utf-8')
        before = self.note.read_bytes()
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        self.voice(bot, 1, 10, 0)
        self.assertEqual(self.note.read_bytes(), before)
        self.assertEqual(store.snapshot(self.v)['voice_dumps'][0]['appended_to_note'], 0)


class EvidenceRuleTests(unittest.TestCase):
    """[HIGH 6] Rule 1 needs a positive claim; Rule 4 has a default study window."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def note(self, frontmatter, voice=''):
        path = self.v / f'40_Journal/{DAY}.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\n' + frontmatter + '---\n' + (f'## Voice dump\n{voice}\n' if voice else ''), encoding='utf-8')

    def ids(self, **kw):
        out = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=kw.pop('as_of', ts('20')), **kw)
        return [c['id'] for c in out['contradictions']]

    def test_frozen_status_alone_is_not_an_output_claim(self):
        self.note('status: frozen\nstudy-output: Solve set\n', "[10:00 · en] I didn't do it today.")
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_negative_notes_in_either_language_do_not_fire(self):
        for voice in ("I did not do any of it.", "Hiçbirini yapmadım, çözmedim.", "Couldn't finish anything, haven't started."):
            self.note('status: active\nstudy-output: Solve set\n', f'[10:00 · en] {voice}')
            self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids(), voice)

    def test_explicit_claim_flag_fires_before_and_after_freeze(self):
        for status in ('active', 'frozen'):
            self.note(f'status: {status}\nstudy-output: Solve set\nstudy-output-claimed: true\n')
            self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids(), status)

    def test_positive_sprint_flag_without_corroboration_fires_pre_freeze(self):
        self.note('status: active\npursuit-sprints:\n  gre-quant-set: true # çözüldü\n  polito-drills: false\n')
        found = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts('20'))['contradictions']
        hit = [c for c in found if c['id'] == 'CON_OUTPUT_UNCORROBORATED']
        self.assertEqual(len(hit), 1)
        self.assertTrue(any('pursuit-sprints' in s for s in hit[0]['sources']))

    def test_all_false_sprint_flags_are_honest_negatives(self):
        self.note('status: frozen\nstudy-output: Solve set\npursuit-sprints:\n  gre-quant-set: false\n  polito-drills: false\n')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_positive_voice_claim_fires_and_corroboration_silences_it(self):
        self.note('status: active\n', '[10:00 · en] I finished the problem set and solved the GRE section.')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())
        self.note('status: active\n', '[10:00 · tr] Problem setini bitirdim, soruları çözdüm.')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())
        store.point(self.v, ts('08'), 'awake')
        store.point(self.v, ts('09'), 'hard_work_start')
        store.point(self.v, ts('10'), 'done')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_database_voice_dump_counts_even_when_note_append_is_pending(self):
        self.note('status: active\n')
        with store.writer(self.v) as db:
            db.execute("INSERT INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(1,?,?,'.understory/voice/x','I completed the derivation.')", (ts('10'), DAY))
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def game(self, hour, category='game', is_game=True):
        sampler = Sampler(self.v)
        sampler.tick(ts(hour), 'g', 'Game', 0, category, is_game)
        sampler.tick(ts(hour) + 30, 'g', 'Game', 0, category, is_game)
        sampler.close('shutdown')

    def test_game_inside_default_wake_plus_12h_window_fires_when_output_uncorroborated(self):
        self.note('status: active\nstudy-output: Solve set\n')
        store.point(self.v, ts('08'), 'awake')
        self.game('15')
        self.assertIn('CON_GAME_DURING_WINDOW', self.ids())

    def test_game_after_default_window_or_with_corroboration_or_rest_does_not_fire(self):
        self.note('status: active\nstudy-output: Solve set\n')
        store.point(self.v, ts('08'), 'awake')
        self.game('21')
        self.assertNotIn('CON_GAME_DURING_WINDOW', self.ids())

    def test_default_window_is_suppressed_by_rest_declaration_and_by_corroborated_output(self):
        self.note('status: active\nstudy-output: Solve set\n')
        store.point(self.v, ts('08'), 'awake')
        store.declare_rest(self.v, DAY, ts('08', minute=5), phase='wake')
        self.game('15')
        self.assertNotIn('CON_GAME_DURING_WINDOW', self.ids())
        with tempfile.TemporaryDirectory() as other:
            other = Path(other)
            store.initialize(other)
            (other / '40_Journal').mkdir()
            (other / f'40_Journal/{DAY}.md').write_text('---\nstudy-output: Solve set\n---\n')
            store.point(other, ts('08'), 'awake')
            store.point(other, ts('09'), 'hard_work_start')
            store.point(other, ts('10'), 'done')
            sampler = Sampler(other)
            sampler.tick(ts('15'), 'g', 'Game', 0, 'game', True)
            sampler.tick(ts('15') + 30, 'g', 'Game', 0, 'game', True)
            sampler.close('shutdown')
            out = day_evidence.compile_evidence(other, DAY, DAY, as_of=ts('20'))
            self.assertNotIn('CON_GAME_DURING_WINDOW', [c['id'] for c in out['contradictions']])

    def test_authored_study_window_still_takes_precedence(self):
        self.note('status: active\nstudy-output: Solve set\nstudy-window: {start: "09:00", end: "12:00"}\n')
        store.point(self.v, ts('08'), 'awake')
        self.game('15')  # inside wake+12h, outside authored window
        self.assertNotIn('CON_GAME_DURING_WINDOW', self.ids())
        self.game('10')
        self.assertIn('CON_GAME_DURING_WINDOW', self.ids())

    def test_no_study_output_means_no_planned_window(self):
        self.note('status: active\n')
        store.point(self.v, ts('08'), 'awake')
        self.game('15')
        self.assertNotIn('CON_GAME_DURING_WINDOW', self.ids())


class EvidenceAttributionTests(unittest.TestCase):
    """[ADVISE] Machine caches and agent/bulk writes do not corroborate user work."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        (self.v / '40_Journal').mkdir()
        (self.v / f'40_Journal/{DAY}.md').write_text('---\nstatus: active\nstudy-output: Solve\nstudy-output-claimed: true\n---\n')
        store.point(self.v, ts('08'), 'awake')

    def touch(self, relative, hour, minute=0, second=0):
        path = self.v / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x')
        stamp = ts(hour, minute=minute) + second
        os.utime(path, (stamp, stamp))

    def compile(self):
        return day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts('20'))

    def ids(self):
        return [c['id'] for c in self.compile()['contradictions']]

    def test_understory_machine_cache_writes_are_not_build_activity(self):
        self.touch('.understory/conflicts.json', '09')
        self.touch('.understory/scripts/horizon.py', '09', 1)
        self.assertNotIn('CON_BUILD_BEFORE_STUDY', self.ids())
        self.assertFalse(day_evidence.is_build('.understory/conflicts.json'))
        self.assertTrue(day_evidence.is_build('docs/spec.md'))
        self.assertTrue(day_evidence.is_build('field-kit/plugins/vault/scripts/x.py'))

    def test_bulk_academic_write_does_not_corroborate_user_output(self):
        for n in range(8):
            self.touch(f'30_Academic Operations/GRE/Card {n}.md', '10', second=n)
        out = self.compile()
        self.assertIn('CON_OUTPUT_UNCORROBORATED', [c['id'] for c in out['contradictions']])
        self.assertIn('bulk', {e['attribution'] for e in day_evidence.attribute_edits(day_evidence.edit_evidence(self.v, ts('00'), ts('23')), [])})

    def test_single_user_edit_with_obsidian_focus_corroborates(self):
        self.touch('30_Academic Operations/GRE/Notes.md', '10')
        sampler = Sampler(self.v)
        sampler.tick(ts('10') - 60, 'md.obsidian', 'Obsidian', 0, 'other')
        sampler.tick(ts('10') + 30, 'md.obsidian', 'Obsidian', 0, 'other')
        sampler.close('shutdown')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())

    def test_edit_inside_agent_workbench_span_without_obsidian_focus_is_agent_write(self):
        self.touch('30_Academic Operations/GRE/Notes.md', '10')
        sampler = Sampler(self.v)
        sampler.tick(ts('10') - 60, 'com.t3tools.t3code', 'T3 Code', 0, 'build')
        sampler.tick(ts('10') + 30, 'com.t3tools.t3code', 'T3 Code', 0, 'build')
        sampler.close('shutdown')
        out = self.compile()
        self.assertIn('CON_OUTPUT_UNCORROBORATED', [c['id'] for c in out['contradictions']])

    def test_unattributed_single_edit_remains_corroborating(self):
        self.touch('20_Concepts/Proof.md', '09')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())


class BoundedPacketTests(unittest.TestCase):
    """[ADVISE] Trim only when the packet nears the cap."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        store.initialize(self.v)

    def test_small_packets_keep_every_item(self):
        for n in range(8):
            store.point(self.v, ts('09') + n, 'off_the_rails')
        with store.writer(self.v) as db:
            for n in range(7):
                db.execute("INSERT INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(?,?,?,'.understory/voice/x','short')", (n, ts('10'), DAY))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts('20'))
        self.assertLessEqual(len(json.dumps(out, ensure_ascii=False)), 8000)
        self.assertEqual(len(out['point_events']), 8)
        self.assertEqual(len(out['voice_dumps']), 7)
        self.assertFalse(out['truncated'])

    def test_oversized_packets_are_still_trimmed_and_flagged(self):
        with store.writer(self.v) as db:
            for n in range(40):
                db.execute("INSERT INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(?,?,?,'.understory/voice/x',?)", (n, ts('10'), DAY, 'text ' * 600))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, as_of=ts('20'))
        self.assertLessEqual(len(json.dumps(out, ensure_ascii=False)), 8000)
        self.assertTrue(out['truncated'])


class NudgeLineTests(unittest.TestCase):
    """[ADVISE] Horizon line names the milestone, not only the pursuit."""

    def test_nudge_names_nearest_milestone_event_with_date_and_pursuit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            folder = root / '30_Academic Operations/GRE'
            folder.mkdir(parents=True)
            (folder / 'PURSUIT.md').write_text('---\ntitle: GRE General\nstatus: active\nsitting-status: aspirational\ntarget-date: 2026-11-23\nmilestones:\n'
                                               '  - date: 2026-11-13\n    event: "Purchase Official ETS GRE Test Seat Online"\n    done: false\n---\n')
            store.point(root, ts('08'), 'awake')
            sampler = Sampler(root)
            for seconds in range(0, 5461, 30):
                sampler.tick(ts('09') + seconds, 'g', 'Game', 0, 'game', True)
            sent = []
            self.assertTrue(daemon.nudge(root, ts('09') + 5460, sent.append))
            self.assertIn('Purchase Official ETS GRE Test Seat Online', sent[0])
            self.assertIn('GRE General', sent[0])
            self.assertIn('2026-11-13', sent[0])


class LedgerIdleSubtractionTests(unittest.TestCase):
    """[ADVISE] ADR-0037: subtract recorded idle before applying the per-card cap."""

    def make(self, latencies):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.executescript('CREATE TABLE srs_cards(card_id TEXT, kind TEXT, deck TEXT); CREATE TABLE srs_reviews(card_id TEXT, review_timestamp INTEGER, review_latency_ms INTEGER);')
        db.execute("INSERT INTO srs_cards VALUES('c','card','D')")
        for stamp, ms in latencies:
            db.execute("INSERT INTO srs_reviews VALUES('c',?,?)", (stamp, ms))

        class Store:
            get_connection = lambda self: contextlib.nullcontext(db)
        return Store()

    def test_overlapping_idle_is_subtracted_before_the_cap(self):
        # review 1 spans [880,1000]: 90 s idle inside it -> 30 s active
        # review 2 spans [1720,2000]: no overlap -> 280 s (under the cap)
        # review 3 spans [3960,9000]: 4900 s idle -> 140 s active (not capped)
        store_ = self.make([(1000, 120000), (2000, 280000), (9000, 5040000)])
        result = ledger.retrieval_actuals(store_, 0, 10000, idle_intervals=[(900, 990), (4000, 8900)])
        self.assertEqual(result['idle_subtracted_seconds'], 90 + 4900)
        self.assertEqual(result['effective_minutes'], 7.5)
        self.assertEqual(result['capped_reviews_count'], 0)

    def test_overlapping_idle_intervals_are_merged_and_cap_applies_to_remainder(self):
        store_ = self.make([(9000, 5040000)])  # [3960, 9000]
        result = ledger.retrieval_actuals(store_, 0, 10000, idle_intervals=[(5000, 6000), (5500, 6500)])
        self.assertEqual(result['idle_subtracted_seconds'], 1500)
        self.assertEqual(result['effective_minutes'], 5.0)  # 5040 - 1500 = 3540 s -> cap 300 s
        self.assertEqual(result['capped_reviews_count'], 1)

    def test_without_idle_intervals_behavior_is_unchanged(self):
        store_ = self.make([(1000, 120000), (3000, 5040000)])
        plain = ledger.retrieval_actuals(store_, 0, 4000)
        self.assertEqual(plain['effective_minutes'], round((120 + 300) / 60, 1))
        self.assertEqual(plain['idle_subtracted_seconds'], 0)
        self.assertEqual(plain['capped_reviews_count'], 1)

    def test_compiler_derives_idle_intervals_from_idle_and_sleep_span_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store.initialize(root)
            with contextlib.closing(sqlite3.connect(root / '.understory/srs.sqlite')) as db:
                db.executescript("CREATE TABLE srs_cards(card_id TEXT,kind TEXT,deck TEXT,doc_path TEXT); CREATE TABLE srs_reviews(card_id TEXT,review_timestamp INTEGER,review_latency_ms INTEGER); INSERT INTO srs_cards VALUES('c','card','D','20_Concepts/P.md');")
                db.execute("INSERT INTO srs_reviews VALUES('c',?,280000)", (ts('10', minute=5),))  # shown 10:00:20, graded 10:05
                db.commit()
            store.point(root, ts('08'), 'awake')
            with store.writer(root) as db:
                # Active until 10:00, user idle 10:00 -> 10:04, active again 10:04.
                db.execute("INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES('a','A','other',0,?,?,60,?,'idle')", (ts('09', minute=59), ts('10'), DAY))
                db.execute("INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES('a','A','other',0,?,?,60,?,'app_switch')", (ts('10', minute=4), ts('10', minute=5), DAY))
            out = day_evidence.compile_evidence(root, DAY, DAY, as_of=ts('20'))
            # 280 s latency minus 220 s idle overlap (10:00:20..10:04:00) = 60 s
            self.assertEqual(out['retrieval']['effective_minutes'], 1.0)
            self.assertEqual(out['retrieval']['idle_subtracted_seconds'], 220)
            self.assertIn('idle', out['retrieval']['basis'])


if __name__ == '__main__':
    unittest.main()

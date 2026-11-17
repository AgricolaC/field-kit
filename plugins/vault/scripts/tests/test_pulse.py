"""Pulse public seams: disposable stores, no real OS/network/model calls."""
import contextlib
import importlib
import importlib.util
import json
import plistlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

BASE = 1794564000  # daytime; tests use explicit event dates rather than wall clock


class PulseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        for name in ('pulse_store', 'pulse_daemon', 'pulse_sources', 'pulse_telegram'):
            self.assertIsNotNone(importlib.util.find_spec(name), f'{name} capability is absent')
        self.store = importlib.import_module('pulse_store')
        self.daemon = importlib.import_module('pulse_daemon')
        self.sources = importlib.import_module('pulse_sources')
        self.telegram = importlib.import_module('pulse_telegram')

    def init(self):
        self.store.initialize(self.v)

    def test_missing_read_does_not_create_machine_directory(self):
        self.assertEqual(self.store.snapshot(self.v)['heartbeat_spans'], [])
        self.assertFalse((self.v / '.understory').exists())

    def test_explicit_migration_is_idempotent_and_future_schema_rejected(self):
        self.init()
        self.init()
        with self.store.writer(self.v) as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertTrue({'heartbeat_spans','inferred_domains','power_events','point_events','voice_dumps','nudge_events','rationalization_ledger','question_bank','debrief_metrics'} <= tables)
            db.execute('PRAGMA user_version=999')
        with self.assertRaises(ValueError):
            self.init()

    def test_sampler_merges_switches_idle_and_sleep_without_counting_gaps(self):
        self.init()
        sampler = self.daemon.Sampler(self.v)
        sampler.tick(BASE, 'study.app', 'Study', 0, 'study')
        sampler.tick(BASE+30, 'study.app', 'Study', 0, 'study')
        sampler.tick(BASE+60, 'build.app', 'Build', 0, 'build')
        sampler.tick(BASE+90, 'build.app', 'Build', 0, 'build')
        sampler.tick(BASE+500, 'game.app', 'Game', 0, 'game', True)
        sampler.tick(BASE+530, 'game.app', 'Game', 301, 'game', True)
        spans = self.store.snapshot(self.v)['heartbeat_spans']
        self.assertEqual([r['closed_reason'] for r in spans], ['app_switch','sleep','idle'])
        self.assertEqual(spans[0]['active_seconds'], 60)
        self.assertEqual(spans[1]['active_seconds'], 30)
        self.assertEqual(spans[2]['active_seconds'], 0)

    def test_sampler_respects_custom_idle_seconds(self):
        self.init()
        sampler = self.daemon.Sampler(self.v, idle_seconds=1800)
        sampler.tick(BASE, 'org.mozilla.firefox', 'Firefox', 0, 'browser')
        sampler.tick(BASE + 30, 'org.mozilla.firefox', 'Firefox', 1200, 'browser')
        spans = self.store.snapshot(self.v)['heartbeat_spans']
        self.assertEqual(spans[0]['closed_reason'], 'open')
        sampler.tick(BASE + 60, 'org.mozilla.firefox', 'Firefox', 1801, 'browser')
        spans = self.store.snapshot(self.v)['heartbeat_spans']
        self.assertEqual(spans[0]['closed_reason'], 'idle')

    def test_waking_day_ignores_darkwake_and_assigns_after_midnight_voice_to_prior_wake(self):
        self.init()
        import datetime as dt
        def ts(s): return int(dt.datetime.fromisoformat(s).timestamp())
        wake = ts('2026-11-12T12:00:00+01:00')
        self.store.point(self.v, wake, 'awake')
        self.store.power(self.v, [{'event_ts': ts('2026-11-13T02:00:00+01:00'), 'event_type':'DarkWake', 'source_line':'dark'}])
        self.assertEqual(self.store.waking_day(self.v, ts('2026-11-13T03:20:00+01:00')), '2026-11-12')
        self.store.power(self.v, [{'event_ts': ts('2026-11-13T03:30:00+01:00'), 'event_type':'Sleep','source_line':'sleep'}, {'event_ts':ts('2026-11-13T11:30:00+01:00'),'event_type':'UserWake','source_line':'wake'}])
        sampler = self.daemon.Sampler(self.v)
        sampler.tick(ts('2026-11-13T11:31:00+01:00'), 'study.app', 'Study', 0, 'study')
        sampler.tick(ts('2026-11-13T11:31:30+01:00'), 'study.app', 'Study', 0, 'study')
        self.assertEqual(self.store.waking_day(self.v, ts('2026-11-13T11:32:00+01:00')), '2026-11-13')

    def test_pmset_parser_distinguishes_user_and_dark_wakes(self):
        lines = '\n'.join([
            '2026-11-12 12:00:00 +0100 Wake                \tWake from Deep Idle [CDNVA] : due to EC.LidOpen/Lid Open Using AC (Charge:100%) 8 secs',
            '2026-11-12 12:00:09 +0100 Wake Requests       \t[process=mDNSResponder request=Maintenance deltaSecs=3600 wakeAt=2026-11-12 13:00:09 info="com.apple.mDNSResponder.maintenance"]',
            '2026-11-12 12:01:00 +0100 DarkWake            \tDarkWake from Deep Idle [CDN] : due to NUB.SPMISw3IRQ nub-spmi0.0x02 rtc/Network Using AC (Charge:100%) 5 secs',
            "2026-11-12 23:00:00 +0100 Sleep               \tEntering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:61%) 12 secs",
            'noise'])
        events = self.sources.parse_pmset(lines)
        self.assertEqual([r['event_type'] for r in events], ['UserWake','DarkWake','Sleep'])  # `Wake Requests` is a schedule, not a wake

    def test_browser_wal_snapshot_keeps_committed_visit_and_only_domain(self):
        self.init()
        sampler = self.daemon.Sampler(self.v)
        sampler.tick(BASE, 'org.mozilla.firefox', 'Firefox', 0, 'browser')
        sampler.tick(BASE+30, 'org.mozilla.firefox', 'Firefox', 0, 'browser')
        history = self.v / 'places.sqlite'
        with contextlib.closing(sqlite3.connect(history)) as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.executescript('CREATE TABLE moz_places(id INTEGER,url TEXT); CREATE TABLE moz_historyvisits(place_id INTEGER,visit_date INTEGER);')
            db.execute("INSERT INTO moz_places VALUES(1,'https://Example.org/private?secret=x')")
            db.execute('INSERT INTO moz_historyvisits VALUES(1,?)', ((BASE+10)*1000000,))
            db.commit()
            self.sources.attribute_browser(self.v, 'firefox', history)
        domains = self.store.snapshot(self.v)['inferred_domains']
        self.assertEqual([(r['domain'],r['confidence']) for r in domains], [('example.org','inferred')])
        self.sources.attribute_browser(self.v, 'firefox', history)
        self.assertEqual(len(self.store.snapshot(self.v)['inferred_domains']), 1)

    def test_chrome_safari_timestamp_conversion_and_privacy(self):
        self.init()
        sampler = self.daemon.Sampler(self.v)
        for browser,bundle,ddl,insert in [
            ('chrome','com.google.Chrome','CREATE TABLE urls(id INTEGER,url TEXT); CREATE TABLE visits(url INTEGER,visit_time INTEGER);', f"INSERT INTO urls VALUES(1,'https://user:password@chrome.test/a'); INSERT INTO visits VALUES(1,{(BASE+10+11644473600)*1000000});"),
            ('safari','com.apple.Safari','CREATE TABLE history_items(id INTEGER,url TEXT); CREATE TABLE history_visits(history_item INTEGER,visit_time REAL);', f"INSERT INTO history_items VALUES(1,'https://safari.test/a'); INSERT INTO history_visits VALUES(1,{BASE+10-978307200});")]:
            sampler.tick(BASE, bundle, browser, 0, 'browser')
            sampler.tick(BASE+30, bundle, browser, 0, 'browser')
            path=self.v/browser
            with contextlib.closing(sqlite3.connect(path)) as db: db.executescript(ddl+insert)
            self.sources.attribute_browser(self.v,browser,path)
            sampler.close('shutdown')
        self.assertEqual([r['domain'] for r in self.store.snapshot(self.v)['inferred_domains']], ['chrome.test','safari.test'])

    def test_game_detector_distinguishes_live_league_and_lobby_and_steam_children(self):
        detect = self.sources.is_game
        self.assertFalse(detect('lobby', 'LeagueClientUx', '', [], {}))
        # macOS reports the lobby's app_name as "League of Legends": the bundle id decides.
        self.assertFalse(detect('com.riotgames.LeagueofLegends.LeagueClientUx', 'League of Legends', '', [], {}))
        self.assertTrue(detect('com.riotgames.LeagueofLegends.LeagueofLegends', 'LeagueofLegends', '', [], {}))
        self.assertTrue(detect('live', 'LeagueofLegends', '', [], {}))
        self.assertTrue(detect('x', 'X', 'public.app-category.games', [], {}))
        self.assertTrue(detect('x', 'X', '', ['/Users/u/Library/Application Support/Steam/steamapps/game'], {}))
        self.assertTrue(detect('unknown', 'Game', '', ['/Applications/Steam.app/Contents/MacOS/steam_osx'], {}))
        self.assertTrue(detect('unknown', 'Game', '', ['/Applications/Epic Games Launcher.app/Contents/MacOS/EpicGamesLauncher'], {}))
        self.assertTrue(detect('com.riotgames.RiotClient', 'Riot Client', '', [], {}))
        self.assertTrue(detect('com.epicgames.EpicGamesLauncher', 'Epic Games Launcher', '', [], {}))

    def test_nudges_at_90_then_135_and_rest_cannot_be_declared_after_play(self):
        self.init()
        self.store.point(self.v, BASE, 'awake')
        day = self.store.waking_day(self.v, BASE)
        sampler = self.daemon.Sampler(self.v)
        for seconds in range(0, 8101, 30): sampler.tick(BASE+seconds, 'game','Game',0,'game',True)
        sent=[]
        self.assertTrue(self.daemon.nudge(self.v, BASE+5400, lambda t: sent.append(t)))
        self.assertFalse(self.daemon.nudge(self.v, BASE+5401, lambda t: sent.append(t)))
        self.assertTrue(self.daemon.nudge(self.v, BASE+8100, lambda t: sent.append(t)))
        self.assertEqual(len(sent),2)
        with self.assertRaises(ValueError): self.store.declare_rest(self.v, day, BASE+8101, phase='wake')

    def test_preplay_wake_rest_suppresses_only_that_day(self):
        self.init()
        self.store.point(self.v, BASE, 'awake')
        day=self.store.waking_day(self.v,BASE)
        with self.assertRaises(ValueError): self.store.declare_rest(self.v,day,BASE+1,phase='midday')
        self.store.declare_rest(self.v,day,BASE+1,phase='wake')
        s=self.daemon.Sampler(self.v)
        for seconds in range(0,5401,30): s.tick(BASE+seconds,'game','Game',0,'game',True)
        sent=[]
        self.assertFalse(self.daemon.nudge(self.v,BASE+5400,sent.append))
        self.assertEqual(self.store.snapshot(self.v)['nudge_events'][0]['suppressed_reason'],'rest_declaration')
        self.assertEqual(sent,[])

    def test_telegram_allowlist_dates_retry_and_confirmation_before_delete(self):
        self.init()
        self.store.point(self.v, BASE, 'awake')
        transport = FakeTelegram()
        bot = self.telegram.Telegram(self.v, {42}, transport, transcribe=lambda p: ('merhaba','tr'))
        bot.drain([
            {'update_id':1,'message':{'message_id':9,'date':BASE+10,'chat':{'id':7},'voice':{'file_id':'bad'}}},
            {'update_id':2,'message':{'message_id':10,'date':BASE+20,'chat':{'id':42},'voice':{'file_id':'good'}}},
            {'update_id':3,'message':{'message_id':11,'date':BASE+30,'chat':{'id':42},'text':'Hard work start'}},
            {'update_id':4,'message':{'message_id':12,'date':BASE+60,'chat':{'id':42},'text':'Done'}}], BASE+100000)
        snap=self.store.snapshot(self.v)
        self.assertEqual(len(snap['voice_dumps']),1)
        voice=snap['voice_dumps'][0]
        self.assertEqual(voice['message_ts'],BASE+20)
        self.assertTrue((self.v/voice['audio_path']).exists())
        note=self.v/'40_Journal'/f"{voice['waking_day']}.md"
        self.assertIn('## Voice dump',note.read_text())
        import datetime as dt
        from frontmatter import parse_note_header
        # Voice ingest only appends under `## Voice dump`; the wake interview owns prefill.
        self.assertNotIn(dt.datetime.fromtimestamp(BASE).strftime('wake-time: "%H:%M"'),note.read_text())
        self.assertEqual(note.read_text().count('merhaba'),1)
        bot.retry_voice()
        self.assertEqual(note.read_text().count('merhaba'),1)
        bot.confirm_voice(voice['id'],BASE+100001)
        self.assertFalse((self.v/voice['audio_path']).exists())
        row=self.store.snapshot(self.v)['voice_dumps'][0]
        self.assertEqual(row['confirmed_at'],BASE+100001)
        self.assertIsNotNone(row['audio_deleted_at'])
        self.assertEqual(transport.files,['good'])

    def test_missing_whisper_retains_audio_for_retry_without_acknowledging_transcript(self):
        self.init()
        def missing(p): raise self.telegram.TranscriptionUnavailable('Whisper not installed')
        bot=self.telegram.Telegram(self.v,{42},FakeTelegram(),transcribe=missing)
        with contextlib.redirect_stderr(__import__('io').StringIO()):
            bot.drain([{'update_id':1,'message':{'message_id':10,'date':BASE,'chat':{'id':42},'voice':{'file_id':'good'}}}],BASE)
        row=self.store.snapshot(self.v)['voice_dumps'][0]
        self.assertEqual(row['transcript'],'')
        self.assertTrue((self.v/row['audio_path']).exists())
        self.assertEqual(row['appended_to_note'],0)
        with self.assertRaises(ValueError): bot.confirm_voice(row['id'],BASE+1)

    def test_keychain_absence_and_launchagent_generation_have_no_live_effects(self):
        with patch('subprocess.run', side_effect=FileNotFoundError):
            self.assertIsNone(self.telegram.keychain_token())
        plist=self.daemon.launchagent(self.v, '/usr/bin/python3')
        decoded=plistlib.loads(plist)
        self.assertEqual(decoded['Label'],'com.berkcalisir.fieldkit.pulse')
        self.assertTrue(decoded['KeepAlive'])
        self.assertIn('run',decoded['ProgramArguments'])
        self.assertFalse((self.v/'.understory').exists())


class FakeTelegram:
    def __init__(self): self.files=[]; self.sent=[]
    def call(self, method, payload):
        if method=='getFile': self.files.append(payload['file_id']); return {'file_path':'voice/test.oga'}
        if method=='getUpdates': return []
        self.sent.append((method,payload)); return {}
    def download(self,path): return b'fake audio'

class PulseRuntimeTests(unittest.TestCase):
    def test_catchup_checks_parity_and_telemetry_and_imports_power_without_live_commands(self):
        self.assertIsNotNone(importlib.util.find_spec('pulse_daemon'),'daemon missing')
        import pulse_daemon as daemon
        import pulse_store as store
        with tempfile.TemporaryDirectory() as tmp:
            v=Path(tmp); store.initialize(v)
            calls=[]
            def run(args, **kwargs):
                calls.append(args)
                import subprocess
                if args[:3]==['pmset','-g','log']:
                    return subprocess.CompletedProcess(args,0,'2026-11-12 11:59:00 +0100 Wake Requests       \t[process=powerd request=TimerPlugin wakeAt=2026-11-12 12:00:00]\n2026-11-12 12:00:00 +0100 Wake                \tWake from Deep Idle [CDNVA] : due to EC.LidOpen/Lid Open Using AC (Charge:100%) 8 secs','')
                return subprocess.CompletedProcess(args,0,'','')
            with patch('subprocess.run', side_effect=run):
                report=daemon.catch_up(v, {'field_kit_root':'/source'}, None)
            self.assertEqual(len(store.snapshot(v)['power_events']),1)
            self.assertTrue(any('telemetry_sync.py' in str(c) and '--sync' in c for c in calls))
            self.assertTrue(any('--check' in c for c in calls))
            self.assertEqual(report['parity'],0)

    def test_osascript_notification_uses_arguments_not_interpolated_code(self):
        self.assertIsNotNone(importlib.util.find_spec('pulse_daemon'),'daemon missing')
        import pulse_daemon as daemon
        import subprocess
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0)) as run:
            daemon.notify('Quote " and secret $(touch /tmp/nope)')
        self.assertEqual(run.call_args.args[0][-1], 'Quote " and secret $(touch /tmp/nope)')

class PulseProjectionTests(unittest.TestCase):
    def test_projection_contains_all_pulse_and_debrief_modules_and_launch_template(self):
        from projection import EXPECTED_SYNC_FILES
        required={'pulse_store.py','pulse_sources.py','pulse_telegram.py','pulse_daemon.py','day_evidence.py','wake_debrief.py','templates/com.berkcalisir.fieldkit.pulse.plist'}
        self.assertTrue(required <= EXPECTED_SYNC_FILES, f'Missing projection: {required-EXPECTED_SYNC_FILES}')
        template=Path(__file__).parents[1]/'templates/com.berkcalisir.fieldkit.pulse.plist'
        self.assertTrue(template.is_file(),'LaunchAgent template missing')
        self.assertEqual(plistlib.loads(template.read_bytes())['Label'],'com.berkcalisir.fieldkit.pulse')

class PulseLifecycleTests(unittest.TestCase):
    def test_run_samples_and_closes_cleanly_with_mocked_appkit_os_and_signals(self):
        import signal
        import subprocess
        import types
        import pulse_daemon as daemon
        import pulse_store as store
        handlers={}
        class App:
            def bundleIdentifier(self): return 'study.app'
            def localizedName(self): return 'Study'
            def bundleURL(self): return None
            def processIdentifier(self): return 10
        class Workspace:
            @staticmethod
            def sharedWorkspace(): return Workspace()
            def frontmostApplication(self):
                handlers[signal.SIGTERM]()
                return App()
        def system(args,**kwargs):
            result='"HIDIdleTime" = 0' if args[0].endswith('ioreg') else '10 1 /Applications/Study.app/Contents/MacOS/Study' if args[0].endswith('/ps') else ''
            return subprocess.CompletedProcess(args,0,result,'')
        with tempfile.TemporaryDirectory() as tmp:
            v=Path(tmp)
            class RunLoop:
                @staticmethod
                def currentRunLoop(): return RunLoop()
                def runUntilDate_(self,date): pass
            class Date:
                @staticmethod
                def dateWithTimeIntervalSinceNow_(seconds): return seconds
            with patch.dict('sys.modules',{'AppKit':types.SimpleNamespace(NSWorkspace=Workspace,NSRunLoop=RunLoop,NSDate=Date)}), patch('signal.signal',side_effect=lambda s,h:handlers.update({s:h})), patch('subprocess.run',side_effect=system):
                daemon.run(v,{**daemon.DEFAULTS,'field_kit_root':'/source','bundle_categories':{'study.app':'study'}})
            rows=store.snapshot(v)['heartbeat_spans']
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['closed_reason'],'shutdown')
            self.assertEqual(rows[0]['category'],'study')

    def test_install_only_writes_a_reviewable_plist_and_never_loads_a_service(self):
        import pulse_daemon as daemon
        with tempfile.TemporaryDirectory() as tmp:
            v=Path(tmp); target=v/'launch.plist'
            with patch('subprocess.run',side_effect=AssertionError('No live service calls allowed')):
                with contextlib.redirect_stdout(__import__('io').StringIO()):
                    self.assertEqual(daemon.main(['install','--vault',str(v),'--output',str(target)]),0)
            self.assertTrue(plistlib.loads(target.read_bytes())['KeepAlive'])
            self.assertFalse((v/'.understory').exists())

class InactiveBoundaryTests(unittest.TestCase):
    def test_userwake_after_four_hours_inactivity_is_a_boundary_when_sleep_log_is_missing(self):
        import pulse_store as store
        data={name:[] for name in store.TABLES}
        data['heartbeat_spans']=[{'started_ts':100,'ended_ts':200,'active_seconds':100}, {'started_ts':20000,'ended_ts':20030,'active_seconds':30}]
        data['power_events']=[{'event_ts':20000,'event_type':'UserWake'}]
        self.assertEqual(store.boundaries(data),[20000])

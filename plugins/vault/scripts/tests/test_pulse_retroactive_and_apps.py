"""TDD tests for retroactive Telegram/CLI point events and updated app classifications."""
import contextlib
import datetime as dt
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import day_evidence
import pulse_sources as sources
import pulse_store as store
import pulse_telegram as telegram
import understory_cli
from pulse_daemon import Sampler


DAY = '2026-11-13'


def ts(hour, minute=0, second=0, day=DAY):
    return int(dt.datetime.fromisoformat(f'{day}T{int(hour):02d}:{minute:02d}:{second:02d}').timestamp())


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


class AppCategorizationTests(unittest.TestCase):
    def test_ai_deep_and_comms_and_obsidian_classifications(self):
        for bundle in (
            'com.t3tools.t3code',
            'com.anthropic.claudefordesktop',
            'com.openai.codex',
            'com.openai.chat',
            'com.google.antigravity',
            'com.google.antigravity-ide',
        ):
            self.assertEqual(sources.classify(bundle, False, {}), 'ai_deep', bundle)

        self.assertEqual(sources.classify('net.whatsapp.WhatsApp', False, {}), 'comms')
        self.assertEqual(sources.classify('ru.keepcoder.Telegram', False, {}), 'comms')
        self.assertEqual(sources.classify('md.obsidian', False, {}), 'learning_adjacent')

        # Existing build tools remain build
        for bundle in ('com.apple.Terminal', 'com.googlecode.iterm2', 'com.mitchellh.ghostty',
                       'com.microsoft.VSCode', 'com.todesktop.230313mzl4w4u92', 'dev.zed.Zed',
                       'dev.warp.Warp-Stable', 'com.apple.dt.Xcode', 'com.jetbrains.pycharm'):
            self.assertEqual(sources.classify(bundle, False, {}), 'build', bundle)

    def test_boosteroid_detected_as_game_without_breaking_existing_rules(self):
        self.assertTrue(sources.is_game('com.boosteroid.macclient', 'Boosteroid', '', [], {}))
        self.assertTrue(sources.is_game('unknown.helper', 'Helper', '', ['/Applications/Boosteroid.app/Contents/MacOS/boosteroid-streamer'], {}))
        self.assertFalse(sources.is_game('com.riotgames.LeagueofLegends.LeagueClientUx', 'League of Legends', '', [], {}))
        self.assertTrue(sources.is_game('com.valvesoftware.steam', 'Steam', '', ['/Applications/Steam.app/Contents/MacOS/steam_osx'], {}))


class ObsidianAttributionAndActualsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name)
        (self.v / '40_Journal').mkdir(parents=True)
        (self.v / '20_Concepts').mkdir(parents=True)
        (self.v / '90_Meta').mkdir(parents=True)
        (self.v / f'40_Journal/{DAY}.md').write_text('---\nstatus: active\nstudy-output: Read notes\n---\n', encoding='utf-8')
        store.initialize(self.v)
        store.point(self.v, ts('08'), 'awake')

    def tearDown(self):
        self.tmp.cleanup()

    def _add_span(self, bundle_id, app_name, start, end):
        sampler = Sampler(self.v)
        cat = sources.classify(bundle_id, False, {})
        for t in range(start, end + 1, 30):
            sampler.tick(t, bundle_id, app_name, 0, cat, False)
        sampler.close('app_switch')

    def _add_obsidian_span(self, start, end):
        self._add_span('md.obsidian', 'Obsidian', start, end)

    def test_obsidian_user_edit_stays_user_and_counts_as_deep(self):
        note = self.v / '20_Concepts/MeasureTheory.md'
        note.write_text('# Measure Theory\n', encoding='utf-8')
        edit_ts = ts('10', 5)
        os.utime(note, (edit_ts, edit_ts))
        self._add_obsidian_span(ts('10', 0), ts('10', 10))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, today=dt.date.fromisoformat(DAY) + dt.timedelta(days=1), as_of=ts('20'))
        edits = day_evidence.attribute_edits(day_evidence.edit_evidence(self.v, ts('08'), ts('23')), store.snapshot(self.v)['heartbeat_spans'])
        tagged = {e['path']: e['attribution'] for e in edits}
        self.assertEqual(tagged['20_Concepts/MeasureTheory.md'], 'user')
        self.assertEqual(out['actuals']['containers']['deep'], 10.0)
        self.assertEqual(out['actuals']['containers']['unverified_deep'], 0.0)

    def test_obsidian_with_build_edit_counts_as_build(self):
        meta = self.v / '90_Meta/Workflow.md'
        meta.write_text('# Workflow\n', encoding='utf-8')
        edit_ts = ts('10', 5)
        os.utime(meta, (edit_ts, edit_ts))
        self._add_obsidian_span(ts('10', 0), ts('10', 10))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, today=dt.date.fromisoformat(DAY) + dt.timedelta(days=1), as_of=ts('20'))
        self.assertEqual(out['actuals']['containers']['build'], 10.0)
        self.assertEqual(out['actuals']['containers']['unverified_deep'], 0.0)

    def test_readonly_obsidian_surfaces_as_unverified_deep(self):
        self._add_obsidian_span(ts('10', 0), ts('10', 15))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, today=dt.date.fromisoformat(DAY) + dt.timedelta(days=1), as_of=ts('20'))
        self.assertEqual(out['actuals']['containers']['unverified_deep'], 15.0)
        self.assertEqual(out['actuals']['containers']['deep'], 0.0)
        self.assertEqual(out['actuals']['containers']['build'], 0.0)

    def test_codex_and_antigravity_resolve_build_only_with_build_edits(self):
        self._add_span('com.openai.codex', 'Codex', ts('09', 0), ts('09', 20))
        self._add_span('com.google.antigravity', 'Antigravity', ts('11', 0), ts('11', 10))
        meta = self.v / '90_Meta/Tooling.md'
        meta.write_text('# Tooling\n', encoding='utf-8')
        os.utime(meta, (ts('11', 5), ts('11', 5)))
        out = day_evidence.compile_evidence(self.v, DAY, DAY, today=dt.date.fromisoformat(DAY) + dt.timedelta(days=1), as_of=ts('20'))
        self.assertEqual(out['actuals']['containers']['unverified_deep'], 20.0)
        self.assertEqual(out['actuals']['containers']['build'], 10.0)


class TelegramRetroactiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        self.transport = FakeTelegram()
        self.bot = telegram.Telegram(self.v, {42}, self.transport)

    def tearDown(self):
        self.tmp.cleanup()

    def _msg(self, uid, text, msg_ts):
        return {'update_id': uid, 'message': {'message_id': uid + 100, 'date': msg_ts, 'chat': {'id': 42}, 'text': text}}

    def test_single_retroactive_commands_and_idempotency(self):
        msg_ts = ts('14', 0)
        self.bot.drain([
            self._msg(1, 'awake 08:15', msg_ts),
            self._msg(2, '/hard_work_start 09:00', msg_ts),
            self._msg(3, 'Done 11:30', msg_ts),
            self._msg(4, '/off_the_rails 13:00', msg_ts),
            self._msg(5, 'work start 13:15', msg_ts),
            self._msg(6, f'/done {DAY}T13:45', msg_ts),
        ], msg_ts)
        points = store.snapshot(self.v)['point_events']
        self.assertEqual([(p['event_kind'], p['event_ts'], p['source']) for p in points], [
            ('awake', ts('08', 15), 'telegram_backfill'),
            ('hard_work_start', ts('09', 0), 'telegram_backfill'),
            ('done', ts('11', 30), 'telegram_backfill'),
            ('off_the_rails', ts('13', 0), 'telegram_backfill'),
            ('hard_work_start', ts('13', 15), 'telegram_backfill'),
            ('done', ts('13', 45), 'telegram_backfill'),
        ])
        self.assertTrue(all(p['waking_day'] == DAY for p in points))
        self.assertEqual(len(self.transport.sent), 6)
        self.assertIn('Logged Awake at 08:15 (waking day 2026-11-13).', self.transport.sent[0][1]['text'])

        # Duplicate external_key is idempotent
        self.bot.drain([self._msg(1, 'awake 08:15', msg_ts)], msg_ts)
        self.assertEqual(len(store.snapshot(self.v)['point_events']), 6)

    def test_paired_work_span_variants_and_off_pc_credit(self):
        msg_ts = ts('18', 0)
        self.bot.drain([
            self._msg(1, 'awake 08:00', msg_ts),
            self._msg(2, 'work 09:00-11:30', msg_ts),
            self._msg(3, '/work 2026-11-13 12:00 to 13:00', msg_ts),
            self._msg(4, 'hard work 14:00 15:00', msg_ts),
        ], msg_ts)
        points = store.snapshot(self.v)['point_events']
        self.assertEqual(len(points), 7)
        spans = day_evidence.off_pc_spans(points)
        self.assertEqual(len(spans), 3)
        self.assertIn('Logged off-PC work 09:00–11:30 (150 min, waking day 2026-11-13).', self.transport.sent[1][1]['text'])

    def test_help_and_start_and_buttons_and_non_command_text(self):
        msg_ts = ts('12', 0)
        bot_no_transport = telegram.Telegram(self.v, {42}, None)
        bot_no_transport.drain([
            self._msg(1, 'Awake', msg_ts),
            self._msg(2, 'awake 08:00', msg_ts),
            self._msg(3, 'just chatting about math today', msg_ts),
            self._msg(4, 'work was tiring today', msg_ts),
        ], msg_ts)
        points = store.snapshot(self.v)['point_events']
        self.assertEqual([(p['event_kind'], p['source']) for p in points], [
            ('awake', 'telegram_button'),
            ('awake', 'telegram_backfill'),
            ('text_note', 'telegram_text'),
            ('text_note', 'telegram_text'),
        ])
        self.bot.drain([self._msg(5, '/help', msg_ts), self._msg(6, '/start', msg_ts)], msg_ts)
        self.assertEqual(len(self.transport.sent), 2)
        for _, payload in self.transport.sent:
            self.assertIn('Awake', payload['text'])
            self.assertIn('work', payload['text'])

    def test_rejects_invalid_future_inverted_and_cross_day_spans_without_partial_writes(self):
        msg_ts = ts('14', 0)
        store.point(self.v, ts('08', 0), 'awake', source='cli')
        store.point(self.v, ts('12', 0), 'off_the_rails', source='cli')
        before_count = len(store.snapshot(self.v)['point_events'])
        self.bot.drain([
            self._msg(1, 'awake 25:00', msg_ts),
            self._msg(2, 'awake 15:00', msg_ts),
            self._msg(3, 'work 11:00-09:00', msg_ts),
            self._msg(4, 'work 09:00-09:00', msg_ts),
            self._msg(5, 'work 11:00-13:00', msg_ts),
            self._msg(6, '/work', msg_ts),
            self._msg(7, 'work 2026-11-12 22:00-2026-11-13 09:00', msg_ts),
        ], msg_ts)
        self.assertEqual(len(store.snapshot(self.v)['point_events']), before_count)
        self.assertEqual(len(self.transport.sent), 7)



class TelegramControlsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name)
        store.initialize(self.v)
        self.transport = FakeTelegram()
        self.bot = telegram.Telegram(self.v, {42, 99}, self.transport)

    def tearDown(self):
        self.tmp.cleanup()

    def _msg(self, uid, text, msg_ts, chat_id=42):
        return {'update_id': uid, 'message': {'message_id': uid + 100, 'date': msg_ts, 'chat': {'id': chat_id}, 'text': text}}

    def test_controls_sends_once_per_chat_and_skips_on_restart(self):
        self.bot.controls()
        self.assertEqual(len(self.transport.sent), 2)
        sent_chats = {payload['chat_id'] for _, payload in self.transport.sent}
        self.assertEqual(sent_chats, {42, 99})
        expected_markup = {
            'keyboard': telegram.keyboard_rows(),
            'resize_keyboard': True,
            'is_persistent': True,
        }
        for method, payload in self.transport.sent:
            self.assertEqual(method, 'sendMessage')
            self.assertEqual(payload['text'], 'Point Events')
            self.assertEqual(payload['reply_markup'], expected_markup)

        sig_42 = store.state(self.v, 'controls_sent:42')
        sig_99 = store.state(self.v, 'controls_sent:99')
        self.assertTrue(sig_42)
        self.assertEqual(sig_42, sig_99)

        # Simulated daemon restart with a new Telegram instance skips re-sending
        self.transport.sent.clear()
        restarted = telegram.Telegram(self.v, {42, 99}, self.transport)
        restarted.controls()
        self.assertEqual(self.transport.sent, [])

    def test_controls_does_not_record_state_when_transport_raises(self):
        class FlakyTransport:
            def __init__(self):
                self.sent = []
                self.fail_chats = {42, 99}

            def call(self, method, payload):
                if payload.get('chat_id') in self.fail_chats:
                    raise telegram.TelegramError('network down', 503)
                self.sent.append((method, payload))
                return {}

        flaky = FlakyTransport()
        bot = telegram.Telegram(self.v, {42, 99}, flaky)
        with self.assertRaises(telegram.TelegramError):
            bot.controls()
        self.assertIsNone(store.state(self.v, 'controls_sent:42'))
        self.assertIsNone(store.state(self.v, 'controls_sent:99'))

        # Partial failure: 42 succeeds, 99 fails -> only 42 is persisted; retry sends only to 99
        flaky.fail_chats = {99}
        bot_multi = telegram.Telegram(self.v, {42, 99}, flaky)
        with self.assertRaises(telegram.TelegramError):
            bot_multi.controls()
        self.assertIsNotNone(store.state(self.v, 'controls_sent:42'))
        self.assertIsNone(store.state(self.v, 'controls_sent:99'))
        flaky.fail_chats = set()
        bot_multi.controls()
        self.assertIsNotNone(store.state(self.v, 'controls_sent:99'))
        self.assertEqual([p['chat_id'] for _, p in flaky.sent].count(42), 1)
        self.assertEqual([p['chat_id'] for _, p in flaky.sent].count(99), 1)

    def test_controls_force_and_button_changes_resend(self):
        self.bot.controls()
        self.assertEqual(len(self.transport.sent), 2)
        self.transport.sent.clear()

        self.bot.controls(force=True)
        self.assertEqual(len(self.transport.sent), 2)
        self.transport.sent.clear()

        updated_keyboard = (*telegram.KEYBOARD, ('Nap',))
        with patch.object(telegram, 'KEYBOARD', updated_keyboard):
            self.bot.controls()
            self.assertEqual(len(self.transport.sent), 2)
            for _, payload in self.transport.sent:
                self.assertEqual(
                    payload['reply_markup']['keyboard'],
                    telegram.keyboard_rows(),
                )
                self.assertEqual(payload['reply_markup']['keyboard'][-1], [{'text': 'Nap'}])

    def test_start_and_help_attach_persistent_keyboard_and_record_state(self):
        msg_ts = ts('12', 0)
        # No-transport bot preserves behavior and does not record controls_sent
        bot_no_transport = telegram.Telegram(self.v, {42}, None)
        bot_no_transport.drain([self._msg(1, '/start', msg_ts)], msg_ts)
        self.assertIsNone(store.state(self.v, 'controls_sent:42'))

        bot_single = telegram.Telegram(self.v, {42}, self.transport)
        bot_single.drain([self._msg(2, '/start', msg_ts), self._msg(3, '/help', msg_ts)], msg_ts)
        self.assertEqual(len(self.transport.sent), 2)
        expected_markup = {
            'keyboard': telegram.keyboard_rows(),
            'resize_keyboard': True,
            'is_persistent': True,
        }
        for _, payload in self.transport.sent:
            self.assertEqual(payload['reply_markup'], expected_markup)
        self.assertIsNotNone(store.state(self.v, 'controls_sent:42'))

        # Subsequent daemon startup skips sending Point Events because /start already pinned it
        self.transport.sent.clear()
        bot_single.controls()
        self.assertEqual(self.transport.sent, [])


class CliPointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.v = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _run(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = understory_cli.main(['point', *args, '--vault', str(self.v), '--json'])
        return code, json.loads(out.getvalue())

    def test_cli_point_single_and_span_initializes_and_records(self):
        self.assertFalse(store.db_path(self.v).exists())
        past_base = int(time.time()) - 7200
        past_day = dt.datetime.fromtimestamp(past_base).strftime('%Y-%m-%d')
        wake_dt = dt.datetime.fromtimestamp(past_base).strftime('%Y-%m-%d %H:%M')
        code, rep = self._run('--kind', 'awake', '--at', wake_dt)
        self.assertEqual(code, 0, rep)
        self.assertEqual(rep['status'], 'pass')
        self.assertEqual(rep['waking_day'], past_day)
        self.assertTrue(store.db_path(self.v).is_file())

        start_str = str(past_base + 600)
        end_str = dt.datetime.fromtimestamp(past_base + 3600).strftime('%Y-%m-%dT%H:%M')
        code, rep = self._run('--span', start_str, end_str)
        self.assertEqual(code, 0, rep)
        self.assertEqual(len(rep['events']), 2)
        points = store.snapshot(self.v)['point_events']
        self.assertEqual([(p['event_kind'], p['source']) for p in points], [
            ('awake', 'cli'),
            ('hard_work_start', 'cli'),
            ('done', 'cli'),
        ])

    def test_cli_point_rejects_future_and_invalid_without_initializing_db(self):
        future = dt.datetime.fromtimestamp(int(time.time()) + 3600).strftime('%Y-%m-%d %H:%M')
        code, rep = self._run('--kind', 'awake', '--at', future)
        self.assertEqual(code, 1)
        self.assertEqual(rep['status'], 'fail')
        self.assertFalse(store.db_path(self.v).exists())

        code, rep = self._run('--span', '2026-11-12 11:00', '2026-11-12 09:00')
        self.assertEqual(code, 1)
        self.assertFalse(store.db_path(self.v).exists())

        code, rep = self._run('--kind', 'awake', '--at', '2026-11-12 08:00', '--span', '2026-11-12 09:00', '10:00')
        self.assertEqual(code, 1)
        self.assertFalse(store.db_path(self.v).exists())

        # Cross-waking-day span rejected cleanly when DB exists
        store.initialize(self.v)
        past_wake = int(time.time()) - 3600
        store.point(self.v, past_wake, 'awake', source='cli')
        before = len(store.snapshot(self.v)['point_events'])
        code, rep = self._run('--span', str(past_wake - 1800), str(past_wake + 1800))
        self.assertEqual(code, 1)
        self.assertEqual(len(store.snapshot(self.v)['point_events']), before)


if __name__ == '__main__':
    unittest.main()

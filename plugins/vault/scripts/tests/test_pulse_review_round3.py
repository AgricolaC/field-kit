"""Round-3 regressions from the Opus 5.5 second re-review of Pulse / Evidence / Wake-Debrief.

Disposable stores only; no live launchd, Telegram, Whisper or browser files.
"""
import contextlib
import datetime as dt
import io
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import day_evidence
import pulse_store as store
import pulse_telegram as telegram
import understory_cli
import wake_debrief
from frontmatter import parse_note_header
from pulse_daemon import Sampler

SCRIPTS = Path(__file__).resolve().parents[1]
DAY = '2026-11-12'


def ts(hour, day=DAY, minute=0, second=0):
    return int(dt.datetime.fromisoformat(f'{day}T{hour}:{minute:02d}:{second:02d}').timestamp())


class FakeTelegram:
    def call(self, method, payload):
        return {'file_path': 'voice/test.oga'} if method == 'getFile' else ([] if method == 'getUpdates' else {})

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


class VoiceScaffoldLeakTests(Vault):
    """[BLOCK 1] No template default survives a voice-created note."""

    def create(self):
        bot = telegram.Telegram(self.v, {42}, FakeTelegram(), transcribe=lambda p: ('merhaba', 'tr'))
        bot.drain([{'update_id': 1, 'message': {'message_id': 5, 'date': ts('21'), 'chat': {'id': 42}, 'voice': {'file_id': 'v'}}}], ts('21', minute=1))
        return (self.v / f'40_Journal/{DAY}.md').read_text(encoding='utf-8')

    def test_no_invented_wake_time_or_vitality_survives_anywhere(self):
        text = self.create()
        for fake in ('08:30', '4.0', '3.0', 'Clean whole-food breakfast planned', 'Home desk focus block', 'Morning core focus sprint'):
            self.assertNotIn(fake, text, fake)
        fm = parse_note_header(text).frontmatter
        self.assertIsNone(fm['vitality-pulse']['physical'])
        self.assertIsNone(fm['vitality-pulse']['mental'])
        self.assertIsNone(fm['biometrics']['wake-time'])
        self.assertIn('**Waking Time**: —', text)
        self.assertIn('**Vitality Rating**: — physical, — mental', text)
        self.assertIn('merhaba', text)

    def test_scaffold_structure_and_comments_survive(self):
        text = self.create()
        self.assertIn('vitality-pulse:', text)
        self.assertIn('## 1. Morning Intake', text)
        self.assertIn('# Wake anchor held; circadian walkback respected', text)

    def test_null_scaffold_defaults_is_idempotent_and_leaves_real_values(self):
        real = '---\nvitality-pulse:\n  physical: 2.5\n  mental: 5\n---\n- **Waking Time**: 11:15\n- **Vitality Rating**: 2.5/5 physical, 5/5 mental.\n'
        # A confirmed note is never passed to this helper; with real figures it still only
        # touches the known default values (4.0 / 3.0 / 08:30), never arbitrary ones.
        out = wake_debrief.null_scaffold_defaults(real)
        self.assertIn('physical: 2.5', out)
        self.assertIn('**Waking Time**: 11:15', out)
        once = wake_debrief.null_scaffold_defaults(self.create())
        self.assertEqual(wake_debrief.null_scaffold_defaults(once), once)


class PursuitTermScopeTests(Vault):
    """[HIGH 2] Only study/academic pursuits supply claim terms; whole words only."""

    JUNK = ('family', 'health', 'sleep', 'deep', 'data', 'file', 'title', 'replace', 'tolowercase', 'vsews', 'profile')

    def pursuit(self, relative, frontmatter):
        path = self.v / relative / 'PURSUIT.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('---\ntype: pursuit\nstatus: active\n' + frontmatter + '---\n# Title\nfile data replace toLowerCase vsews\n')
        os.utime(path, (ts('09', '2026-10-01'), ts('09', '2026-10-01')))

    def build(self):
        self.pursuit('30_Academic Operations/GRE', 'pursuit-id: "GRE-General-2026"\ndomain: "domain/standardized-testing/gre"\n')
        self.pursuit('30_Academic Operations/PoliTO/Courses/ECAI', 'domain: academic\naliases: [Embedded AI]\n')
        self.pursuit('50_Personal/Family', 'pursuit-id: "Family-Contact"\ndomain: "domain/personal/relational"\naliases: [family, mom]\n')
        self.pursuit('60_Projects/health', 'pursuit-id: "Sleep-Deep-Health"\ndomain: "domain/biogenic/health"\naliases: [sleep routine, profile]\n')
        self.pursuit('90_Meta/templates/code', 'pursuit-id: "toLowerCase-replace-vsews"\ndomain: general\naliases: [file, title, data]\n')

    def test_terms_come_only_from_academic_pursuits_and_exclude_generic_words(self):
        self.build()
        terms = day_evidence.pursuit_terms(self.v)
        self.assertTrue({'gre', 'ecai', 'embedded'} <= terms, terms)
        for junk in self.JUNK:
            self.assertNotIn(junk, terms, junk)

    def test_long_course_title_aliases_do_not_leak_ordinary_words(self):
        self.pursuit('30_Academic Operations/PoliTO/Courses/FAIMLDL', 'pursuit-id: "PoliTO-FAIMLDL-2026"\naliases: [FAIMLDL, "01VSDWS - Fundamentals of Artificial Intelligence, Machine and Deep Learning"]\n')
        terms = day_evidence.pursuit_terms(self.v)
        self.assertIn('faimldl', terms)
        for word in ('machine', 'learning', 'fundamentals', 'artificial', 'intelligence'):
            self.assertNotIn(word, terms)
        self.assertFalse(day_evidence.claims_output('I finished the machine learning of my vacuum', terms))

    def test_ordinary_life_sentences_never_claim_study_output(self):
        self.build()
        terms = day_evidence.pursuit_terms(self.v)
        for text in ('I did the family call with mom', 'I did my sleep routine early', 'Did the deep clean of the kitchen',
                     'I finished my profile on LinkedIn', 'I completed the data entry for the taxes', 'Did the file renaming'):
            self.assertFalse(day_evidence.claims_output(text, terms), text)

    def test_real_study_and_pursuit_claims_still_fire(self):
        self.build()
        terms = day_evidence.pursuit_terms(self.v)
        for text in ('I completed the GRE verbal section', 'I finished the ECAI lab report', 'Embedded AI ödevini bitirdim',
                     'I finished the problem set', "GRE'yi çalıştım", 'I solved the practice exam'):
            self.assertTrue(day_evidence.claims_output(text, terms), text)

    def test_terms_match_whole_words_only(self):
        self.assertFalse(day_evidence.claims_output('I finished the degree paperwork', {'gre'}))
        self.assertFalse(day_evidence.claims_output('I finished my profile', {'file'}))
        self.assertTrue(day_evidence.claims_output('I finished the file', {'file'}))

    def test_turkish_substrings_do_not_masquerade_as_study_words(self):
        self.assertFalse(day_evidence.claims_output('Sorumluluğumu yaptım'))
        self.assertFalse(day_evidence.claims_output('Tezgahı temizledim ve yemek yaptım'))
        self.assertTrue(day_evidence.claims_output('Tez makalesini bitirdim'))

    def test_rule_1_with_a_real_vault_ignores_family_chores(self):
        self.build()
        self.note('status: active\n', '## Voice dump\n[10:00 · en] I did the family call with mom\n')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED', self.ids())
        self.note('status: active\n', '## Voice dump\n[10:00 · en] I completed the GRE verbal section\n')
        self.assertIn('CON_OUTPUT_UNCORROBORATED', self.ids())


class UnverifiedDeepTests(Vault):
    """[HIGH 3] AI-workspace time is unverified Deep until the wake interview settles it."""

    def span(self, bundle, category, hour='09', minutes=10):
        sampler = Sampler(self.v)
        for minute in range(minutes + 1):
            sampler.tick(ts(hour) + 60 * minute, bundle, bundle, 0, category)
        sampler.close('shutdown')

    def touch(self, relative, hour, minute=0):
        path = self.v / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x')
        os.utime(path, (ts(hour, minute=minute), ts(hour, minute=minute)))

    def test_vault_meta_paths_count_as_build(self):
        for path in ('CONTEXT.md', '90_Meta/Vault Operating System.md', '00_Life_Atlas.md', 'docs/adr/0039.md', 'scripts/x.py',
                     'plugins/vault/x.py', 'AGENTS.md', 'field-kit/bin/x'):
            self.assertTrue(day_evidence.is_build(path), path)
        for path in ('.understory/conflicts.json', '20_Concepts/Proof.md', '30_Academic Operations/GRE/Notes.md', '40_Journal/2026-11-12.md'):
            self.assertFalse(day_evidence.is_build(path), path)

    def test_chat_only_t3_time_is_unverified_deep_not_deep(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.span('com.t3tools.t3code', 'ai_deep')
        out = self.compile()
        containers = out['actuals']['containers']
        self.assertEqual(containers['deep'], 0)
        self.assertEqual(containers['unverified_deep'], 10)
        self.assertEqual(containers['build'], 0)
        sources = out['actuals']['sources']['unverified_deep']
        self.assertTrue(any('AI workspace' in str(s) for s in sources))
        self.assertIn('unverified', out['actuals']['basis'].lower())

    def test_unverified_ai_time_does_not_satisfy_slow_start(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.span('com.t3tools.t3code', 'ai_deep', '09')
        self.assertIn('CON_SLOW_START', self.ids())
        self.span('com.anthropic.claudefordesktop', 'ai_deep', '10')
        self.assertIn('CON_SLOW_START', self.ids())

    def test_verified_hard_work_still_satisfies_slow_start(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        store.point(self.v, ts('09'), 'hard_work_start')
        store.point(self.v, ts('10'), 'done')
        self.span('com.t3tools.t3code', 'ai_deep', '09')
        self.assertNotIn('CON_SLOW_START', self.ids())

    def test_vault_meta_edit_before_an_ai_chat_still_fires_build_before_study(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.touch('CONTEXT.md', '08', 30)
        self.span('com.t3tools.t3code', 'ai_deep', '09')
        out = self.compile()
        self.assertIn('CON_BUILD_BEFORE_STUDY', [c['id'] for c in out['contradictions']])
        self.assertIn('CONTEXT.md', [s for c in out['contradictions'] if c['id'] == 'CON_BUILD_BEFORE_STUDY' for s in c['sources']])

    def test_chat_span_does_not_suppress_build_before_study(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.touch('90_Meta/Study Policy.md', '09', 30)  # edited AFTER the chat began
        self.span('com.t3tools.t3code', 'ai_deep', '09', minutes=5)
        self.assertIn('CON_BUILD_BEFORE_STUDY', self.ids())

    def test_ai_span_overlapping_a_meta_edit_is_build(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.touch('CONTEXT.md', '09', 5)
        self.span('com.t3tools.t3code', 'ai_deep')
        containers = self.compile()['actuals']['containers']
        self.assertEqual((containers['build'], containers['unverified_deep']), (10, 0))

    def test_t3_reading_alone_still_never_fires_build_before_study(self):
        self.note('status: active\nstudy-output: Read\n')
        store.point(self.v, ts('08'), 'awake')
        self.span('com.t3tools.t3code', 'ai_deep')
        self.assertNotIn('CON_BUILD_BEFORE_STUDY', self.ids())

    def test_wake_skill_asks_to_settle_unverified_deep(self):
        skill = (SCRIPTS.parent / 'skills/life-interview/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('unverified_deep', skill)


class Nov11LongIdleGapTests(Vault):
    """[HIGH 4] Mac awake, operator asleep: a >=4h span gap starts a new Waking Day."""

    def spans(self, start, end, reason='app_switch', step=120):
        rows = [('a', 'A', 'other', 0, t, t + step - 10, step - 10, 'x', reason) for t in range(start, end, step)]
        with contextlib.closing(sqlite3.connect(store.db_path(self.v))) as db:
            db.executemany('INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES(?,?,?,?,?,?,?,?,?)', rows)
            db.commit()

    def day(self, timestamp):
        direct = store.waking_day(self.v, timestamp)
        self.assertEqual(direct, store.waking_day(self.v, timestamp, store.snapshot(self.v)), dt.datetime.fromtimestamp(timestamp))
        return direct

    def nov11(self, last_reason='idle'):
        """Nov 10 13:00 Awake; active through Nov 11 06:40; idle 6h20m; active again 13:00-21:30. No Sleep event."""
        store.point(self.v, ts('13', '2026-11-10'), 'awake')
        self.spans(ts('13', '2026-11-10'), ts('06', '2026-11-11', 40) - 120)
        self.spans(ts('06', '2026-11-11', 40) - 120, ts('06', '2026-11-11', 40), reason=last_reason)
        self.spans(ts('13', '2026-11-11'), ts('21', '2026-11-11', 30))

    def test_replay_nov_10_to_nov_11(self):
        self.nov11()
        self.assertEqual(self.day(ts('06', '2026-11-11', 30)), '2026-11-10')
        for hour, minute in ((13, 30), (16, 0), (21, 0)):
            self.assertEqual(self.day(ts(f'{hour:02d}', '2026-11-11', minute)), '2026-11-11', (hour, minute))

    def test_sql_and_in_memory_resolution_agree_for_every_quarter_hour(self):
        self.nov11()
        data = store.snapshot(self.v)
        t = ts('12', '2026-11-10')
        while t < ts('23', '2026-11-11'):
            self.assertEqual(store.waking_day(self.v, t), store.waking_day(self.v, t, data), dt.datetime.fromtimestamp(t))
            t += 900

    def test_inferred_boundary_is_the_resume_span_and_boundaries_exposes_it(self):
        self.nov11()
        wakes = store.boundaries(store.snapshot(self.v))
        self.assertEqual([dt.datetime.fromtimestamp(w).strftime('%m-%d %H:%M') for w in wakes], ['11-10 13:00', '11-11 13:00'])

    def test_an_explicit_awake_tap_near_the_resume_overrides_the_inference(self):
        self.nov11()
        store.point(self.v, ts('12', '2026-11-11', 55), 'awake')
        wakes = store.boundaries(store.snapshot(self.v))
        self.assertEqual([dt.datetime.fromtimestamp(w).strftime('%m-%d %H:%M') for w in wakes], ['11-10 13:00', '11-11 12:55'])
        self.assertEqual(self.day(ts('12', '2026-11-11', 58)), '2026-11-11')

    def test_a_qualifying_userwake_overrides_the_inference(self):
        self.nov11()
        store.power(self.v, [{'event_ts': ts('06', '2026-11-11', 45), 'event_type': 'Sleep', 'source_line': 's'},
                             {'event_ts': ts('12', '2026-11-11', 59), 'event_type': 'UserWake', 'source_line': 'w'}])
        wakes = [dt.datetime.fromtimestamp(w).strftime('%m-%d %H:%M') for w in store.boundaries(store.snapshot(self.v))]
        self.assertEqual(wakes, ['11-10 13:00', '11-11 12:59'])
        self.assertEqual(self.day(ts('13', '2026-11-11', 30)), '2026-11-11')

    def test_a_daemon_outage_is_not_operator_sleep(self):
        self.nov11(last_reason='shutdown')
        self.assertEqual(self.day(ts('16', '2026-11-11')), '2026-11-10')

    def test_gaps_under_four_hours_do_not_split_the_day(self):
        store.point(self.v, ts('10'), 'awake')
        self.spans(ts('10'), ts('12'), reason='idle')
        self.spans(ts('14'), ts('16'))
        self.assertEqual(self.day(ts('14', minute=30)), DAY)

    def test_trivial_spans_do_not_count_as_resumption(self):
        store.point(self.v, ts('10'), 'awake')
        self.spans(ts('10'), ts('11'), reason='idle')
        with contextlib.closing(sqlite3.connect(store.db_path(self.v))) as db:
            db.execute("INSERT INTO heartbeat_spans(bundle_id,app_name,category,is_game,started_ts,ended_ts,active_seconds,waking_day,closed_reason) VALUES('a','A','other',0,?,?,5,'x','idle')", (ts('17'), ts('17', second=5)))
            db.commit()
        self.assertEqual(self.day(ts('17', minute=1)), DAY)


class VoiceIssueLifecycleTests(Vault):
    """[ADVISE] Acknowledged voice issues stop repeating in later packets."""

    def seed(self):
        store.state(self.v, 'quarantine:7', json.dumps({'reason': 'TelegramError: file is too big', 'attempts': 1, 'ts': ts('10'), 'update': {}}))
        store.state(self.v, 'voice_failed:11', json.dumps({'reason': 'invalid media', 'ts': ts('10')}))
        store.state(self.v, 'voice_empty:12', json.dumps({'ts': ts('10')}))

    def call(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = understory_cli.main(['debrief', *args, '--vault', str(self.v), '--json'])
        return code, json.loads(output.getvalue())

    def kinds(self):
        return sorted((i['kind'], i['id']) for i in self.compile()['voice_issues'])

    def test_ack_requires_explicit_confirmation(self):
        self.seed()
        code, _ = self.call('ack-voice-issues')
        self.assertEqual(code, 1)
        self.assertEqual(len(self.kinds()), 3)

    def test_ack_all_clears_them_from_later_packets_but_keeps_the_audit_rows(self):
        self.seed()
        code, out = self.call('ack-voice-issues', '--confirmed')
        self.assertEqual(code, 0)
        self.assertEqual(out['acknowledged'], 3)
        self.assertEqual(self.kinds(), [])
        self.assertFalse(any('re-send' in text for text in self.compile()['limitations']))
        self.assertIsNotNone(store.state(self.v, 'quarantine:7'))  # audit trail stays
        self.assertEqual(self.call('ack-voice-issues', '--confirmed')[1]['acknowledged'], 0)

    def test_ack_one_issue_by_kind_and_id(self):
        self.seed()
        self.assertEqual(self.call('ack-voice-issues', '--confirmed', '--kind', 'voice_failed', '--id', '11')[1]['acknowledged'], 1)
        self.assertEqual(self.kinds(), [('quarantined_update', '7'), ('voice_empty', '12')])

    def test_a_new_failure_after_an_ack_is_still_reported(self):
        self.seed()
        self.call('ack-voice-issues', '--confirmed')
        store.state(self.v, 'voice_failed:99', json.dumps({'reason': 'later failure', 'ts': ts('11')}))
        self.assertEqual(self.kinds(), [('voice_failed', '99')])

    def test_unknown_kind_is_rejected(self):
        self.seed()
        code, _ = self.call('ack-voice-issues', '--confirmed', '--kind', 'nonsense')
        self.assertEqual(code, 1)

    def test_skill_names_the_ack_command(self):
        skill = (SCRIPTS.parent / 'skills/life-interview/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('ack-voice-issues', skill)


class PlaceholderPhraseTests(Vault):
    """[ADVISE] Strip the stale phrase, keep the parenthetical context."""

    def test_only_the_placeholder_phrase_is_removed(self):
        text = '---\nstatus: active\nbiometrics:\n  sleep-time: null # Henüz uyunmadı (23:46 CET çalışma bloğu)\n---\nbody\n'
        out = wake_debrief.apply_prefill(text, {'sleep-time': '23:00'})
        self.assertIn('  sleep-time: "23:00" # (23:46 CET çalışma bloğu)\n', out)
        self.assertNotIn('Henüz', out)
        self.assertNotIn('uyunmadı', out)

    def test_pure_placeholders_vanish_and_real_notes_stay(self):
        text = ('---\nstatus: active\nhabits:\n  deep-focus: null # not yet reported\n  sleep-anchor: null # Henüz alınmadı\n'
                '  physical-movement: null # tahmini; kesin değil\n---\nbody\n')
        out = wake_debrief.apply_prefill(text, {'deep-focus': True, 'sleep-anchor': False})
        self.assertIn('deep-focus: true\n', out)
        self.assertIn('sleep-anchor: false\n', out)
        self.assertIn('physical-movement: null # tahmini; kesin değil', out)

    def test_phrase_with_trailing_context_in_english(self):
        text = '---\nstatus: active\nhabits:\n  deep-focus: null # not yet slept (after the 03:30 block)\n---\nbody\n'
        out = wake_debrief.apply_prefill(text, {'deep-focus': True})
        self.assertIn('deep-focus: true # (after the 03:30 block)\n', out)


class AgentWindowTests(Vault):
    """[ADVISE] A tab-switch from T3 to Obsidian 30-55 s before a save is still the user."""

    def setUp(self):
        super().setUp()
        self.note('status: active\nstudy-output: Solve\nstudy-output-claimed: true\n')
        store.point(self.v, ts('08'), 'awake')

    def touch(self, relative, minute, second):
        path = self.v / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x')
        stamp = ts('10', minute=minute, second=second)
        os.utime(path, (stamp, stamp))

    def spans(self, *blocks):
        sampler = Sampler(self.v)
        for bundle, category, start, end in blocks:
            t = start
            while t <= end:
                sampler.tick(t, bundle, bundle, 0, category)
                t += 10
            sampler.close('shutdown')

    def tag(self, relative):
        edits = day_evidence.edit_evidence(self.v, ts('00'), ts('23'))
        return {e['path']: e['attribution'] for e in day_evidence.attribute_edits(edits, store.snapshot(self.v)['heartbeat_spans'])}[relative]

    def test_switch_from_t3_to_obsidian_then_save_30_to_55_seconds_later_is_user(self):
        for gap in (30, 45, 55):
            with self.subTest(gap=gap):
                self.touch('20_Concepts/Notes.md', 0, gap)
                self.spans(('com.t3tools.t3code', 'ai_deep', ts('09', minute=58), ts('09', minute=59, second=59)),
                           ('md.obsidian', 'other', ts('10'), ts('10', minute=1)))
                self.assertEqual(self.tag('20_Concepts/Notes.md'), 'user')
                with store.writer(self.v) as db:
                    db.execute('DELETE FROM heartbeat_spans')

    def test_edit_while_the_agent_app_is_in_front_is_agent(self):
        self.touch('20_Concepts/Notes.md', 0, 20)
        self.spans(('com.t3tools.t3code', 'ai_deep', ts('09', minute=59), ts('10', second=40)))
        self.assertEqual(self.tag('20_Concepts/Notes.md'), 'agent')

    def test_edit_within_five_seconds_of_an_agent_span_is_agent(self):
        self.touch('20_Concepts/Notes.md', 0, 14)  # the last T3 tick is 10:00:10
        self.spans(('com.t3tools.t3code', 'ai_deep', ts('09', minute=59), ts('10', second=10)),
                   ('md.obsidian', 'other', ts('10', second=20), ts('10', minute=1)))
        self.assertEqual(self.tag('20_Concepts/Notes.md'), 'agent')

    def test_three_files_in_fifteen_seconds_is_still_an_agent_burst(self):
        for n in range(3):
            self.touch(f'20_Concepts/N{n}.md', 0, 20 + n)
        self.spans(('md.obsidian', 'other', ts('09', minute=59), ts('10', minute=1)))
        edits = day_evidence.edit_evidence(self.v, ts('00'), ts('23'))
        tags = {e['attribution'] for e in day_evidence.attribute_edits(edits, store.snapshot(self.v)['heartbeat_spans'])}
        self.assertEqual(tags, {'agent'})


class DocumentationTests(unittest.TestCase):
    """[ADVISE] voice_empty deletion and unverified_deep are documented."""

    def test_pulse_md_documents_both(self):
        text = (SCRIPTS.parent / 'PULSE.md').read_text(encoding='utf-8')
        for required in ('voice_empty', 'deleted locally', 'without wake confirmation', 'unverified_deep', 'ack-voice-issues'):
            self.assertIn(required, text)


if __name__ == '__main__':
    unittest.main()

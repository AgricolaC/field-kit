"""Evidence/actuals/debrief acceptance through read and explicit writer seams."""
import contextlib
import datetime as dt
import importlib
import importlib.util
import io
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

import understory_cli
import study_cli
import pulse_store as store
from pulse_daemon import Sampler

DAY='2026-11-12'
def ts(hour, day=DAY): return int(dt.datetime.fromisoformat(f'{day}T{hour}:00:00').timestamp())


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.v=Path(self.tmp.name)
        for name in ('day_evidence','wake_debrief'):
            self.assertIsNotNone(importlib.util.find_spec(name), f'{name} capability absent')
        self.evidence=importlib.import_module('day_evidence')
        self.debrief=importlib.import_module('wake_debrief')

    def note(self, text='study-output: Solve the problem\nstudy-output-claimed: true\nstatus: active\n'):
        p=self.v/f'40_Journal/{DAY}.md'; p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text('---\n'+text+'---\n## Voice dump\nA blocker.\n')
        return p

    def compile(self, **kw): return self.evidence.compile_evidence(self.v, DAY, DAY, **kw)

    def test_missing_stores_stay_missing_for_evidence_and_actuals_cli(self):
        for cmd in (['evidence','--from',DAY,'--to',DAY],):
            output=io.StringIO()
            with contextlib.redirect_stdout(output): code=understory_cli.main(cmd+['--vault',str(self.v),'--json'])
            self.assertEqual(code,0,output.getvalue())
            self.assertIn('limitations',json.loads(output.getvalue()))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(study_cli.main(['actuals','--date',DAY,'--vault',str(self.v),'--json']),0)
        self.assertFalse((self.v/'.understory').exists())

    def test_packet_is_bounded_and_ranks_contradictions_with_sources(self):
        store.initialize(self.v); self.note()
        store.point(self.v,ts('08'),'awake')
        s=Sampler(self.v)
        for hour,bundle,category,game in [('09','editor','build',False),('13','game','game',True)]:
            s.tick(ts(hour),bundle,bundle,0,category,game)
            s.tick(ts(hour)+60,bundle,bundle,0,category,game)
        s.close()
        report=self.compile(as_of=ts('20'))
        ids=[c['id'] for c in report['contradictions']]
        self.assertEqual(ids[:3],['CON_OUTPUT_UNCORROBORATED','CON_BUILD_BEFORE_STUDY','CON_SLOW_START'])
        self.assertIn('CON_GAME_DURING_WINDOW',ids) # no authored window: wake..wake+12h while output is uncorroborated
        self.assertTrue(all(c['sources'] for c in report['contradictions']))
        self.assertLessEqual(len(json.dumps(report,ensure_ascii=False)),8000)
        self.assertEqual(report['actuals']['containers']['build'],1)

    def test_game_window_and_rest_apply_only_with_evidence(self):
        store.initialize(self.v)
        self.note('status: active\nstudy-output: Solve\nstudy-window: {start: "09:00", end: "12:00"}\n')
        store.point(self.v,ts('08'),'awake')
        s=Sampler(self.v); s.tick(ts('10'),'g','Game',0,'game',True); s.tick(ts('10')+30,'g','Game',0,'game',True)
        self.assertIn('CON_GAME_DURING_WINDOW',[c['id'] for c in self.compile(as_of=ts('20'))['contradictions']])

    def test_actuals_merge_overlaps_and_cite_inferred_classification(self):
        store.initialize(self.v); store.point(self.v,ts('08'),'awake')
        store.point(self.v,ts('09'),'hard_work_start'); store.point(self.v,ts('10'),'done')
        s=Sampler(self.v); s.tick(ts('09'),'study','Study',0,'study');
        for m in range(1,61): s.tick(ts('09')+m*60,'study','Study',0,'study')
        s.close()
        out=self.compile(as_of=ts('20'))['actuals']
        self.assertEqual(out['containers']['deep'],60)
        self.assertTrue(any('heartbeat_spans' in str(x) for x in out['sources']['deep']))
        self.assertTrue(any('point_events' in str(x) for x in out['sources']['deep']))
        self.assertEqual(out['confirmed'],False)

    def test_prefill_unknown_stays_null_and_frozen_note_is_never_rewritten(self):
        note=self.note('status: active\nbiometrics: {}\nhabits: {}\n')
        data=self.debrief.prefill(self.v,DAY)
        self.assertIsNone(data['wake-time']); self.assertIsNone(data['sleep-time'])
        self.assertIsNone(data['study-minutes']); self.assertIsNone(data['deep-focus']); self.assertIsNone(data['sleep-anchor'])
        before=note.read_bytes()
        self.debrief.write_prefill(self.v,DAY)
        self.assertEqual(note.read_bytes(),before)  # nothing observed: nothing written, nothing nulled
        note.write_text('---\nstatus: frozen\n---\nKeep literally.\n')
        before=note.read_bytes()
        with self.assertRaises(ValueError): self.debrief.write_prefill(self.v,DAY)
        self.assertEqual(note.read_bytes(),before)

    def test_confirmed_wake_and_deep_prefill_never_infer_effort_scores(self):
        store.initialize(self.v); self.note(); store.point(self.v,ts('08'),'awake')
        store.point(self.v,ts('09'),'hard_work_start'); store.point(self.v,ts('11'),'done')
        data=self.debrief.prefill(self.v,DAY)
        self.assertEqual(data['wake-time'],'08:00')
        self.assertEqual(data['study-minutes'],120)
        self.assertFalse(data['deep-focus'])  # 120 min is below the 3h hard-problems floor
        self.assertTrue(self.debrief.prefill(self.v,DAY,deep_threshold_minutes=90)['deep-focus'])
        self.assertNotIn('effort-telemetry',data)

    def test_rationalizations_require_confirmation_and_question_metrics_are_machine_only(self):
        store.initialize(self.v); note=self.note(); before=note.read_bytes()
        rid=self.debrief.rationalization(self.v,'tool tweaking','No problems solved',DAY)
        self.assertEqual(self.compile()['rationalization_matches'],[])
        self.debrief.confirm_rationalization(self.v,rid)
        note.write_text(note.read_text()+'tool tweaking\n')
        self.assertEqual(self.compile()['rationalization_matches'][0]['id'],rid)
        self.debrief.question(self.v,DAY,'Family visit','Off-PC context',ts('20'))
        self.debrief.freeze_metric(self.v,DAY,2,600,1,ts('20'))
        data=store.snapshot(self.v)
        self.assertEqual(data['debrief_metrics'][0]['passes_to_freeze'],2)
        self.assertEqual(data['question_bank'][0]['missing_signal'],'Off-PC context')
        self.assertNotIn('passes-to-freeze',note.read_text())

    def test_weekly_and_reentry_share_schema_and_determine_windows(self):
        p=self.note('status: frozen\n')
        weekly=self.evidence.compile_evidence(self.v,mode='weekly',today=dt.date(2026,11,15))
        reentry=self.evidence.compile_evidence(self.v,mode='reentry',today=dt.date(2026,11,15))
        self.assertEqual(weekly['window']['from'],'2026-11-08')
        self.assertEqual(weekly['window']['to'],'2026-11-14')
        self.assertEqual(reentry['window']['from'],'2026-11-13')
        self.assertEqual(set(weekly),set(reentry))

    def test_vault_mtime_edits_and_domains_are_separate_inferred_evidence(self):
        store.initialize(self.v); self.note(); store.point(self.v,ts('08'),'awake')
        path=self.v/'20_Concepts/Proof.md'; path.parent.mkdir(); path.write_text('Proof')
        os.utime(path,(ts('09'),ts('09')))
        s=Sampler(self.v); s.tick(ts('10'),'org.mozilla.firefox','Firefox',0,'browser'); s.tick(ts('10')+30,'org.mozilla.firefox','Firefox',0,'browser')
        with store.writer(self.v) as db:
            db.execute("INSERT INTO inferred_domains(span_id,browser,domain,visit_ts) VALUES(1,'firefox','arxiv.org',?)",(ts('10'),))
        out=self.compile()
        self.assertEqual(out['vault_edits']['20_Concepts']['count'],1)
        self.assertEqual(out['domains'][0]['confidence'],'inferred')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED',[c['id'] for c in out['contradictions']])

    def test_read_paths_preserve_existing_schema_and_pending_grades(self):
        store.initialize(self.v)
        with store.writer(self.v) as db:
            db.execute('CREATE TABLE sentinel(value TEXT)'); db.execute("INSERT INTO sentinel VALUES('untouched')")
        def fingerprint():
            with store.existing(store.db_path(self.v)) as db:
                return '\n'.join(db.iterdump())
        before=fingerprint()
        self.compile(); self.compile(mode='weekly'); self.debrief.prefill(self.v,DAY)
        self.assertEqual(fingerprint(),before)

    def test_large_transcripts_and_ledgers_do_not_overflow_json_budget(self):
        store.initialize(self.v); self.note()
        with store.writer(self.v) as db:
            for n in range(30):
                db.execute('INSERT INTO voice_dumps(telegram_message_id,message_ts,waking_day,audio_path,transcript) VALUES(?,?,?,?,?)',(n,ts('10'),DAY,'.understory/voice/x','text '*4000))
        output=self.compile()
        self.assertLessEqual(len(json.dumps(output,ensure_ascii=False)),8000)
        self.assertTrue(output['truncated'])

    def test_debrief_cli_requires_explicit_confirmation_and_records_governed_memory(self):
        store.initialize(self.v)
        def call(*args):
            output=io.StringIO()
            with contextlib.redirect_stdout(output):
                code=understory_cli.main(['debrief',*args,'--vault',str(self.v),'--json'])
            return code,json.loads(output.getvalue())
        code,out=call('rationalize','--date',DAY,'--pattern','excuse','--counter-evidence','No output')
        self.assertEqual(code,0,out)
        rid=out['id']
        code,out=call('confirm-rationalization','--id',str(rid))
        self.assertEqual(code,1)
        self.assertEqual(store.snapshot(self.v)['rationalization_ledger'][0]['confirmed_by_operator'],0)
        self.assertEqual(call('confirm-rationalization','--id',str(rid),'--confirmed')[0],0)
        self.assertEqual(call('question','--date',DAY,'--fact','Visitor','--missing-signal','Off-PC')[0],0)
        self.assertEqual(call('freeze-metric','--date',DAY,'--passes','2','--contradictions','1')[0],0)
        code,out=call('memory')
        self.assertEqual(code,0)
        self.assertEqual(out['memory']['debrief_metrics'][0]['passes_to_freeze'],2)

    def test_aspirational_overdue_targets_never_trigger_stale_milestone(self):
        folder=self.v/'30_Academic Operations/P';folder.mkdir(parents=True)
        note=folder/'PURSUIT.md'
        note.write_text('---\nstatus: active\nsitting-status: aspirational\ntarget-date: 2026-11-01\n---\n')
        out=self.compile()
        self.assertNotIn('CON_STALE_MILESTONE',[r['id'] for r in out['contradictions']])
        note.write_text(note.read_text().replace('aspirational','booked'))
        out=self.compile()
        self.assertIn('CON_STALE_MILESTONE',[r['id'] for r in out['contradictions']])

    def test_study_intent_alone_is_not_a_claim_of_completed_output(self):
        self.note('status: active\nstudy-output: Prove theorem\n')
        self.assertNotIn('CON_OUTPUT_UNCORROBORATED',[r['id'] for r in self.compile()['contradictions']])

    def test_five_rules_rank_deterministically_and_actual_cli_json_stays_bounded(self):
        store.initialize(self.v)
        self.note('status: active\nstudy-output: Claimed\nstudy-output-claimed: true\nstudy-window: {start: "09:00", end: "12:00"}\n')
        store.point(self.v,ts('08'),'awake')
        s=Sampler(self.v)
        for t,b,c,g in [(ts('09'),'edit','build',False),(ts('10'),'g','game',True)]:
            s.tick(t,b,b,0,c,g);s.tick(t+30,b,b,0,c,g)
        p=self.v/'60_Projects/P/PURSUIT.md';p.parent.mkdir(parents=True)
        p.write_text('---\nstatus: active\ntarget-date: 2026-11-01\n---\n')
        out=self.compile(as_of=ts('20'))
        self.assertEqual([r['rank'] for r in out['contradictions']],[1,2,3,4,5])
        capture=io.StringIO()
        with contextlib.redirect_stdout(capture):
            self.assertEqual(understory_cli.main(['evidence','--from',DAY,'--to',DAY,'--vault',str(self.v),'--json']),0)
        self.assertLessEqual(len(capture.getvalue().strip()),8000)

    def test_sleep_prefill_requires_next_wake_and_reads_single_canonical_health_target(self):
        store.initialize(self.v);store.point(self.v,ts('08'),'awake')
        store.point(self.v,ts('23'),'sleep')
        self.assertIsNone(self.debrief.prefill(self.v,DAY)['sleep-time'])
        store.point(self.v,ts('08','2026-11-13'),'awake')
        health=self.v/'60_Projects/health/PURSUIT.md';health.parent.mkdir(parents=True)
        health.write_text('---\ndomain: domain/biogenic/health\ntarget-benchmark: Stable 08:30 wake anchor\n---\n')
        values=self.debrief.prefill(self.v,DAY)
        self.assertEqual(values['sleep-time'],'23:00')
        self.assertTrue(values['sleep-anchor'])

    def test_after_midnight_reviews_belong_to_still_open_waking_day(self):
        store.initialize(self.v);store.point(self.v,ts('08'),'awake')
        path=self.v/'.understory/srs.sqlite'
        with contextlib.closing(sqlite3.connect(path)) as db:
            db.executescript("CREATE TABLE srs_cards(card_id TEXT,kind TEXT,deck TEXT,doc_path TEXT); CREATE TABLE srs_reviews(card_id TEXT,review_timestamp INTEGER,review_latency_ms INTEGER); INSERT INTO srs_cards VALUES('c','card','D','20_Concepts/Proof.md');")
            db.execute("INSERT INTO srs_reviews VALUES('c',?,20000)",(ts('02','2026-11-13'),));db.commit()
        out=self.compile(as_of=ts('03','2026-11-13'))
        self.assertEqual(out['retrieval']['reviews'],1)
        self.assertEqual(out['retrieval']['effective_minutes'],0.3)

    def test_many_decks_and_sessions_still_fit_bounded_packet(self):
        store.initialize(self.v)
        with contextlib.closing(sqlite3.connect(self.v/'.understory/srs.sqlite')) as db:
            db.executescript('CREATE TABLE srs_cards(card_id TEXT,kind TEXT,deck TEXT,doc_path TEXT); CREATE TABLE srs_reviews(card_id TEXT,review_timestamp INTEGER,review_latency_ms INTEGER);')
            for n in range(100):
                db.execute('INSERT INTO srs_cards VALUES(?,?,?,?)',(str(n),'card','Long deck name '*10+str(n),'20_Concepts/N.md'))
                db.execute('INSERT INTO srs_reviews VALUES(?,?,20000)',(str(n),ts('10')))
            db.commit()
        out=self.compile()
        self.assertLessEqual(len(json.dumps(out,ensure_ascii=False)),8000)
        self.assertEqual(out['retrieval']['reviews'],100)
        self.assertTrue(out['truncated'])

    def test_new_counter_evidence_does_not_inherit_old_operator_confirmation(self):
        store.initialize(self.v)
        entry=self.debrief.rationalization(self.v,'Pattern','First evidence',DAY)
        self.debrief.confirm_rationalization(self.v,entry)
        self.debrief.rationalization(self.v,'Pattern','Different evidence','2026-11-13')
        row=store.snapshot(self.v)['rationalization_ledger'][0]
        self.assertEqual(row['occurrences'],2)
        self.assertEqual(row['confirmed_by_operator'],0)

    def test_prefill_can_fill_empty_yaml_mapping_slots_without_inventing_values(self):
        p=self.note('status: active\nbiometrics:\nhabits:\n')
        before=p.read_bytes()
        self.debrief.write_prefill(self.v,DAY)
        self.assertEqual(p.read_bytes(),before)  # empty mappings stay empty without observations
        store.initialize(self.v); store.point(self.v,ts('08'),'awake')
        self.debrief.write_prefill(self.v,DAY)
        import frontmatter
        fm=frontmatter.parse_note_header(p).frontmatter
        self.assertEqual(fm['biometrics']['wake-time'],'08:00')
        self.assertIsNone(fm['habits'])  # no habit observed: stays empty, never guessed

    def test_actuals_cli_exposes_when_source_detail_was_trimmed(self):
        store.initialize(self.v);store.point(self.v,ts('08'),'awake')
        s=Sampler(self.v)
        for n in range(60):  # enough distinct spans to exceed the packet cap
            s.tick(ts('09')+n*120,'study','Study',0,'study')
            s.tick(ts('09')+n*120+30,'study','Study',0,'study')
            s.close()
        output=io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(study_cli.main(['actuals','--date',DAY,'--vault',str(self.v),'--json']),0)
        self.assertTrue(json.loads(output.getvalue())['truncated'])

    def test_deep_modes_draft_from_span_reasons_and_unlabelled_candidates(self):
        store.initialize(self.v); self.note(); store.point(self.v, ts('08'), 'awake')
        # 1. Knowledge edit overlapping an Obsidian span -> generate (10 min)
        path = self.v / '20_Concepts/Proof.md'; path.parent.mkdir(); path.write_text('Proof')
        os.utime(path, (ts('09') + 60, ts('09') + 60))
        s = Sampler(self.v)
        for m in range(0, 11):
            s.tick(ts('09') + m * 60, 'md.obsidian', 'Obsidian', 0, 'other')
        s.close()
        # 2. Browser arxiv.org span -> absorb (15 min)
        for m in range(0, 16):
            s.tick(ts('10') + m * 60, 'org.mozilla.firefox', 'Firefox', 0, 'browser')
        arxiv_span_id = s.current
        s.close()
        # 3. AI workspace span without build edit -> unverified_deep (20 min)
        for m in range(0, 21):
            s.tick(ts('11') + m * 60, 'com.t3', 'T3 Code', 0, 'ai_deep')
        s.close()
        # 4. Off-PC work -> off_pc (30 min)
        store.point(self.v, ts('12'), 'hard_work_start')
        store.point(self.v, ts('12') + 1800, 'done')
        with store.writer(self.v) as db:
            db.execute("INSERT INTO inferred_domains(span_id,browser,domain,visit_ts) VALUES(?,'firefox','arxiv.org',?)", (arxiv_span_id, ts('10') + 10))

        draft = self.compile(as_of=ts('20'))['actuals']['deep_modes_draft']
        self.assertEqual(draft['absorb'], 15.0)
        self.assertEqual(draft['generate'], 10.0)
        self.assertIsNone(draft['solve'])
        self.assertEqual(draft['unlabelled_candidates'], {'unverified_deep': 20.0, 'off_pc': 30.0})

    def test_weekly_evidence_evaluates_mode_targets_and_generation_ratio(self):
        # Day 1 (2026-11-11): ship profile, generate 50/100 = 0.5 < 0.70 -> not_met
        d1 = self.v / '40_Journal/2026-11-11.md'; d1.parent.mkdir(parents=True, exist_ok=True)
        d1.write_text('---\nday-profile: ship\nactuals:\n  deep: 100\n  deep-modes: {absorb: 40, generate: 50, solve: 10}\n---\n')
        # Day 2 (2026-11-12): drill profile, solve 30/100 = 0.3 < 0.50 -> not_met
        d2 = self.v / '40_Journal/2026-11-12.md'
        d2.write_text('---\nday-profile: drill\nactuals:\n  deep: 100\n  deep-modes: {absorb: 10, generate: 60, solve: 30}\n---\n')
        # Day 3 (2026-11-13): study profile, no deep-modes -> unknown
        d3 = self.v / '40_Journal/2026-11-13.md'
        d3.write_text('---\nday-profile: study\nactuals:\n  deep: 60\n---\n')

        weekly = self.evidence.compile_evidence(self.v, mode='weekly', today=dt.date(2026, 11, 15))
        gen = weekly['generation']
        self.assertAlmostEqual(gen['days']['2026-11-11']['generation_ratio'], 0.6, places=6)
        self.assertEqual(gen['days']['2026-11-11']['target_status'], 'not_met')
        self.assertAlmostEqual(gen['days']['2026-11-11']['mode_target']['actual_share'], 0.5, places=6)

        self.assertAlmostEqual(gen['days']['2026-11-12']['generation_ratio'], 0.9, places=6)
        self.assertEqual(gen['days']['2026-11-12']['target_status'], 'not_met')
        self.assertAlmostEqual(gen['days']['2026-11-12']['mode_target']['actual_share'], 0.3, places=6)

        self.assertIsNone(gen['days']['2026-11-13']['generation_ratio'])
        self.assertEqual(gen['days']['2026-11-13']['target_status'], 'unknown')

        # Weekly combined: absorb=50, generate=110, solve=40 -> (110+40)/200 = 0.75
        self.assertAlmostEqual(gen['weekly_generation_ratio'], 0.75, places=6)

    def test_weekly_evidence_handles_malformed_atlas_mode_target(self):
        (self.v / '00_Life_Atlas.md').write_text(
            '---\ntype: atlas\nday-profiles:\n  custom:\n    shares: {deep: 0.7, retrieval: 0.2, build: 0.05, maintenance: 0.05}\n    mode_target: {min_share: "bad"}\n---\n'
        )
        d1 = self.v / '40_Journal/2026-11-11.md'; d1.parent.mkdir(parents=True, exist_ok=True)
        d1.write_text('---\nday-profile: custom\nactuals:\n  deep: 100\n  deep-modes: {absorb: 50, generate: 50}\n---')
        weekly = self.evidence.compile_evidence(self.v, mode='weekly', today=dt.date(2026, 11, 15))
        day_gen = weekly['generation']['days']['2026-11-11']
        self.assertIsNone(day_gen['mode_target'])
        self.assertEqual(day_gen['target_status'], 'unknown')


class BiometricsIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name)
        self.evidence = importlib.import_module('day_evidence')
        self.debrief = importlib.import_module('wake_debrief')
        self.bn = importlib.import_module('biometrics_nights')

    def _seed_band_night(self, day, onset_iso, wake_iso, *, total_sleep_min=360.0,
                         deep_min=90.0, light_min=210.0, rem_min=60.0, waso_min=10.0,
                         efficiency=0.95, hr_min_bpm=44.2, hr_mean_bpm=51.3,
                         dip_pct=28.4, rmssd_ms=62.5, rejected_share=0.05, sri=None,
                         tap_to_onset_min=None, wake_to_tap_min=None):
        db = self.bn.db_path(self.v)
        db.parent.mkdir(parents=True, exist_ok=True)
        onset_ms = int(dt.datetime.fromisoformat(onset_iso).timestamp() * 1000)
        wake_ms = int(dt.datetime.fromisoformat(wake_iso).timestamp() * 1000)
        with contextlib.closing(sqlite3.connect(str(db))) as conn:
            conn.executescript(self.bn.NIGHT_SLEEP_SQL + self.bn.NIGHT_PHYSIOLOGY_SQL)
            conn.execute(
                "INSERT OR REPLACE INTO night_sleep "
                "(onset_ts_ms, wake_ts_ms, waking_day, total_sleep_min, deep_min, light_min, rem_min, "
                " awake_min, waso_min, efficiency, tap_to_onset_min, wake_to_tap_min, sri, algo_version, source_hash) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (onset_ms, wake_ms, day, total_sleep_min, deep_min, light_min, rem_min,
                 waso_min, waso_min, efficiency, tap_to_onset_min, wake_to_tap_min, sri, '2', 'h'),
            )
            conn.execute(
                "INSERT OR REPLACE INTO night_physiology "
                "(onset_ts_ms, hr_min_bpm, hr_mean_bpm, day_hr_mean_bpm, dip_pct, rmssd_ms, "
                " beats_total, beats_kept, rejected_share, algo_version, source_hash) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (onset_ms, hr_min_bpm, hr_mean_bpm, 71.6, dip_pct, rmssd_ms, 15000, 14250, rejected_share, '2', 'h'),
            )
            conn.commit()

    def test_evidence_surfaces_band_night_metrics_and_next_sleep_onset(self):
        self._seed_band_night('2026-11-26', '2026-11-26T09:15:00', '2026-11-26T15:40:00',
                              total_sleep_min=368.0, deep_min=83.0, light_min=232.0, rem_min=53.0,
                              waso_min=17.0, efficiency=0.9558, hr_min_bpm=40.74, hr_mean_bpm=47.89,
                              dip_pct=None, rmssd_ms=None, rejected_share=0.1975)
        self._seed_band_night('2026-11-27', '2026-11-27T07:14:00', '2026-11-27T12:29:00',
                              total_sleep_min=314.0, efficiency=0.9968, hr_min_bpm=42.84, rmssd_ms=54.3)
        packet = self.evidence.compile_evidence(self.v, '2026-11-26', '2026-11-26')
        body = packet['body']['2026-11-26']
        self.assertIsNone(body['wake'])
        self.assertIsNone(body['sleep'])
        self.assertIsNone(body['sleep_hours'])
        band = body['band']
        self.assertEqual(band['source'], 'biometrics.sqlite:night_sleep,night_physiology')
        self.assertEqual(band['prior_onset'], '09:15')
        self.assertEqual(band['wake'], '15:40')
        self.assertEqual(band['sleep'], '07:14')
        self.assertEqual(band['sleep_hours'], 6.1)
        self.assertEqual(band['total_sleep_min'], 368.0)
        self.assertEqual(band['deep_min'], 83.0)
        self.assertEqual(band['waso_min'], 17.0)
        self.assertEqual(band['efficiency'], 0.956)
        self.assertEqual(band['hr_min_bpm'], 40.7)
        self.assertIsNone(band['rmssd_ms'])
        self.assertEqual(band['rejected_share'], 0.198)

    def test_prefill_falls_back_to_band_when_no_pulse_taps(self):
        self._seed_band_night('2026-11-26', '2026-11-26T01:15:00', '2026-11-26T08:20:00',
                              total_sleep_min=396.0)
        self._seed_band_night('2026-11-27', '2026-11-27T00:45:00', '2026-11-27T08:10:00',
                              total_sleep_min=410.0)
        health = self.v / '60_Projects/health/PURSUIT.md'
        health.parent.mkdir(parents=True)
        health.write_text('---\ndomain: domain/biogenic/health\nwake-step-target: "08:30"\n---\n', encoding='utf-8')
        note = self.v / '40_Journal/2026-11-26.md'
        note.parent.mkdir(parents=True)
        note.write_text('---\nstatus: active\nbiometrics:\n  wake-time: null\n  sleep-time: null\n  sleep-duration-hours: null\nhabits:\n  sleep-anchor: null\n---\n', encoding='utf-8')

        values = self.debrief.prefill(self.v, '2026-11-26')
        self.assertEqual(values['wake-time'], '08:20')
        self.assertEqual(values['sleep-time'], '00:45')
        self.assertEqual(values['sleep-duration-hours'], 6.6)
        self.assertIs(values['sleep-anchor'], True)

        self.debrief.write_prefill(self.v, '2026-11-26')
        import frontmatter
        fm = frontmatter.parse_note_header(note).frontmatter
        self.assertEqual(fm['biometrics']['wake-time'], '08:20')
        self.assertEqual(fm['biometrics']['sleep-time'], '00:45')
        self.assertEqual(fm['biometrics']['sleep-duration-hours'], 6.6)
        self.assertIs(fm['habits']['sleep-anchor'], True)

    def test_prefill_prefers_taps_for_clock_boundaries_and_band_for_measured_sleep_duration(self):
        store.initialize(self.v)
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-25T23:30:00').timestamp()), 'sleep')
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-26T08:15:00').timestamp()), 'awake')
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-26T23:45:00').timestamp()), 'sleep')
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-27T08:00:00').timestamp()), 'awake')
        self._seed_band_night('2026-11-26', '2026-11-25T23:50:00', '2026-11-26T08:05:00',
                              total_sleep_min=438.0)  # 7.3 h actual sleep vs 8.8 h tap-to-tap
        self._seed_band_night('2026-11-27', '2026-11-27T00:05:00', '2026-11-27T07:55:00',
                              total_sleep_min=420.0)
        values = self.debrief.prefill(self.v, '2026-11-26')
        self.assertEqual(values['wake-time'], '08:15')
        self.assertEqual(values['sleep-time'], '23:45')
        self.assertEqual(values['sleep-duration-hours'], 7.3)

    def test_prefill_falls_back_to_tap_duration_when_band_session_is_stageless(self):
        store.initialize(self.v)
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-26T00:00:00').timestamp()), 'sleep')
        store.point(self.v, int(dt.datetime.fromisoformat('2026-11-26T08:00:00').timestamp()), 'awake')
        self._seed_band_night('2026-11-26', '2026-11-26T00:15:00', '2026-11-26T07:55:00',
                              total_sleep_min=None, deep_min=None, light_min=None, rem_min=None,
                              waso_min=None, efficiency=None)
        values = self.debrief.prefill(self.v, '2026-11-26')
        self.assertEqual(values['sleep-duration-hours'], 8.0)

    def test_multi_day_band_packet_stays_within_budget(self):
        base = dt.date(2026, 11, 1)
        for i in range(25):
            day = (base + dt.timedelta(days=i)).isoformat()
            self._seed_band_night(day, f'{day}T01:00:00', f'{day}T08:00:00', total_sleep_min=390.0)
        packet = self.evidence.compile_evidence(self.v, '2026-11-01', '2026-11-25', mode='reentry')
        self.assertLessEqual(len(json.dumps(packet, ensure_ascii=False)), 8000)

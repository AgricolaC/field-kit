"""vault_config: personal defaults live in the vault, the engine ships neutral ones.

PRE_TASK_SCAFFOLD is scaffold_today's output for an empty vault on 2026-09-15,
captured from the code before Task 5 of plan 2026-11-19-dse-3-vault-telemetry-seam.
With the owner's migrated config the output must stay byte-identical to it.
"""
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

import vault_config
from day_boundary import DayBoundaryEngine
from study.params import DEFAULT_PARAMS

PRE_TASK_SCAFFOLD = '---\ntype: daily-cockpit\ndate: 2026-09-15\nvitality-pulse:\n  physical: 4.0\n  mental: 3.0\nstatus: active\n\n# Biogenic Ground Truth (ADR 0021)\nbiometrics:\n  wake-time: "08:30"\n  sleep-time: ""\n  sleep-duration-hours: \n  sleep-quality: \n\n# 🏛️ Tier 1: Invariant Meta-Habit Tetrad + Oral Health (ADR 0013, ADR 0021)\nhabits:\n  sleep-anchor: false       # Wake anchor held; circadian walkback respected\n  deep-focus: false         # >= 3h uninterrupted theoretical / quant sprint\n  physical-movement: false  # Run, conditioning, or campus foot transit\n  concept-synthesis: false  # Permanent concept card created/refined in 20_Concepts/\n  oral-hygiene: null        # true from 2 Brush taps >= 4 h apart (2 min, iO3); TePe is not required\n\n# ⚡ Tier 2: Active Pursuit Sprints (From 00_Life_Atlas.md)\npursuit-sprints:\n  polito-drills: false\n  gre-quant-set: false\n  phd-faculty-action: false\n\n# Catholic Effort Telemetry (1 to 10 scale + qualitative proof)\neffort-telemetry:\n  vitality:\n    score: \n    proof: ""\n  intellectual-depth:\n    score: \n    proof: ""\n  strategic-agency:\n    score: \n    proof: ""\n  character-integrity:\n    score: \n    proof: ""\n  relational-presence:\n    score: \n    proof: ""\n  attentional-slack:\n    score: \n    proof: ""\n---\n\n# Daily Cockpit — 2026-09-15\n\n## 1. Morning Intake & Somatic Ground Truth\n<!-- ## 1. Biological Ground Truth -->\n- **Waking Time**: 08:30\n- **Vitality Rating**: 4.0/5 physical, 3.0/5 mental.\n- **Nutrition Plan**: Clean whole-food breakfast planned.\n- **Transit & Whereabouts (Next 2h)**: Home desk focus block.\n- **Mid-Day Focus Target**: Morning core focus sprint.\n- **Somatic Health & Dental**: [ ] Morning oral hygiene, hydration, posture floor checked.\n\n### Hard Horizons & Outside World (Next 14 Days)\n*No hard deadlines or milestones in the next 14 days.*\n\n### Ambient Tether (Social & Administrative)\n*All relationships and social rhythms currently within cadence.*\n\n### Active Focal Pursuits (From Life Atlas)\n- _No active pursuits found. Add rows to the "## I. Active Focal Roster" table in 00_Life_Atlas.md._\n\n## 2. Mid-Day Pulse Calibration\n- **Deliverables So Far**: \n- **Context & Energy Check**: \n- **Afternoon Mode Adjustment**: \n\n## 3. Daily Narrative & Operational Recall\n<!-- Conversational recall: study accomplishments, exercise, nutrition, relational presence, and operational friction. -->\n- \n\n## 4. Catholic Effort Telemetry\n<!-- Sovereign 1-10 scores and qualitative proof lines calibrated with agent baseline inference. -->\n- **Vitality**: \n- **Intellectual Depth**: \n- **Strategic Agency**: \n- **Character Integrity**: \n- **Relational Presence**: \n- **Attentional Slack**: \n- **Tomorrow Scoping**: Wake anchor target & primary sprint priority.\n\n## 5. Daily Deliverables & Focus (Max 2–3)\n- [ ] Morning core focus sprint.\n- [ ] \n\n## 6. Daily Scratchpad & Notes\n<!-- Freeform capture during the day -->\n\n## 7. Evening Debrief\n<!-- Populated via fk debrief or seal_debrief -->\n- Status: Active\n'

REPO = SCRIPTS.parent.parent.parent
NEUTRAL_ORAL = 'true once done today; false if skipped'
PERSONAL = ('polito', 'gre-', 'phd', 'io3', 'tepe', 'catholic', 'ecai')

OWNER = {
    'cockpit': {
        'pursuit-sprints': ['polito-drills', 'gre-quant-set', 'phd-faculty-action'],
        'oral-hygiene-note': 'true from 2 Brush taps >= 4 h apart (2 min, iO3); TePe is not required',
        'effort-heading': 'Catholic Effort Telemetry',
    },
    'study': {
        'slot-filters': {
            'gre-vocab': ['deck:Theory::GRE-Vocab'],
            'gre-verbal': ['deck:Theory::GRE-Vocab', 'deck:Theory::GRE-Verbal'],
            'gre-quant': ['deck:Theory::GRE-Quant'],
        },
        'sort-deck': 'Theory::GRE-Vocab',
        'groups-note': '30_Academic Operations/GRE/GRE_Meaning_Groups.md',
    },
}


class VaultConfigTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        (self.vault / '.obsidian').mkdir()
        self.path = self.vault / '.understory' / 'vault_config.json'

    def scaffold(self):
        result = DayBoundaryEngine.scaffold_today(vault=self.vault, target_date='2026-09-15')
        return Path(result['path']).read_text(encoding='utf-8')

    def test_a_missing_file_means_neutral_defaults(self):
        self.assertEqual(vault_config.load(self.vault), {
            'cockpit': {'pursuit-sprints': [], 'oral-hygiene-note': NEUTRAL_ORAL,
                        'effort-heading': 'Effort Telemetry', 'include-effort-telemetry': True},
            'study': {'slot-filters': {}, 'sort-deck': None, 'groups-note': None},
            'dashboard': {'port': 47321, 'applets': []},
        })
        self.assertFalse(self.path.exists())

    def test_a_partial_file_overrides_only_its_keys(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({'study': {'sort-deck': 'Langs::French'}}))
        config = vault_config.load(self.vault)
        self.assertEqual(config['study']['sort-deck'], 'Langs::French')
        self.assertEqual(config['cockpit']['effort-heading'], 'Effort Telemetry')

    def test_a_broken_or_misspelled_file_fails_visibly(self):
        self.path.parent.mkdir()
        for text in ('{not json', json.dumps({'study': {'sort_deck': 'x'}}), json.dumps({'cockpit': {'pursuit-sprints': 'a'}}),
                     json.dumps({'study': {'slot-filters': {'x': ['tag:y']}}}), json.dumps({'study': {'groups-note': '../outside.md'}}),
                     json.dumps({'cockpit': 3})):
            self.path.write_text(text)
            with self.assertRaises(ValueError, msg=text) as caught:
                vault_config.load(self.vault)
            self.assertIn('vault_config.json', str(caught.exception))

    def test_a_section_that_is_not_an_object_says_so(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({'cockpit': 3}))
        with self.assertRaisesRegex(ValueError, 'section cockpit must be an object'):
            vault_config.load(self.vault)

    def test_sprint_keys_that_yaml_would_not_read_as_text_are_refused(self):
        import yaml
        self.path.parent.mkdir()
        for key in ('yes', 'no', 'on', 'off', 'y', 'n', 'true', 'false', 'null', '123', '2026-01-05', '0x1f', '1e3'):
            self.path.write_text(json.dumps({'cockpit': {'pursuit-sprints': ['reading', key]}}))
            with self.assertRaises(ValueError, msg=key):
                vault_config.load(self.vault)
        self.path.write_text(json.dumps({'cockpit': {'pursuit-sprints': ['reading', 'set-2', 'yes-please']}}))
        text = self.scaffold()
        self.assertEqual(list(yaml.safe_load(text.split('---\n')[1])['pursuit-sprints']), ['reading', 'set-2', 'yes-please'])

    def test_study_day_rejects_a_malformed_config_in_one_json_line(self):
        self.path.parent.mkdir()
        self.path.write_text('{not json')
        code, payload = self.study('day', '--date', '2026-01-05')
        self.assertEqual(code, 1)
        self.assertFalse(payload['ok'])
        self.assertIn('vault_config.json', payload['error'])

    def test_migration_dry_run_reports_the_owner_values_and_writes_nothing(self):
        report = vault_config.migrate_owner_defaults(self.vault)
        self.assertTrue(report['dry_run'])
        self.assertEqual(report['write'], OWNER)
        self.assertEqual(report['kept'], [])
        self.assertFalse(self.path.exists())

    def test_migration_writes_once_and_never_overwrites_an_edit(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({'cockpit': {'effort-heading': 'My Heading'}}))
        report = vault_config.migrate_owner_defaults(self.vault, dry_run=False)
        self.assertEqual(report['kept'], ['cockpit.effort-heading'])
        config = vault_config.load(self.vault)
        self.assertEqual(config['cockpit']['effort-heading'], 'My Heading')
        self.assertEqual(config['study'], OWNER['study'])
        again = vault_config.migrate_owner_defaults(self.vault, dry_run=False)
        self.assertEqual(again['write'], {})

    def test_migration_outside_field_kit_says_where_to_run_it(self):
        tree = self.vault / 'scripts'
        tree.mkdir()
        shutil.copy2(SCRIPTS / 'vault_config.py', tree)
        env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
        proc = subprocess.run([sys.executable, '-c', 'import sys, vault_config; vault_config.migrate_owner_defaults(sys.argv[1])',
                               str(self.vault)], cwd=tree, env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn('owner_defaults.json', proc.stderr)
        self.assertIn('field-kit', proc.stderr)

    def test_the_owner_scaffold_is_byte_identical_after_migration(self):
        vault_config.migrate_owner_defaults(self.vault, dry_run=False)
        self.assertEqual(self.scaffold(), PRE_TASK_SCAFFOLD)

    def test_the_neutral_scaffold_names_no_one(self):
        text = self.scaffold()
        self.assertEqual([p for p in PERSONAL if p in text.lower()], [])
        self.assertIn('pursuit-sprints: {}\n', text)
        self.assertIn('## 4. Effort Telemetry\n', text)
        self.assertIn(f'oral-hygiene: null        # {NEUTRAL_ORAL}\n', text)
        self.assertNotIn('brush', text.split('effort-telemetry:')[0].lower())
        import yaml
        front = yaml.safe_load(text.split('---\n')[1])
        self.assertEqual(front['pursuit-sprints'], {})

    def test_sealing_finds_the_old_heading_when_the_config_holds_it(self):
        vault_config.migrate_owner_defaults(self.vault, dry_run=False)
        note = self.vault / '40_Journal' / '2026-09-15.md'
        note.parent.mkdir(parents=True)
        note.write_text(PRE_TASK_SCAFFOLD, encoding='utf-8')
        DayBoundaryEngine.seal_debrief(vault=self.vault, target_date='2026-09-15', completed='x',
                                       scores={'vitality': 7}, proofs={'vitality': 'walked'}, auto_sync=False)
        text = note.read_text(encoding='utf-8')
        self.assertIn('## 4. Catholic Effort Telemetry\n- **Vitality**: 7 — walked', text)
        self.assertEqual(text.count('Effort Telemetry\n'), 1)
        self.assertIn('- **Attentional Slack**:  —\n## 5.', text)  # the block is stripped as before

    def test_sealing_an_old_heading_note_without_config_still_fills_section_4(self):
        note = self.vault / '40_Journal' / '2026-09-15.md'
        note.parent.mkdir(parents=True)
        note.write_text(PRE_TASK_SCAFFOLD, encoding='utf-8')
        result = DayBoundaryEngine.seal_debrief(vault=self.vault, target_date='2026-09-15', completed='x',
                                                scores={'vitality': 7}, proofs={'vitality': 'walked'}, auto_sync=False)
        self.assertIn('## 4. Catholic Effort Telemetry\n- **Vitality**: 7 — walked', note.read_text(encoding='utf-8'))
        self.assertEqual(result['effort_section'], 'updated')

    def test_sealing_a_note_without_section_4_reports_it(self):
        note = self.vault / '40_Journal' / '2026-09-15.md'
        note.parent.mkdir(parents=True)
        note.write_text('---\ntype: daily-cockpit\nstatus: active\n---\n\n## 3. Daily Narrative\n- \n', encoding='utf-8')
        result = DayBoundaryEngine.seal_debrief(vault=self.vault, target_date='2026-09-15', completed='x',
                                                scores={'vitality': 7}, auto_sync=False)
        self.assertEqual(result['effort_section'], 'missing')
        self.assertTrue(any('## 4.' in line and 'frontmatter only' in line for line in result['lines']), result['lines'])

    def test_sealing_a_neutral_note_uses_the_neutral_heading(self):
        self.scaffold()
        DayBoundaryEngine.seal_debrief(vault=self.vault, target_date='2026-09-15', completed='x',
                                       scores={'vitality': 7}, proofs={'vitality': 'walked'}, auto_sync=False)
        text = (self.vault / '40_Journal' / '2026-09-15.md').read_text(encoding='utf-8')
        self.assertIn('## 4. Effort Telemetry\n- **Vitality**: 7 — walked', text)

    def test_study_params_gain_the_configured_slots(self):
        self.assertEqual(set(vault_config.study_params(vault_config.load(self.vault), DEFAULT_PARAMS).slot_filters),
                         {'concept', 'problem'})
        vault_config.migrate_owner_defaults(self.vault, dry_run=False)
        params = vault_config.study_params(vault_config.load(self.vault), DEFAULT_PARAMS)
        self.assertEqual(params.slot_filters['gre-verbal'], ('deck:Theory::GRE-Vocab', 'deck:Theory::GRE-Verbal'))
        self.assertEqual(params.slot_filters['concept'], ('kind:concept',))

    def study(self, *argv):
        import contextlib
        import io
        import study_cli
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = study_cli.main([*argv, '--vault', str(self.vault), '--json'])
        return code, json.loads(out.getvalue())

    def test_without_config_sort_needs_a_deck_and_gre_slots_are_unknown(self):
        code, payload = self.study('sort')
        self.assertEqual(code, 1)
        self.assertIn('--deck', payload['error'])
        self.assertIn('sort-deck', payload['error'])
        code, payload = self.study('compose', '--mode', 'sort')
        self.assertEqual(code, 1)
        self.assertIn('--deck', payload['error'])

    def test_study_help_names_no_pursuit_or_deck(self):
        import study_cli
        parser = study_cli.build_parser()
        text = parser.format_help() + ''.join(a.format_help() for a in parser._subparsers._group_actions[0].choices.values())
        self.assertEqual([p for p in PERSONAL if p in text.lower()], [])

    def sync(self, *argv):
        env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
        return subprocess.run([sys.executable, str(REPO / 'bin' / 'sync-vault-scripts'), '--vault', str(self.vault), *argv],
                              env=env, capture_output=True, text=True, timeout=300)

    def migrate_cli(self, *argv):
        return subprocess.run([sys.executable, str(SCRIPTS / 'vault_config.py'), 'migrate', '--vault', str(self.vault), *argv],
                              capture_output=True, text=True, timeout=60)

    def test_resync_before_migration_is_refused_with_the_migration_hint(self):
        (self.vault / '.understory').mkdir()
        self.assertEqual(self.sync('--write').returncode, 0)  # a fresh vault has no telemetry yet
        refused = self.sync('--write')
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn('vault_config.py migrate --vault', refused.stderr)
        self.assertEqual(self.sync('--check').returncode, 0, 'check stays read-only and allowed')
        dry = self.migrate_cli()
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertTrue(json.loads(dry.stdout)['dry_run'])
        self.assertFalse(self.path.exists())
        applied = self.migrate_cli('--write')
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertTrue(self.path.exists())
        self.assertEqual(self.sync('--write').returncode, 0)

    def test_an_activity_store_alone_also_requires_migration(self):
        (self.vault / '.understory').mkdir()
        (self.vault / '.understory' / 'activity.sqlite').write_bytes(b'')
        refused = self.sync('--write')
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn('migrate', refused.stderr)
        self.assertFalse((self.vault / '.understory' / 'scripts' / 'day_boundary.py').exists())

    def test_the_owner_values_file_matches_what_the_code_used(self):
        self.assertEqual(json.loads((SCRIPTS / 'owner_defaults.json').read_text(encoding='utf-8')), OWNER)


if __name__ == '__main__':
    unittest.main()

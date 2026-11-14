"""Public contracts for portable Turkish profiles and honest habit observations."""
import importlib
import importlib.util
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date
from pathlib import Path

import yaml


class OperatorProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.vault = Path(self.tmp.name) / 'Türkçe Kullanıcı'
        self.vault.mkdir()
        self.assertIsNotNone(importlib.util.find_spec('operator_profile'),
                             'The engine has no portable operator profile capability')
        self.api = importlib.import_module('operator_profile')

    def profile(self, name='Deniz', habits=None):
        data = {'schema-version': 1, 'name': name, 'language': 'tr',
                'habits': habits or [{'id': 'kitap', 'label': 'Kitap okumak'}],
                'effort-enabled': False, 'review-cadence': {'weekly': 'pazar', 'quarterly': True}}
        path = self.vault / '90_Meta/Operator Profile.md'
        path.parent.mkdir(exist_ok=True)
        path.write_text('---\n' + yaml.safe_dump(data, allow_unicode=True) + '---\n# Kullanıcı Profili\n', encoding='utf-8')
        return data

    def test_absent_profile_preserves_legacy_seam(self):
        self.assertIsNone(self.api.load_profile(self.vault))

    def test_invalid_profile_rejected_before_daily_write(self):
        data = self.profile()
        data['habits'].append({'id': '../outside', 'label': 'Hatalı'})
        with self.assertRaisesRegex(ValueError, 'habits'):
            self.api.validate_profile(data)
        data['habits'] = [{'id': 'kitap', 'label': 'Bir'}, {'id': 'kitap', 'label': 'İki'}]
        with self.assertRaisesRegex(ValueError, 'habits'):
            self.api.validate_profile(data)

    def test_turkish_daily_has_unknown_habits_and_no_personal_defaults(self):
        self.profile()
        from day_boundary import DayBoundaryEngine
        result = DayBoundaryEngine.scaffold_today(self.vault, target_date='2026-11-09')
        content = Path(result['path']).read_text(encoding='utf-8')
        header = yaml.safe_load(content.split('---', 2)[1])
        self.assertIsNone(header['habits']['kitap'])
        self.assertIsNone(header['biometrics']['wake-time'])
        self.assertIn('Sabah', content)
        self.assertIn('Deniz', content)
        for inherited in ('PoliTO', 'GRE', 'Catholic', '08:30', 'finasteride'):
            self.assertNotIn(inherited, content)
        before = content
        result = DayBoundaryEngine.scaffold_today(self.vault, target_date='2026-11-09')
        self.assertFalse(result['created'])
        self.assertEqual(before, Path(result['path']).read_text(encoding='utf-8'))

    def test_profile_edits_are_read_on_next_day(self):
        self.profile(name='Deniz')
        self.api.scaffold_daily(self.vault, date(2026, 11, 9))
        self.profile(name='İpek', habits=[{'id': 'yuzme', 'label': 'Yüzmek'}])
        result = self.api.scaffold_daily(self.vault, date(2026, 11, 10))
        content = Path(result['path']).read_text(encoding='utf-8')
        self.assertIn('İpek', content)
        self.assertIn('Yüzmek', content)
        self.assertNotIn('Deniz', content)
        self.assertNotIn('kitap:', content)

    def test_custom_habits_preserve_null_false_true_and_skip_unchanged(self):
        self.profile(habits=[{'id': k, 'label': k} for k in ('kitap', 'yuzme', 'muzik')])
        result = self.api.scaffold_daily(self.vault, date(2026, 11, 9))
        path = Path(result['path'])
        text = path.read_text(encoding='utf-8').replace('yuzme: null', 'yuzme: false').replace('muzik: null', 'muzik: true')
        path.write_text(text, encoding='utf-8')
        first = self.api.sync_habits(self.vault)
        second = self.api.sync_habits(self.vault)
        self.assertEqual(first['updated'], 1)
        self.assertEqual(second['updated'], 0)
        self.assertEqual(second['skipped'], 1)
        with closing(sqlite3.connect(self.vault / '.understory/telemetry.sqlite')) as conn:
            actual = dict(conn.execute('SELECT habit_id, value FROM habit_observations'))
        self.assertEqual(actual, {'kitap': None, 'yuzme': 0, 'muzik': 1})
        report = self.api.habit_report(self.vault)
        self.assertEqual(report['habits']['kitap']['observed'], 0)
        self.assertIsNone(report['habits']['kitap']['rate'])
        self.assertEqual(report['habits']['muzik']['rate'], 1.0)
        self.assertEqual(text, path.read_text(encoding='utf-8'))

    def test_daily_refuses_invalid_dates(self):
        self.profile()
        with self.assertRaises(ValueError):
            self.api.scaffold_daily(self.vault, '../elsewhere')
        self.assertFalse((self.vault / '40_Journal').exists())

    def test_existing_telemetry_command_uses_nullable_profile_observations(self):
        self.profile()
        self.api.scaffold_daily(self.vault, date(2026, 11, 9))
        from telemetry_sync import sync_vault
        result = sync_vault(self.vault)
        self.assertIn('habit_observations', result)
        with closing(sqlite3.connect(self.vault / '.understory/telemetry.sqlite')) as conn:
            self.assertEqual(conn.execute('SELECT value FROM habit_observations').fetchone(), (None,))

    def test_debrief_is_turkish_and_idempotent(self):
        self.profile()
        from day_boundary import DayBoundaryEngine
        DayBoundaryEngine.scaffold_today(self.vault, target_date='2026-11-09')
        result = DayBoundaryEngine.seal_debrief(self.vault, target_date='2026-11-09', completed='Bir kavramı açıkladım', learnings='Örneği bağımsız çözdüm')
        text = Path(result['path']).read_text(encoding='utf-8')
        self.assertIn('Bir kavramı açıkladım', text)
        self.assertIn('Örneği bağımsız çözdüm', text)
        self.assertIn('Akşam', text)
        self.assertEqual(yaml.safe_load(text.split('---', 2)[1])['status'], 'frozen')

    def test_template_without_profile_never_uses_legacy_personal_defaults(self):
        (self.vault / '.understory').mkdir()
        (self.vault / '.understory/release.json').write_text('{}')
        from day_boundary import DayBoundaryEngine
        with self.assertRaisesRegex(ValueError, 'profil'):
            DayBoundaryEngine.scaffold_today(self.vault, target_date='2026-11-09')

    def test_opted_in_effort_scores_keep_proofs_and_aggregate_only_observed_values(self):
        data = self.profile()
        data['effort-enabled'] = True
        path = self.vault / '90_Meta/Operator Profile.md'
        path.write_text(self.api.note_text(data, '# Kullanıcı Profili\n'), encoding='utf-8')
        self.api.scaffold_daily(self.vault, '2026-11-09')
        self.api.update_daily(self.vault, '2026-11-09', mode='debrief',
                              scores={'intellectual-depth': 7}, proofs={'intellectual-depth': 'Kanıtı kendi başıma tamamladım.'})
        report = self.api.habit_report(self.vault)
        self.assertEqual(report['effort']['intellectual-depth']['mean'], 7.0)
        self.assertEqual(report['effort']['intellectual-depth']['observed'], 1)
        with closing(sqlite3.connect(self.vault / '.understory/telemetry.sqlite')) as conn:
            self.assertEqual(conn.execute('SELECT proof FROM effort_observations').fetchone(), ('Kanıtı kendi başıma tamamladım.',))


if __name__ == '__main__':
    unittest.main()

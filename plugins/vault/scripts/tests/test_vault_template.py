"""Boundary tests for a source-selected release and resumable local onboarding."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
import sqlite3
from pathlib import Path

import yaml

SCRIPTS = Path(__file__).resolve().parents[1]


class VaultTemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.vault = self.root / 'Türkçe Çalışma Alanı'
        self.archive = self.root / 'Vault-TR.zip'
        builder = SCRIPTS / 'template_builder.py'
        self.assertTrue(builder.exists(), 'There is no standalone vault release builder')
        result = subprocess.run([sys.executable, str(builder), '--output', str(self.vault), '--zip', str(self.archive)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def run_setup(self, command, answers=None):
        cmd = [sys.executable, str(self.vault / '.understory/scripts/vault_setup.py'), command, '--vault', str(self.vault), '--json']
        if answers is not None:
            cmd += ['--answers', '-']
        return subprocess.run(cmd, input=json.dumps(answers, ensure_ascii=False) if answers is not None else None,
                              capture_output=True, text=True, cwd=self.root,
                              env={k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'VAULT_ROOT', 'AGENT_MEMORY_VAULT')})

    def test_archive_is_clean_complete_and_has_real_skill_directories(self):
        manifest = json.loads((self.vault / '.understory/release.json').read_text(encoding='utf-8'))
        for rel, digest in manifest['files'].items():
            path = self.vault / rel
            self.assertTrue(path.is_file(), rel)
            self.assertFalse(path.is_symlink(), rel)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, rel)
        for required in ('Setup.cmd', 'Vault.cmd', 'Start Here.md', 'AGENTS.md', 'CONTEXT.md', '.obsidian/daily-notes.json'):
            self.assertIn(required, manifest['files'])
        for skill in ('flow', 'vault-setup', 'learn', 'life-interview', 'vault-ingest', 'vault-search', 'vault-health'):
            self.assertTrue((self.vault / '.agents/skills' / skill / 'SKILL.md').is_file())
        with zipfile.ZipFile(self.archive) as archive:
            names = archive.namelist()
            self.assertTrue(all(not n.startswith('/') and '..' not in Path(n).parts for n in names))
            self.assertFalse(any(n.endswith(('.sqlite', '.sqlite-wal', '.sqlite-shm')) or '/.git/' in n for n in names))
        text = '\n'.join(p.read_text(encoding='utf-8') for p in self.vault.rglob('*.md'))
        for private in ('/Users/berkcalisir', 'finasteride', 'PoliTO Exam Sprint', 'Sunday scalp soak', 'Silk bonnet'):
            self.assertNotIn(private, text)
        self.assertIn('Türkçe', text)

    def test_default_build_ships_the_full_engine(self):
        from projection import EXPECTED_SYNC_FILES
        manifest = json.loads((self.vault / '.understory/release.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['engine_files'], sorted(EXPECTED_SYNC_FILES))
        self.assertEqual(manifest['language'], 'tr')

    def test_builder_refuses_nonempty_destination(self):
        result = subprocess.run([sys.executable, str(SCRIPTS / 'template_builder.py'), '--output', str(self.vault)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('dolu', result.stderr.lower())

    def test_archiving_rejects_a_release_contaminated_with_user_data(self):
        from template_builder import archive_release
        note = self.vault / '00_Inbox/Özel Not.md'
        note.write_text('pakete girmemeli', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'manifesto'):
            archive_release(self.vault, self.root / 'contaminated.zip')

    def test_check_is_readonly_and_missing_environment_is_not_success(self):
        before = sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob('*'))
        result = self.run_setup('check')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob('*')))
        self.assertFalse(json.loads(result.stdout)['ok'])

    def test_onboarding_resumes_and_preserves_edited_notes_and_history(self):
        first = self.run_setup('onboard', {'name': 'Deniz'})
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        profile = self.vault / '90_Meta/Operator Profile.md'
        original = profile.read_text(encoding='utf-8')
        profile.write_text(original + '\nKendi eklediğim not.\n', encoding='utf-8')
        history = self.vault / '.understory/history.bin'
        history.write_bytes(b'keep-history')
        answers = {'name': 'Deniz', 'habits': [{'id': 'kitap', 'label': 'Kitap okumak'}],
                   'first-pursuit': {'title': 'Olasılık', 'kind': 'interest', 'objective': 'Rastgeleliği anlamak'}}
        second = self.run_setup('onboard', answers)
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertIn('Kendi eklediğim not.', profile.read_text(encoding='utf-8'))
        repeat = self.run_setup('onboard', answers)
        self.assertEqual(repeat.returncode, 0, repeat.stdout + repeat.stderr)
        self.assertEqual(history.read_bytes(), b'keep-history')
        self.assertTrue((self.vault / '60_Projects/Interests/Olasılık.md').is_file())
        self.assertTrue(json.loads(self.run_setup('status').stdout)['onboarding_complete'])

    def test_invalid_or_conflicting_answers_do_not_change_notes(self):
        result = self.run_setup('onboard', {'name': 'İpek', 'first-pursuit': {'title': 'CON', 'kind': 'interest'}})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.vault / '90_Meta/Operator Profile.md').exists())
        self.assertEqual(self.run_setup('onboard', {'name': 'İpek'}).returncode, 0)
        path = self.vault / '90_Meta/Operator Profile.md'
        before = path.read_bytes()
        result = self.run_setup('onboard', {'name': 'Başka kullanıcı'})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, path.read_bytes())

    def test_native_templates_have_no_community_plugin_runtime(self):
        config = json.loads((self.vault / '.obsidian/community-plugins.json').read_text())
        self.assertEqual(config, [])
        for path in (self.vault / '90_Meta/templates').glob('*.md'):
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('tp.', text)
            self.assertNotIn('execSync', text)
            self.assertNotIn('dataview', text.lower())

    def test_skill_references_and_windows_probe_code_are_valid(self):
        for path in (self.vault / '.agents/skills').rglob('*.md'):
            for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if '://' not in target:
                    self.assertTrue((path.parent / target.split('#')[0]).is_file(), f'{path}: {target}')
        text = (self.vault / 'Setup.cmd').read_text(encoding='utf-8')
        for code in re.findall(r'-c "([^"]+)"', text):
            probe = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
            self.assertEqual(probe.returncode, 0, probe.stderr)

    def test_install_refuses_unrelated_existing_notes_before_writing(self):
        note = self.vault / 'Bir Önceki Kullanıcı.md'
        note.write_text('korunmalı', encoding='utf-8')
        result = self.run_setup('install')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('mevcut', result.stdout.lower())
        self.assertFalse((self.vault / '.understory/runtime').exists())

    def test_check_identifies_modified_engine(self):
        path = self.vault / '.understory/scripts/study_cli.py'
        path.write_text(path.read_text() + '\n# changed\n', encoding='utf-8')
        result = self.run_setup('check')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('study_cli.py', result.stdout)

    def test_optional_semantic_module_imports_without_numpy(self):
        code = '''import sys, importlib.abc
class MissingOptional(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname.split('.')[0] in ('numpy', 'fastembed'):
            raise ModuleNotFoundError(fullname)
sys.meta_path.insert(0, MissingOptional())
sys.path.insert(0, sys.argv[1])
import semantic_engine
assert semantic_engine.np is None
'''
        result = subprocess.run([sys.executable, '-c', code, str(SCRIPTS)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_reports_missing_skill_asset(self):
        (self.vault / '.agents/skills/flow/SKILL.md').unlink()
        result = self.run_setup('check')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('flow/SKILL.md', result.stdout)

    def test_fresh_environment_real_session_reinstall_and_move(self):
        install = self.run_setup('install')
        self.assertEqual(install.returncode, 0, install.stdout + install.stderr)
        python = self.vault / '.understory/runtime/venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        def operator(*args):
            result = subprocess.run([str(python), str(self.vault / '.understory/scripts/operator_cli.py'), *args, '--json'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            value = json.loads(result.stdout)
            self.assertTrue(value.get('ok', True), value)
            return value
        self.assertEqual(self.run_setup('onboard', {'name': 'Deniz', 'habits': [{'id': 'kitap', 'label': 'Kitap okumak'}],
                          'first-pursuit': {'title': 'Olasılık', 'kind': 'interest', 'objective': 'Belirsizliği anlamak'}}).returncode, 0)
        self.assertTrue(operator('today')['path'].endswith('.md'))
        self.assertTrue(operator('weekly')['path'].endswith('.md'))
        self.assertTrue(operator('quarterly')['path'].endswith('.md'))
        note = self.vault / '20_Concepts/Olasılık.md'
        note.write_text('''---
type: concept
title: Olasılık
---
# Olasılık
Bir olayın tüm örnek uzayı üzerindeki normalize ölçüsüdür.
<!-- srs-begin: Kavramlar -->
**Q:** Kesin olayın olasılığı nedir?
**A:** 1.
<!-- srs-end -->
''', encoding='utf-8')
        operator('study', 'sync')
        plan = operator('study', 'compose', '--mode', 'auto', '--minutes', '10')
        # Session identity and item ids come from the public JSON API, never SQL seeding.
        session = plan
        session_id = session['session_id']
        card = next(slot['card_id'] for bundle in session['bundles'] for slot in bundle['slots'] if slot['role'] == 'anchor')
        operator('study', 'grade', '--session', session_id, '--item', card,
                 '--verdict', json.dumps({'result': 'correct', 'hints_used': 0, 'latency_s': 5}), '--rationale', 'Test fikstüründe doğru cevap.')
        operator('study', 'commit', '--session', session_id)
        with closing(sqlite3.connect(self.vault / '.understory/srs.sqlite')) as conn:
            count = conn.execute('SELECT COUNT(*) FROM srs_reviews').fetchone()[0]
        self.assertEqual(count, 1)
        daily = Path(operator('today')['path'])
        daily.write_text(daily.read_text(encoding='utf-8').replace('kitap: null', 'kitap: true'), encoding='utf-8')
        operator('pulse', '--completed', 'Bir kavram', '--energy', 'Uygun', '--next', 'Örneği çöz')
        operator('debrief', '--completed', 'Bir kavram', '--learnings', 'Bağımsız örnek')
        operator('habits')
        before = note.read_bytes()
        self.assertEqual(self.run_setup('install').returncode, 0)
        self.assertEqual(note.read_bytes(), before)
        with closing(sqlite3.connect(self.vault / '.understory/srs.sqlite')) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM srs_reviews').fetchone()[0], count)
        new_root = self.root / 'Taşınmış Kasa'
        self.vault.rename(new_root)
        self.vault = new_root
        self.assertNotEqual(self.run_setup('check').returncode, 0)
        moved = self.run_setup('install')
        self.assertEqual(moved.returncode, 0, moved.stdout + moved.stderr)
        self.assertEqual((self.vault / '20_Concepts/Olasılık.md').read_bytes(), before)
        with closing(sqlite3.connect(self.vault / '.understory/srs.sqlite')) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM srs_reviews').fetchone()[0], count)

    def test_edited_rules_are_preserved_even_before_interview_reaches_them(self):
        self.assertEqual(self.run_setup('onboard', {'name': 'Deniz'}).returncode, 0)
        path = self.vault / '50_Personal/Me/Operator Manual.md'
        path.write_text('# Kendi Kurallarım\nBunu kendim yazdım.\n', encoding='utf-8')
        before = path.read_bytes()
        result = self.run_setup('onboard', {'operator-rules': 'Yeni metin'})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(before, path.read_bytes())

    def test_corrupt_profile_is_reported_without_traceback(self):
        path = self.vault / '90_Meta/Operator Profile.md'
        path.write_text('---\nhabits: [\n---\n', encoding='utf-8')
        result = self.run_setup('onboard', {'name': 'Deniz'})
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Traceback', result.stderr)
        self.assertFalse(json.loads(result.stdout)['ok'])

    def test_linked_runtime_is_never_cleared(self):
        runtime = self.vault / '.understory/runtime'
        runtime.mkdir()
        outside = self.root / 'outside'
        outside.mkdir()
        sentinel = outside / 'keep.txt'
        sentinel.write_text('koru')
        try:
            (runtime / 'venv').symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f'Symlink fixture unavailable: {error}')
        result = self.run_setup('install')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(sentinel.exists())


# Matched case-insensitively at word boundaries over every file of a core build (spec D9).
PRIVATE_PATTERNS = (
    # owner identity: name, username, launchd namespace, email, GitHub handle
    r'berk', r'ahmet', r'berk\s+[cç]al[iı][sş][iı]r', r'calisir', r'berkcalisir', r'com\.berkcalisir', r'ahmetberkc', r'agricolac',
    # health and substance terms
    r'finasteride', r'minoxidil', r'scalp', r'bonnet', r'supplements', r'skin_care', r'cannabis', r'nicotine',
    r'io3', r'tepe',
    # courses, pursuits, decks and real note titles
    r'polito', r'phd-faculty', r'ecai', r'theory::gre-', r'gre-vocab', r'gre-verbal', r'gre-quant',
    r'gre_meaning_groups', r'sleep architecture', r'catholic effort',
    # brands, sites and the music-app example
    r'bumexgarage', r'chromatic', r'spotify',
)
PRIVATE = re.compile(r'(?<![a-z0-9])(?:' + '|'.join(PRIVATE_PATTERNS) + r')(?![a-z0-9])', re.IGNORECASE)
OPTIONAL_NAMES = ('pulse_', 'wake_debrief', 'day_evidence', 'ingest_biometrics', 'telemetry_sync', 'test_telemetry',
                  'gre_engine')


class CoreTemplateTests(unittest.TestCase):
    """A template built with CORE_SYNC_FILES carries no telemetry engine and no private string."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS))
        from projection import CORE_SYNC_FILES
        from template_builder import build_release
        cls._tmp = tempfile.TemporaryDirectory()
        cls.vault = Path(cls._tmp.name) / 'core'
        cls.manifest = build_release(cls.vault, engine_files=CORE_SYNC_FILES)
        cls.core = CORE_SYNC_FILES

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def files(self):
        return sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob('*') if p.is_file())

    def test_manifest_lists_only_the_core_engine(self):
        self.assertEqual(self.manifest['engine_files'], sorted(self.core))
        self.assertIn('.understory/scripts/telemetry_port.py', self.manifest['files'])

    def test_no_telemetry_or_gre_file_or_test_lands_in_the_output(self):
        leaked = [rel for rel in self.files()
                  if rel.endswith('.plist') or '/gre/' in rel or any(name in Path(rel).name for name in OPTIONAL_NAMES)]
        self.assertEqual(leaked, [])

    def test_no_private_string_in_any_file(self):
        found = [f'{rel}:{line}: {match.group(0)}' for rel in self.files()
                 for line, text in enumerate((self.vault / rel).read_bytes().decode('utf-8', errors='replace').splitlines(), 1)
                 for match in PRIVATE.finditer(text)]
        self.assertEqual(found, [])

    def test_the_scan_catches_each_category(self):
        for sample in ('Berk', 'Ahmet', 'Berk Çalışır', 'com.berkcalisir.x', 'AgricolaC/field-kit', 'Finasteride 1mg', 'iO3 brush',
                       'Theory::GRE-Vocab', 'polito-drills', 'Catholic Effort Telemetry', 'bumexgarage.com', 'Spotify'):
            self.assertRegex(sample, PRIVATE)
        for clean in ('tepeler', 'stepper', 'congress', 'joint distribution'):
            self.assertNotRegex(clean, PRIVATE)

    def test_a_short_real_session_runs_on_the_core_build(self):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'VAULT_ROOT', 'AGENT_MEMORY_VAULT')}
        scripts = self.vault / '.understory/scripts'

        def run(script, *argv, answers=None):
            proc = subprocess.run([sys.executable, str(scripts / script), *argv], cwd=self.vault, env=env,
                                  input=None if answers is None else json.dumps(answers, ensure_ascii=False),
                                  capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0, f'{script} {argv}: {proc.stdout}{proc.stderr}')
            return proc.stdout

        run('vault_setup.py', 'onboard', '--vault', str(self.vault), '--json', '--answers', '-',
            answers={'name': 'Deniz', 'first-pursuit': {'title': 'Olasılık', 'kind': 'interest', 'objective': 'Belirsizliği anlamak'}})
        run('operator_cli.py', 'today', '--json')
        run('operator_cli.py', 'study', 'sync', '--json')
        run('operator_cli.py', 'study', 'day', '--json')
        run('operator_cli.py', 'study', 'plan', '--json')


if __name__ == '__main__':
    unittest.main()

"""Distribution contract tests: fixtures never read the personal vault."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from build import build_release, archive_release


def load_installer(root):
    spec = importlib.util.spec_from_file_location('academic_install', root / 'Field-Kit/install.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def snapshot(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'İpek çalışma & paket'
        build_release(self.root)
        self.vault = self.root / 'Obsidian-Vault-TR'
        self.installer = load_installer(self.root)

    def test_layout_and_projection_have_one_router(self):
        self.assertTrue((self.root / 'Setup.cmd').is_file())
        self.assertTrue((self.root / 'Field-Kit/release.json').is_file())
        skills = list((self.vault / '.agents/skills').glob('*/SKILL.md'))
        self.assertEqual(len(skills), 16)
        self.assertEqual(len([p for p in skills if p.parent.name == 'flow']), 1)
        self.assertFalse(any(p.is_symlink() for p in self.root.rglob('*')))

    def test_install_is_repeatable_and_preserves_notes_and_history(self):
        self.assertTrue(self.installer.install(self.vault)['ok'])
        profile = self.vault / '90_Meta/Academic Preferences.md'
        profile.write_text(profile.read_text() + '\nBenim seçtiğim atıf biçimi.\n', encoding='utf-8')
        history = self.vault / '.understory/history.bin'
        history.write_bytes(b'real-history')
        before = snapshot(self.vault)
        self.assertTrue(self.installer.install(self.vault)['ok'])
        self.assertEqual(before, snapshot(self.vault))
        self.assertEqual(history.read_bytes(), b'real-history')

    def test_check_is_read_only_and_requires_a_receipt(self):
        before = snapshot(self.root)
        self.assertFalse(self.installer.install(self.vault, check=True)['ok'])
        self.assertEqual(before, snapshot(self.root))
        self.installer.install(self.vault)
        before = snapshot(self.root)
        self.assertTrue(self.installer.install(self.vault, check=True)['ok'])
        self.assertEqual(before, snapshot(self.root))

    def test_conflicting_skill_fails_before_any_write(self):
        skill = self.vault / '.agents/skills/academic-writing/SKILL.md'
        skill.write_text('kişisel becerim', encoding='utf-8')
        before = snapshot(self.root)
        with self.assertRaisesRegex(ValueError, 'çakış'):
            self.installer.install(self.vault)
        self.assertEqual(before, snapshot(self.root))

    def test_missing_payload_fails_without_mutation(self):
        path = self.root / 'Field-Kit/skills/academic-writing/SKILL.md'
        path.unlink()
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            self.installer.install(self.vault)
        self.assertEqual(before, snapshot(self.root))

    def test_source_tampering_fails_without_mutation(self):
        path = self.root / 'Field-Kit/skills/academic-writing/SKILL.md'
        path.write_text('tamper', encoding='utf-8')
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            self.installer.install(self.vault)
        self.assertEqual(before, snapshot(self.root))

    def test_symlinked_destination_is_refused(self):
        target = self.vault / '.agents/skills/academic-writing'
        shutil.rmtree(target)
        outside = Path(self.temp.name) / 'outside'
        outside.mkdir()
        target.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'bağlantı'):
            self.installer.install(self.vault)
        self.assertEqual(list(outside.iterdir()), [])

    def test_receipt_symlink_is_refused(self):
        outside = Path(self.temp.name) / 'private.json'
        outside.write_text('{}')
        (self.vault / '.understory/field-kit.json').symlink_to(outside)
        with self.assertRaisesRegex(ValueError, 'bağlantı'):
            self.installer.install(self.vault)
        self.assertEqual(outside.read_text(), '{}')

    def test_manifest_traversal_is_refused(self):
        manifest = self.root / 'Field-Kit/release.json'
        data = json.loads(manifest.read_text())
        data['projection']['../escape.md'] = 'skills/academic-writing/SKILL.md'
        manifest.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.installer.install(self.vault)
        self.assertFalse((self.root / 'escape.md').exists())

    def test_projection_retargeting_is_refused(self):
        manifest = self.root / 'Field-Kit/release.json'
        data = json.loads(manifest.read_text())
        (self.vault / '.agents/skills/academic-writing/SKILL.md').unlink()
        data['projection']['.agents/skills/academic-writing/SKILL.md'] = 'install.py'
        manifest.write_text(json.dumps(data))
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            self.installer.install(self.vault)
        self.assertEqual(before, snapshot(self.root))

    def test_parent_file_conflict_is_rejected_before_writes(self):
        target = self.vault / '.agents/skills/academic-writing'
        shutil.rmtree(target)
        target.write_text('korunacak dosya')
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            self.installer.install(self.vault)
        self.assertEqual(before, snapshot(self.root))

    def test_moving_bundle_keeps_install_valid(self):
        self.installer.install(self.vault)
        moved = Path(self.temp.name) / 'Yeni klasör'
        shutil.move(str(self.root), moved)
        installer = load_installer(moved)
        self.assertTrue(installer.install(moved / 'Obsidian-Vault-TR', check=True)['ok'])

    def test_repair_missing_skill_only_preserves_other_user_data(self):
        self.installer.install(self.vault)
        target = self.vault / '.agents/skills/academic-writing/SKILL.md'
        target.unlink()
        self.assertFalse(self.installer.install(self.vault, check=True)['ok'])
        self.assertTrue(self.installer.install(self.vault)['ok'])
        self.assertTrue(target.is_file())

    def test_standalone_installer_refuses_unprepared_vault(self):
        # A separately built generic release must run its technical setup first.
        other = Path(self.temp.name) / 'generic'
        sys.path.insert(0, str(BASE.parents[1] / 'plugins/vault/scripts'))
        from template_builder import build_release as vault_build
        vault_build(other)
        before = snapshot(other)
        with self.assertRaisesRegex(ValueError, 'Setup'):
            self.installer.install(other)
        self.assertEqual(before, snapshot(other))

    def test_archive_roundtrip_manifest_and_contamination_rejection(self):
        archive = Path(self.temp.name) / 'bundle.zip'
        archive_release(self.root, archive)
        with zipfile.ZipFile(archive) as zipped:
            manifest = json.loads(zipped.read('bundle-release.json'))
            actual = {n for n in zipped.namelist() if not n.endswith('/')}
            self.assertEqual(actual, set(manifest['files']) | {'bundle-release.json'})
            for name, digest in manifest['files'].items():
                self.assertEqual(hashlib.sha256(zipped.read(name)).hexdigest(), digest)
        (self.vault / '00_Inbox/private.md').write_text('private')
        with self.assertRaises(ValueError):
            archive_release(self.root, Path(self.temp.name) / 'bad.zip')

    def test_builder_and_archive_refuse_overwrite(self):
        before = snapshot(self.root)
        with self.assertRaises(ValueError):
            build_release(self.root)
        self.assertEqual(before, snapshot(self.root))
        archive = Path(self.temp.name) / 'existing.zip'
        archive.write_bytes(b'keep')
        with self.assertRaises(ValueError):
            archive_release(self.root, archive)
        self.assertEqual(archive.read_bytes(), b'keep')

    def test_skill_links_and_command_probes(self):
        for path in (self.vault / '.agents/skills').rglob('*.md'):
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'\]\(([^)]+)\)', text):
                if '://' not in target:
                    self.assertTrue((path.parent / target.split('#')[0]).is_file(), f'{path}: {target}')
        for path in self.root.rglob('*.cmd'):
            for code in re.findall(r'-c "([^"]+)"', path.read_text(encoding='utf-8')):
                result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_common_setup_conflict_precedes_environment_creation(self):
        (self.vault / '.agents/skills/academic-writing/SKILL.md').write_text('kullanıcının becerisi')
        before = snapshot(self.root)
        result = subprocess.run([sys.executable, '-B', str(self.root / 'Field-Kit/setup_bundle.py'), '--json'],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(json.loads(result.stdout)['ok'])
        self.assertEqual(before, snapshot(self.root))
        self.assertFalse((self.vault / '.understory/runtime').exists())

    def test_common_check_is_readonly_without_environment(self):
        before = snapshot(self.root)
        result = subprocess.run([sys.executable, '-B', str(self.root / 'Field-Kit/setup_bundle.py'), '--check', '--json'],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(json.loads(result.stdout)['ok'])
        self.assertEqual(before, snapshot(self.root))

    def test_cli_check_missing_receipt_fails_with_json_and_no_writes(self):
        before = snapshot(self.root)
        result = subprocess.run([sys.executable, '-B', str(self.root / 'Field-Kit/install.py'),
                                 '--vault', str(self.vault), '--check', '--json'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(json.loads(result.stdout)['ok'])
        self.assertEqual(before, snapshot(self.root))


if __name__ == '__main__':
    unittest.main()

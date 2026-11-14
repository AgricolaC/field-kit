"""bin/check-vault picks the engine's interpreter and fails fast on missing modules."""
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parents[4] / 'bin' / 'check-vault'


@unittest.skipUnless(GATE.is_file(), 'gate lives in field-kit, not in the projection')
@unittest.skipIf(os.environ.get('UNDERSTORY_GATE_RUNNING'), 'never re-enter the gate from inside it')
class CheckVaultInterpreterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def interpreter(self, name, blocked=()):
        """A python that cannot import `blocked` modules, as if they were not installed."""
        shadow = self.root / f'{name}-shadow'
        shadow.mkdir()
        for module in blocked:
            (shadow / f'{module}.py').write_text('raise ImportError("blocked for the test")\n')
        path = self.root / name
        path.write_text(f'#!/bin/sh\nPYTHONPATH="{shadow}" exec "{sys.executable}" "$@"\n')
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return path

    def run_gate(self, **env):
        base = {'PATH': os.environ['PATH'], 'HOME': str(self.root / 'home')}
        base.update(env)
        return subprocess.run([str(GATE), '--env'], capture_output=True, text=True, env=base, timeout=60)

    def test_explicit_interpreter_wins_and_missing_modules_fail_in_one_line(self):
        python = self.interpreter('py-missing', blocked=('fastembed', 'pygments'))
        result = self.run_gate(UNDERSTORY_PY=str(python))
        self.assertEqual(result.returncode, 1)
        lines = result.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, result.stderr)
        self.assertIn('fastembed', lines[0])
        self.assertIn('pygments', lines[0])
        self.assertIn(str(python), lines[0])

    def test_default_is_the_understory_venv_when_it_exists(self):
        venv = self.root / 'home' / '.understory-venv' / 'bin'
        venv.mkdir(parents=True)
        python = self.interpreter('py-venv', blocked=('fastembed',))
        (venv / 'python').symlink_to(python)
        result = self.run_gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn('fastembed', result.stderr)
        self.assertIn('.understory-venv/bin/python', result.stderr)

    def test_unusable_explicit_interpreter_is_named(self):
        result = self.run_gate(UNDERSTORY_PY=str(self.root / 'nope'))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1)
        self.assertIn(str(self.root / 'nope'), result.stderr)

    def test_complete_interpreter_passes_the_environment_check(self):
        python = self.interpreter('py-ok')
        result = self.run_gate(UNDERSTORY_PY=str(python))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(python), result.stdout)


if __name__ == '__main__':
    unittest.main()

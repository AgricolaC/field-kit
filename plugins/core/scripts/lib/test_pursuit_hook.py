"""SessionStart signposts follow the event's working directory."""
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[3] / 'vault/hooks/pursuit-context.sh'
SYNC_HOOK = Path(__file__).resolve().parents[3] / 'vault/hooks/vault-sync-check.sh'


class PursuitHookTests(unittest.TestCase):
    def test_codex_event_cwd_wins_over_launcher_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'vault with spaces'
            project.mkdir()
            launcher = root / 'launcher'
            launcher.mkdir()
            (project / 'PURSUIT.md').write_text('# Current pursuit\n')
            result = subprocess.run(
                ['bash', str(HOOK)], cwd=launcher,
                input=json.dumps({'cwd': str(project), 'hook_event_name': 'SessionStart'}),
                text=True, capture_output=True, check=True,
            )
            self.assertIn('PURSUIT.md', result.stdout)
            self.assertIn('vault:learn', result.stdout)

    def test_malformed_event_fails_open_and_stays_quiet(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(['bash', str(HOOK)], cwd=directory,
                                    input='{bad', text=True, capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '')

    def test_antigravity_mode_emits_json_when_quiet_and_inject_steps_when_found(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            quiet = subprocess.run(
                ['bash', str(HOOK), 'antigravity'], cwd=root,
                input=json.dumps({'cwd': str(root)}), text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(quiet.stdout), {})

            (root / 'PURSUIT.md').write_text('# Current pursuit\n')
            found = subprocess.run(
                ['bash', str(HOOK), 'antigravity'], cwd=root,
                input=json.dumps({'cwd': str(root)}), text=True, capture_output=True, check=True,
            )
            payload = json.loads(found.stdout)
            msg = payload['injectSteps'][0]['systemMessage']
            self.assertIn('PURSUIT.md', msg['systemMessage'])
            self.assertIn('PURSUIT.md', msg['metadata']['user_markdown'])


class VaultSyncHookTests(unittest.TestCase):
    def _mock_sync(self, directory: Path, code: int) -> Path:
        script = directory / 'understory-sync'
        script.write_text(f'#!/bin/sh\nexit {code}\n')
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
        return script

    def test_exit_0_and_2_stay_silent_while_exit_1_warns_of_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            for code, expects_warning in ((0, False), (2, False), (1, True)):
                sync_bin = self._mock_sync(tmp, code)
                env = {**os.environ, 'UNDERSTORY_SYNC_BIN': str(sync_bin)}
                proc = subprocess.run(
                    ['bash', str(SYNC_HOOK)], cwd=tmp, env=env, text=True, capture_output=True, check=True,
                )
                if expects_warning:
                    self.assertIn('drifted', proc.stdout)
                    self.assertIn('understory-sync --write', proc.stdout)
                else:
                    self.assertEqual(proc.stdout, '', f'exit {code} should stay quiet')

    def test_antigravity_mode_emits_json(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            sync_0 = self._mock_sync(tmp, 0)
            quiet = subprocess.run(
                ['bash', str(SYNC_HOOK), 'antigravity'], cwd=tmp,
                env={**os.environ, 'UNDERSTORY_SYNC_BIN': str(sync_0)},
                text=True, capture_output=True, check=True,
            )
            self.assertEqual(json.loads(quiet.stdout), {})

            sync_1 = self._mock_sync(tmp, 1)
            drifted = subprocess.run(
                ['bash', str(SYNC_HOOK), 'antigravity'], cwd=tmp,
                env={**os.environ, 'UNDERSTORY_SYNC_BIN': str(sync_1)},
                text=True, capture_output=True, check=True,
            )
            payload = json.loads(drifted.stdout)
            msg = payload['injectSteps'][0]['systemMessage']
            self.assertIn('drifted', msg['systemMessage'])
            self.assertIn('drifted', msg['metadata']['user_markdown'])


if __name__ == '__main__':
    unittest.main()

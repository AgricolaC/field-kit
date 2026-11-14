"""SessionStart signposts follow the event's working directory."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[3] / 'vault/hooks/pursuit-context.sh'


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


if __name__ == '__main__':
    unittest.main()

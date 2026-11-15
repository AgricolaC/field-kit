"""Tests for mlx_whisper subprocess isolation and AppKit autorelease pool cleanup."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import pulse_sources as sources
import pulse_store as store
import pulse_telegram as telegram


class FakeTelegram:
    def __init__(self):
        self.files = []

    def call(self, method, payload):
        if method == 'getFile':
            self.files.append(payload['file_id'])
            return {'file_path': 'voice/test.oga'}
        if method == 'getUpdates':
            return []
        return {}

    def download(self, path):
        return b'fake ogg audio'


class MlxWhisperSubprocessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pkg_dir = self.root / 'fake_pkgs'
        self.pkg_dir.mkdir()
        self.vault = self.root / 'vault'
        self.vault.mkdir()
        store.initialize(self.vault)

    def _install_fake_mlx(self, body: str):
        (self.pkg_dir / 'mlx_whisper.py').write_text(body, encoding='utf-8')
        prior_mlx = sys.modules.pop('mlx_whisper', None)
        self.addCleanup(lambda: sys.modules.pop('mlx_whisper', None) if prior_mlx is None else sys.modules.__setitem__('mlx_whisper', prior_mlx))
        sys.path.insert(0, str(self.pkg_dir))
        self.addCleanup(lambda: sys.path.remove(str(self.pkg_dir)) if str(self.pkg_dir) in sys.path else None)
        prior_pp = os.environ.get('PYTHONPATH')
        new_pp = str(self.pkg_dir) if not prior_pp else f'{self.pkg_dir}{os.pathsep}{prior_pp}'
        os.environ['PYTHONPATH'] = new_pp
        if prior_pp is None:
            self.addCleanup(lambda: os.environ.pop('PYTHONPATH', None))
        else:
            self.addCleanup(lambda: os.environ.__setitem__('PYTHONPATH', prior_pp))

    def test_mlx_whisper_runs_in_child_subprocess_with_noisy_stdout_and_is_never_imported_in_parent(self):
        marker = self.root / 'worker_meta.json'
        audio = self.root / 'clip.ogg'
        audio.write_bytes(b'audio')
        self._install_fake_mlx(
            f"""
import json, os, sys
from pathlib import Path

def transcribe(audio_path, path_or_hf_repo=None, language=None):
    print('Fetching 4 files: 100%|██████████| 4/4 [00:01<00:00,  3.20it/s]')
    print('{{"not": "the transcript"}}')
    print('tqdm progress noise', file=sys.stderr)
    Path({str(marker)!r}).write_text(json.dumps({{
        'pid': os.getpid(),
        'audio_path': audio_path,
        'repo': path_or_hf_repo,
        'language': language,
    }}), encoding='utf-8')
    return {{'text': '  merhaba dunya  ', 'language': 'tr'}}
"""
        )

        text, language = telegram.transcribe_local(audio)

        self.assertEqual((text, language), ('merhaba dunya', 'tr'))
        self.assertNotIn('mlx_whisper', sys.modules)
        self.assertTrue(marker.is_file())
        meta = json.loads(marker.read_text(encoding='utf-8'))
        self.assertNotEqual(meta['pid'], os.getpid())
        self.assertEqual(meta['audio_path'], str(audio))
        self.assertEqual(meta['repo'], 'mlx-community/whisper-large-v3-turbo')
        self.assertIsNone(meta['language'])

    def test_mlx_whisper_subprocess_failure_raises_called_process_error_and_marks_voice_failed(self):
        calls_file = self.root / 'calls.txt'
        self._install_fake_mlx(
            f"""
from pathlib import Path

def transcribe(audio_path, path_or_hf_repo=None, language=None):
    with Path({str(calls_file)!r}).open('a', encoding='utf-8') as f:
        f.write(audio_path + '\\n')
    raise RuntimeError('Invalid data found when processing input')
"""
        )
        bot = telegram.Telegram(self.vault, {42}, FakeTelegram(), transcribe=telegram.transcribe_local)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            bot.drain([{'update_id': 1, 'message': {'message_id': 10, 'date': 1700000000, 'chat': {'id': 42}, 'voice': {'file_id': 'f10'}}}], 1700000000)
            for _ in range(4):
                bot.retry_voice()

        self.assertNotIn('mlx_whisper', sys.modules)
        self.assertEqual(len(calls_file.read_text(encoding='utf-8').splitlines()), 1)
        failed = store.state(self.vault, 'voice_failed:10')
        self.assertIsNotNone(failed)
        self.assertIn('invalid media', json.loads(failed)['reason'])

    def test_mlx_whisper_empty_clip_marks_voice_empty_and_deletes_audio(self):
        self._install_fake_mlx(
            """
def transcribe(audio_path, path_or_hf_repo=None, language=None):
    return {'text': '   ', 'language': 'en'}
"""
        )
        bot = telegram.Telegram(self.vault, {42}, FakeTelegram(), transcribe=telegram.transcribe_local)
        with contextlib.redirect_stderr(io.StringIO()):
            bot.drain([{'update_id': 1, 'message': {'message_id': 11, 'date': 1700000000, 'chat': {'id': 42}, 'voice': {'file_id': 'f11'}}}], 1700000000)

        self.assertNotIn('mlx_whisper', sys.modules)
        self.assertIsNotNone(store.state(self.vault, 'voice_empty:11'))
        row = store.snapshot(self.vault)['voice_dumps'][0]
        self.assertFalse((self.vault / row['audio_path']).exists())

    def test_mlx_whisper_uses_600s_timeout_and_preserves_timeout_retry_behavior(self):
        audio = self.root / 'clip.ogg'
        audio.write_bytes(b'audio')
        with patch('importlib.util.find_spec', return_value=object()), \
             patch('subprocess.run', side_effect=subprocess.TimeoutExpired([sys.executable], 600)) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                telegram.transcribe_local(audio)
        self.assertEqual(run.call_args.args[0][0], sys.executable)
        self.assertEqual(run.call_args.kwargs.get('timeout'), 600)

    def test_whisper_cli_fallback_still_works_when_mlx_whisper_is_absent(self):
        audio = self.root / 'clip.ogg'
        audio.write_bytes(b'audio')
        model = self.root / 'ggml-large-v3-turbo.bin'
        model.write_bytes(b'model')

        def fake_which(name):
            return f'/opt/homebrew/bin/{name}' if name in ('whisper-cli', 'ffmpeg') else None

        def fake_run(cmd, **kwargs):
            if cmd[0] == '/opt/homebrew/bin/whisper-cli':
                out_prefix = Path(cmd[cmd.index('-of') + 1])
                out_prefix.with_suffix('.json').write_text(
                    json.dumps({'transcription': [{'text': 'hello'}, {'text': 'world'}], 'result': {'language': 'en'}}),
                    encoding='utf-8',
                )
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with patch('importlib.util.find_spec', return_value=None),              patch('shutil.which', side_effect=fake_which),              patch.dict('os.environ', {'FIELDKIT_WHISPER_MODEL': str(model)}),              patch('subprocess.run', side_effect=fake_run):
            self.assertEqual(telegram.transcribe_local(audio), ('hello world', 'en'))


class AutoreleasePoolSamplingTests(unittest.TestCase):
    def _mock_appkit(self, events=None):
        class App:
            def bundleIdentifier(self):
                if events is not None:
                    events.append('bundleIdentifier')
                return 'com.apple.Terminal'

            def localizedName(self):
                if events is not None:
                    events.append('localizedName')
                return 'Terminal'

            def bundleURL(self):
                if events is not None:
                    events.append('bundleURL')
                return None

            def processIdentifier(self):
                if events is not None:
                    events.append('processIdentifier')
                return 10

        class Workspace:
            @staticmethod
            def sharedWorkspace():
                return Workspace()

            def frontmostApplication(self):
                if events is not None:
                    events.append('frontmostApplication')
                return App()

        class RunLoop:
            @staticmethod
            def currentRunLoop():
                return RunLoop()

            def runUntilDate_(self, date):
                if events is not None:
                    events.append(('runUntilDate_', date))

        class Date:
            @staticmethod
            def dateWithTimeIntervalSinceNow_(seconds):
                return seconds

        return types.SimpleNamespace(NSWorkspace=Workspace, NSRunLoop=RunLoop, NSDate=Date)

    def _mock_system(self, args, **kwargs):
        result = '"HIDIdleTime" = 0' if args[0].endswith('ioreg') else '10 1 /System/Applications/Utilities/Terminal.app/Contents/MacOS/Terminal'
        return subprocess.CompletedProcess(args, 0, result, '')

    def test_sample_wraps_nsworkspace_calls_in_objc_autorelease_pool_when_present(self):
        events = []

        @contextlib.contextmanager
        def fake_pool():
            events.append('pool_enter')
            try:
                yield
            finally:
                events.append('pool_exit')

        appkit = self._mock_appkit(events)
        objc_mod = types.SimpleNamespace(autorelease_pool=fake_pool)
        with patch.dict('sys.modules', {'AppKit': appkit, 'objc': objc_mod}), \
             patch('subprocess.run', side_effect=self._mock_system):
            out = sources.sample({})

        self.assertEqual(out['bundle_id'], 'com.apple.Terminal')
        self.assertEqual(out['category'], 'build')
        self.assertEqual(events[0], 'pool_enter')
        self.assertEqual(events[-1], 'pool_exit')
        for call in ('frontmostApplication', 'bundleIdentifier', 'localizedName', 'bundleURL', 'processIdentifier'):
            self.assertIn(call, events[1:-1])

    def test_sample_runs_the_run_loop_before_reading_the_cached_frontmost_app(self):
        # frontmostApplication() only refreshes when the run loop delivers
        # activation events; without a pump the launch-time app sticks forever.
        events = []
        with patch.dict('sys.modules', {'AppKit': self._mock_appkit(events), 'objc': None}), \
             patch('subprocess.run', side_effect=self._mock_system):
            sources.sample({})
        pump = events.index(('runUntilDate_', sources.RUN_LOOP_PUMP_SECONDS))
        self.assertLess(pump, events.index('frontmostApplication'))
        self.assertGreater(sources.RUN_LOOP_PUMP_SECONDS, 0)

    def test_sample_refuses_worker_threads_whose_run_loop_never_sees_activation(self):
        import threading
        errors = []
        def worker():
            try:
                sources.sample({})
            except RuntimeError as error:
                errors.append(error)
        with patch.dict('sys.modules', {'AppKit': self._mock_appkit(), 'objc': None}), \
             patch('subprocess.run', side_effect=self._mock_system):
            thread = threading.Thread(target=worker)
            thread.start()
            thread.join()
        self.assertEqual(len(errors), 1)

    def test_sample_succeeds_with_mocked_appkit_when_objc_is_absent(self):
        appkit = self._mock_appkit()
        with patch.dict('sys.modules', {'AppKit': appkit, 'objc': None}), \
             patch('subprocess.run', side_effect=self._mock_system):
            out = sources.sample({})

        self.assertEqual(out['bundle_id'], 'com.apple.Terminal')
        self.assertEqual(out['app_name'], 'Terminal')
        self.assertEqual(out['category'], 'build')
        self.assertFalse(out['is_game'])

    def test_sample_uses_real_pyobjc_autorelease_pool_when_installed(self):
        if importlib.util.find_spec('objc') is None:
            self.skipTest('PyObjC (objc) not installed in this interpreter')
        import objc
        appkit = self._mock_appkit()
        entered = []
        real_pool = objc.autorelease_pool

        @contextlib.contextmanager
        def spy_pool():
            entered.append(True)
            with real_pool():
                yield

        with patch.dict('sys.modules', {'AppKit': appkit}), \
             patch.object(objc, 'autorelease_pool', side_effect=spy_pool), \
             patch('subprocess.run', side_effect=self._mock_system):
            out = sources.sample({})

        self.assertEqual(entered, [True])
        self.assertEqual(out['bundle_id'], 'com.apple.Terminal')


if __name__ == '__main__':
    unittest.main()

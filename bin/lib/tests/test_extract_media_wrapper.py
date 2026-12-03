#!/usr/bin/env python3
"""Tests for bin/extract-media delegation to standalone understory."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXTRACT_MEDIA = ROOT / "bin" / "extract-media"


class ExtractMediaWrapperTests(unittest.TestCase):
    def test_delegates_to_understory_root_when_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_understory = Path(tmp) / "understory"
            scripts = fake_understory / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "extract_media.py").write_text(
                "import sys\n"
                "def main():\n"
                "    print('DELEGATED:' + ':'.join(sys.argv[1:]))\n"
                "    return 0\n",
                encoding="utf-8",
            )
            env = {**os.environ, "UNDERSTORY_ROOT": str(fake_understory)}
            proc = subprocess.run(
                [sys.executable, str(EXTRACT_MEDIA), "sample.pdf", "--output-dir", tmp],
                env=env,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(proc.stdout.strip(), f"DELEGATED:sample.pdf:--output-dir:{tmp}")

    def test_fails_cleanly_when_understory_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "UNDERSTORY_ROOT": str(Path(tmp) / "missing")}
            proc = subprocess.run(
                [sys.executable, str(EXTRACT_MEDIA), "sample.pdf"],
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("understory", proc.stderr)


if __name__ == "__main__":
    unittest.main()

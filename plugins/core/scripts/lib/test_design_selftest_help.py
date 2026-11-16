#!/usr/bin/env python3
"""Tests for design selftest.sh --help output."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SELFTEST = ROOT / "plugins" / "design" / "skills" / "design" / "scripts" / "selftest.sh"


class DesignSelftestHelpTest(unittest.TestCase):
    def test_help_prints_usage_and_skips_vendored_header(self) -> None:
        proc = subprocess.run(
            ["bash", str(SELFTEST), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("selftest.sh [--project-root DIR]", proc.stdout)
        self.assertIn("Exit:", proc.stdout)
        self.assertNotIn("VENDORED", proc.stdout)
        first_line = proc.stdout.splitlines()[0] if proc.stdout else ""
        self.assertTrue(
            first_line.startswith("# selftest.sh --"),
            f"unexpected first line: {first_line!r}",
        )


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""
test_modern_python.py —— The interpreter hop for entry scripts.
No-op on a modern Python; one exec to a candidate on an old one; never a second hop.
"""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import modern_python  # noqa: E402


class _Exec(Exception):
    pass


class ModernPythonTest(unittest.TestCase):
    def test_noop_on_a_modern_interpreter(self):
        with mock.patch.object(os, "execv") as execv:
            modern_python.ensure("/x/study_cli.py", argv=["plan"])
        execv.assert_not_called()

    def test_old_interpreter_execs_first_usable_candidate_once(self):
        target = sys.executable
        env = {k: v for k, v in os.environ.items() if k != modern_python.GUARD_ENV}
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch.object(modern_python, "MIN_VERSION", (99, 0)), \
             mock.patch.object(modern_python, "candidates", return_value=["/nope/python3", target]), \
             mock.patch.object(modern_python.sys, "executable", "/usr/bin/python3"), \
             mock.patch.object(os, "execv", side_effect=_Exec) as execv:
            with self.assertRaises(_Exec):  # a real execv never returns
                modern_python.ensure("/x/study_cli.py", argv=["plan", "--json"])
            self.assertEqual(os.environ.get(modern_python.GUARD_ENV), "1")
        execv.assert_called_once_with(target, [target, "/x/study_cli.py", "plan", "--json"])

    def test_second_hop_is_refused(self):
        with mock.patch.dict(os.environ, {modern_python.GUARD_ENV: "1"}), \
             mock.patch.object(modern_python, "MIN_VERSION", (99, 0)), \
             mock.patch.object(os, "execv") as execv:
            with self.assertRaises(SystemExit):
                modern_python.ensure("/x/study_cli.py", argv=[])
        execv.assert_not_called()

    def test_explicit_interpreter_comes_first(self):
        with mock.patch.dict(os.environ, {"FIELD_KIT_PYTHON": "/custom/python"}):
            self.assertEqual(modern_python.candidates()[0], "/custom/python")


if __name__ == "__main__":
    unittest.main()

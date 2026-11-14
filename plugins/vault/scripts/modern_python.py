"""modern_python.py —— Re-launch an entry script under Python >= 3.10.

GUI apps (Obsidian) and minimal shells put /usr/bin first, where macOS ships
Python 3.9; the srs package needs 3.10+. An entry script calls ensure() under
`if __name__ == "__main__":` before importing anything that would fail to load,
so a library import never replaces the process. This module must stay
importable on 3.9.
"""

import os
import shutil
import sys

MIN_VERSION = (3, 10)
GUARD_ENV = "FIELD_KIT_REEXEC"


def candidates():
    found = [os.environ.get("FIELD_KIT_PYTHON"), "/opt/homebrew/bin/python3", "/usr/local/bin/python3"]
    found += [shutil.which("python3.%d" % minor) for minor in range(20, 9, -1)]
    return [c for c in found if c]


def ensure(script_path, argv=None):
    if sys.version_info >= MIN_VERSION:
        return
    name = os.path.basename(script_path)
    # One hop only: if the interpreter we jumped to is old too, stop rather
    # than bounce between candidates.
    if os.environ.get(GUARD_ENV):
        sys.exit("%s needs Python >= 3.10; set FIELD_KIT_PYTHON to one" % name)
    argv = sys.argv[1:] if argv is None else list(argv)
    here = os.path.realpath(sys.executable)
    for cand in candidates():
        if os.path.isfile(cand) and os.access(cand, os.X_OK) and os.path.realpath(cand) != here:
            os.environ[GUARD_ENV] = "1"
            os.execv(cand, [cand, os.path.abspath(script_path)] + argv)
    sys.exit("%s needs Python >= 3.10; set FIELD_KIT_PYTHON to one" % name)

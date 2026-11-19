"""The core engine never imports a telemetry module except through telemetry_port.

A template vault ships CORE_SYNC_FILES alone, so a core module that reaches
pulse_store, day_evidence or another telemetry module directly breaks there.
This reads every import statement, top level and function-local, the same way
test_projection_imports does.
"""
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    import projection
except ImportError:  # the vault copy has no manifest; the source tree is what is checked
    CORE_SYNC_FILES = None
else:
    from projection import CORE_SYNC_FILES, EXPECTED_SYNC_FILES, TELEMETRY_SYNC_FILES

from test_projection_imports import imports_of

PORT = 'telemetry_port.py'


def module_file(dotted, manifest, folder=''):
    """The manifest entry a dotted import names, or None."""
    for prefix in ([f'{folder}/'] if folder else []) + ['']:
        for tail in ('.py', '/__init__.py'):
            rel = prefix + dotted.replace('.', '/') + tail
            if rel in manifest:
                return rel
    return None


def telemetry_imports(rel):
    folder = rel.rsplit('/', 1)[0] if '/' in rel else ''
    return [f'{rel}:{line} imports {dotted}' for line, dotted, _ in imports_of(rel)
            if module_file(dotted, TELEMETRY_SYNC_FILES, folder)]


# Task 2 of plan 2026-11-19-dse-3-vault-telemetry-seam routes these through
# telemetry_port; until then each fails on its own and the rest stay checked.
COUPLED_UNTIL_TASK_2 = ('study_cli.py', 'understory_cli.py', 'day_boundary.py', 'study/ledger.py')


def core_modules():
    return sorted(r for r in CORE_SYNC_FILES
                  if r.endswith('.py') and r != PORT and r not in COUPLED_UNTIL_TASK_2)


@unittest.skipIf(CORE_SYNC_FILES is None, 'projection manifest lives in field-kit')
class ManifestSplitTests(unittest.TestCase):
    def test_core_and_telemetry_partition_the_manifest(self):
        self.assertFalse(CORE_SYNC_FILES & TELEMETRY_SYNC_FILES)
        self.assertEqual(CORE_SYNC_FILES | TELEMETRY_SYNC_FILES, EXPECTED_SYNC_FILES)

    def test_a_module_only_telemetry_imports_is_telemetry(self):
        importers = {}
        for rel in sorted(EXPECTED_SYNC_FILES):
            if not rel.endswith('.py'):
                continue
            folder = rel.rsplit('/', 1)[0] if '/' in rel else ''
            for _, dotted, _ in imports_of(rel):
                target = module_file(dotted, EXPECTED_SYNC_FILES, folder)
                if target and target != rel:
                    importers.setdefault(target, set()).add(rel)
        stranded = sorted(rel for rel, users in importers.items()
                          if rel in CORE_SYNC_FILES and users <= TELEMETRY_SYNC_FILES)
        self.assertEqual(stranded, [], 'imported only by telemetry modules; move to TELEMETRY_SYNC_FILES')


@unittest.skipIf(CORE_SYNC_FILES is None, 'projection manifest lives in field-kit')
class CoreIndependenceTests(unittest.TestCase):
    def test_no_core_module_imports_telemetry(self):
        problems = [p for rel in core_modules() for p in telemetry_imports(rel)]
        self.assertEqual(problems, [])

    # Task 2 removes this mark.
    @unittest.expectedFailure
    def test_study_cli_imports_no_telemetry(self):
        self.assertEqual(telemetry_imports('study_cli.py'), [])

    # Task 2 removes this mark.
    @unittest.expectedFailure
    def test_understory_cli_imports_no_telemetry(self):
        self.assertEqual(telemetry_imports('understory_cli.py'), [])

    # Task 2 removes this mark.
    @unittest.expectedFailure
    def test_day_boundary_imports_no_telemetry(self):
        self.assertEqual(telemetry_imports('day_boundary.py'), [])

    # Task 2 removes this mark.
    @unittest.expectedFailure
    def test_study_ledger_imports_no_telemetry(self):
        self.assertEqual(telemetry_imports('study/ledger.py'), [])

    def test_a_telemetry_import_is_reported(self):
        self.assertTrue(any('pulse_store' in p for p in telemetry_imports('pulse_daemon.py')))


if __name__ == '__main__':
    unittest.main()

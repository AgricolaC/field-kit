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
    from projection import CORE_SYNC_FILES, EXPECTED_SYNC_FILES, GRE_SYNC_FILES, TELEMETRY_SYNC_FILES
    OPTIONAL_SYNC_FILES = TELEMETRY_SYNC_FILES | GRE_SYNC_FILES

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
    """Imports of an optional module (telemetry or GRE) from `rel`."""
    folder = rel.rsplit('/', 1)[0] if '/' in rel else ''
    return [f'{rel}:{line} imports {dotted}' for line, dotted, _ in imports_of(rel)
            if module_file(dotted, OPTIONAL_SYNC_FILES, folder)]


def core_modules():
    return sorted(r for r in CORE_SYNC_FILES
                  if r.endswith('.py') and r != PORT)


@unittest.skipIf(CORE_SYNC_FILES is None, 'projection manifest lives in field-kit')
class ManifestSplitTests(unittest.TestCase):
    def test_core_telemetry_and_gre_partition_the_manifest(self):
        self.assertFalse(CORE_SYNC_FILES & TELEMETRY_SYNC_FILES)
        self.assertFalse(CORE_SYNC_FILES & GRE_SYNC_FILES)
        self.assertFalse(TELEMETRY_SYNC_FILES & GRE_SYNC_FILES)
        self.assertEqual(CORE_SYNC_FILES | TELEMETRY_SYNC_FILES | GRE_SYNC_FILES, EXPECTED_SYNC_FILES)

    def test_the_gre_engine_is_not_core(self):
        self.assertEqual(sorted(r for r in CORE_SYNC_FILES if r.startswith('gre/') or r.startswith('gre_')), [])
        self.assertIn('gre_engine.py', GRE_SYNC_FILES)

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
                          if rel in CORE_SYNC_FILES and users <= OPTIONAL_SYNC_FILES)
        self.assertEqual(stranded, [], 'imported only by optional modules; move it to their set')


@unittest.skipIf(CORE_SYNC_FILES is None, 'projection manifest lives in field-kit')
class CoreIndependenceTests(unittest.TestCase):
    def test_no_core_module_imports_telemetry(self):
        problems = [p for rel in core_modules() for p in telemetry_imports(rel)]
        self.assertEqual(problems, [])

    def test_a_telemetry_import_is_reported(self):
        self.assertTrue(any('pulse_store' in p for p in telemetry_imports('pulse_daemon.py')))

    def test_a_gre_import_is_reported(self):
        self.assertTrue(any(p.endswith('imports gre.store') or 'imports gre' in p
                            for p in telemetry_imports('gre_engine.py')))


if __name__ == '__main__':
    unittest.main()

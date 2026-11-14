"""Every import in a projected module, including function-local ones, must resolve.

The isolation check in bin/sync-vault-scripts only runs `import module`, so a
lazy `from study import repair` inside a function never executes there. This
reads every import statement instead. An import must resolve to the standard
library, an installed package, or a module the projection actually ships.
An import guarded by `try: ... except ImportError` is an optional dependency and
may be uninstalled; a module from this tree is never optional.
"""
import ast
import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    from projection import EXPECTED_SYNC_FILES
except ImportError:  # the vault copy has no manifest; the source tree is what is checked
    EXPECTED_SYNC_FILES = None

# Known-dead imports that predate this check. Each needs a reason; removing the
# import or shipping the module is the fix, and the entry then goes.
KNOWN_UNRESOLVED = {
    ('agent_grill.py', 'dashboard'): '`agent_grill.py --dashboard` imports a module that exists nowhere in field-kit',
}


def exists_in_source(dotted, root=SCRIPTS):
    base = root.joinpath(*dotted.split('.'))
    return base.with_suffix('.py').is_file() or (base / '__init__.py').is_file()


def shipped(manifest, dotted, folder=''):
    parts = dotted.replace('.', '/')
    prefix = f'{folder}/' if folder else ''
    return any(f'{prefix}{parts}{tail}' in manifest for tail in ('.py', '/__init__.py'))


def imports_of(rel):
    """(line, dotted module, optional?) for every import statement, relative ones resolved."""
    tree = ast.parse((SCRIPTS / rel).read_text(encoding='utf-8'), filename=rel)
    package = rel.rsplit('/', 1)[0].replace('/', '.') if '/' in rel else ''
    optional = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try) and any(
                h.type is None or 'ImportError' in ast.dump(h.type) or 'ModuleNotFoundError' in ast.dump(h.type)
                for h in node.handlers):
            optional.update(id(child) for stmt in node.body for child in ast.walk(stmt))
    found = []
    for node in ast.walk(tree):
        soft = id(node) in optional
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name, soft) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                anchor = package.split('.') if package else []
                anchor = anchor[:len(anchor) - (node.level - 1)]
                module = '.'.join(anchor + ([node.module] if node.module else []))
            else:
                module = node.module or ''
            found.append((node.lineno, module, soft))
            # `from pkg import name` imports pkg.name when that is a module, not an attribute.
            found.extend((node.lineno, f'{module}.{alias.name}', soft) for alias in node.names
                         if module and exists_in_source(f'{module}.{alias.name}'))
    return found


def unresolved(rel, manifest):
    folder = rel.rsplit('/', 1)[0] if '/' in rel else ''
    problems = []
    for line, dotted, soft in imports_of(rel):
        top = dotted.split('.')[0]
        if not top or top in sys.stdlib_module_names or (rel, dotted) in KNOWN_UNRESOLVED:
            continue
        # A bare import resolves from the scripts root or from the importing file's own folder
        # (srs/db.py puts its folder on sys.path).
        here = SCRIPTS / folder if folder else SCRIPTS
        if exists_in_source(dotted) or exists_in_source(dotted, here):
            if not (shipped(manifest, dotted) or shipped(manifest, dotted, folder)):
                problems.append(f'{rel}:{line} imports {dotted}, which is in field-kit but not in projection.py')
            continue
        if not soft and importlib.util.find_spec(top) is None:
            problems.append(f'{rel}:{line} imports {dotted}, which is neither shipped nor installed')
    return problems


@unittest.skipIf(EXPECTED_SYNC_FILES is None, 'projection manifest lives in field-kit')
class ProjectedImportTests(unittest.TestCase):
    def test_every_import_in_a_projected_module_resolves(self):
        problems = [p for rel in sorted(EXPECTED_SYNC_FILES) if rel.endswith('.py')
                    for p in unresolved(rel, EXPECTED_SYNC_FILES)]
        self.assertEqual(problems, [])

    def test_known_unresolved_entries_are_still_real(self):
        for (rel, dotted), reason in KNOWN_UNRESOLVED.items():
            self.assertIn(dotted, [m for _, m, _ in imports_of(rel)], f'stale exception: {reason}')

    def test_a_function_local_import_of_an_unshipped_module_is_reported(self):
        manifest = set(EXPECTED_SYNC_FILES) - {'study/repair.py'}
        problems = unresolved('study_cli.py', manifest)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn('study.repair', problems[0])

    def test_an_uninstalled_required_package_is_reported(self):
        manifest = set(EXPECTED_SYNC_FILES)
        original = imports_of

        def fake(rel):
            return [(1, 'definitely_not_installed_pkg', False), (2, 'definitely_not_installed_opt', True)]
        globals()['imports_of'] = fake
        try:
            problems = unresolved('lint.py', manifest)
        finally:
            globals()['imports_of'] = original
        self.assertEqual(len(problems), 1)
        self.assertIn('definitely_not_installed_pkg', problems[0])


if __name__ == '__main__':
    unittest.main()

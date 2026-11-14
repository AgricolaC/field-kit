#!/usr/bin/env python3
"""A name that is loaded somewhere in a module but bound nowhere in it is a
NameError waiting for the branch that reaches it. Deleting a function and
missing one of its callers in the same file is how this happens."""
import ast
import builtins
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

IMPLICIT = {"__file__", "__name__", "__doc__", "__spec__", "__builtins__", "__package__"}


def bound_names(tree: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Import):
            names.update(a.asname or a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            names.add(node.name)
    return names


def unbound_loads(source: str) -> set[str]:
    tree = ast.parse(source)
    bound = bound_names(tree) | set(dir(builtins)) | IMPLICIT
    return {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in bound
    }


class TestUnboundNames(unittest.TestCase):
    def test_every_module_binds_every_name_it_loads(self):
        offenders = {}
        for path in sorted(SCRIPTS_DIR.rglob("*.py")):
            if "tests" in path.relative_to(SCRIPTS_DIR).parts or "__pycache__" in path.parts:
                continue
            missing = unbound_loads(path.read_text(encoding="utf-8"))
            if missing:
                offenders[str(path.relative_to(SCRIPTS_DIR))] = sorted(missing)
        self.assertEqual(offenders, {})


if __name__ == "__main__":
    unittest.main()

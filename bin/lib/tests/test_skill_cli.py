#!/usr/bin/env python3
"""Unit and fixture tests for bin/lib/skill_cli.py and bin/check-skill-cli."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bin.lib.skill_cli import (
    Command,
    Finding,
    ParserSpec,
    check,
    check_skill,
    doc_commands,
    parser_spec,
)


def _write_skill(
    root: Path,
    name: str,
    skill_md: str,
    scripts: dict[str, str] | None = None,
    references: dict[str, str] | None = None,
) -> Path:
    skill_dir = root / "plugins" / "demo" / "skills" / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    if scripts:
        scripts_dir = skill_dir / "scripts"
        scripts_dir.mkdir(exist_ok=True)
        for rel, content in scripts.items():
            target = scripts_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    if references:
        refs_dir = skill_dir / "references"
        refs_dir.mkdir(exist_ok=True)
        for rel, content in references.items():
            target = refs_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    return skill_dir


SIMPLE_SCRIPT = '''#!/usr/bin/env python3
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", help="Diagram prompt")
    parser.add_argument("-o", "--output", required=True, help="Output file")
    parser.add_argument("--iterations", type=int, default=2)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.parse_args()
'''


class TestDocCommands(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_extracts_code_spans_and_fenced_blocks(self) -> None:
        md = self.tmp / "SKILL.md"
        md.write_text(
            "# Demo\n\n"
            "Inline: `python3 scripts/run.py \"...\" -o <file>`.\n\n"
            "```bash\n"
            "# python3 scripts/ignored_comment.py\n"
            "python scripts/run.py \\\n"
            "  \"$VAR\" \\\n"
            "  --output out.png | tee log.txt\n"
            "```\n",
            encoding="utf-8",
        )
        cmds = doc_commands(md)
        self.assertEqual(len(cmds), 2)
        self.assertEqual(cmds[0], Command(md, 3, "scripts/run.py", ["...", "-o", "<file>"]))
        self.assertEqual(cmds[1], Command(md, 7, "scripts/run.py", ["$VAR", "--output", "out.png"]))

    def test_skips_env_var_and_understory_runtime_paths(self) -> None:
        md = self.tmp / "SKILL.md"
        md.write_text(
            "```bash\n"
            "python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py\" index --vault .\n"
            "python3 .understory/scripts/study_cli.py review --json\n"
            "```\n",
            encoding="utf-8",
        )
        self.assertEqual(doc_commands(md), [])


class TestParserSpec(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_parses_options_required_positionals_and_nargs(self) -> None:
        py = self.tmp / "tool.py"
        py.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('src')\n"
            "p.add_argument('extras', nargs='*')\n"
            "p.add_argument('-o', '--output', required=True)\n"
            "p.add_argument('--pair', nargs=2)\n"
            "p.add_argument('--flag', action='store_true')\n"
            "p.parse_args()\n",
            encoding="utf-8",
        )
        spec = parser_spec(py)
        self.assertIsInstance(spec, ParserSpec)
        assert spec is not None
        self.assertEqual([pos.name for pos in spec.positionals], ["src", "extras"])
        self.assertEqual(spec.positionals[0].min_args, 1)
        self.assertEqual(spec.positionals[1].min_args, 0)
        self.assertIsNone(spec.positionals[1].max_args)
        flag_map = spec.option_map()
        self.assertTrue(flag_map["-o"].required)
        self.assertTrue(flag_map["--output"].required)
        self.assertEqual(flag_map["--pair"].min_args, 2)
        self.assertEqual(flag_map["--flag"].max_args, 0)

    def test_returns_none_for_subparsers_parse_known_and_computed_names(self) -> None:
        sub = self.tmp / "sub.py"
        sub.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "sp = p.add_subparsers()\n"
            "a = sp.add_parser('go')\n"
            "a.add_argument('--x')\n",
            encoding="utf-8",
        )
        self.assertIsNone(parser_spec(sub))

        known = self.tmp / "known.py"
        known.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--x')\n"
            "p.parse_known_args()\n",
            encoding="utf-8",
        )
        self.assertIsNone(parser_spec(known))

        computed = self.tmp / "computed.py"
        computed.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "name = 'foo'\n"
            "p.add_argument(f'--{name}')\n",
            encoding="utf-8",
        )
        self.assertIsNone(parser_spec(computed))


class TestCheckFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_unknown_flag_against_positional_prompt(self) -> None:
        skill = _write_skill(
            self.tmp,
            "schematics",
            "Run `python3 scripts/gen.py --prompt \"...\" -o out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        errors = [f for f in findings if f.kind == "error"]
        self.assertTrue(any("--prompt" in f.message for f in errors), findings)
        self.assertTrue(any("prompt" in f.message for f in errors), findings)

    def test_missing_required_output_flag(self) -> None:
        skill = _write_skill(
            self.tmp,
            "missing-opt",
            "Run `python3 scripts/gen.py \"cell pathway\"`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "error")
        self.assertIn("-o", findings[0].message)

    def test_missing_positional(self) -> None:
        skill = _write_skill(
            self.tmp,
            "missing-pos",
            "Run `python3 scripts/gen.py -o out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "error")
        self.assertIn("prompt", findings[0].message)

    def test_clean_command_with_placeholders(self) -> None:
        skill = _write_skill(
            self.tmp,
            "clean",
            "Run `python3 scripts/gen.py \"...\" -o <file> --iterations 2 -v`.\n"
            "Also `python3 scripts/gen.py $VAR --output out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        self.assertEqual(check_skill(skill), [])

    def test_subparser_script_reported_unparsed(self) -> None:
        sub_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "sp = p.add_subparsers(dest='cmd', required=True)\n"
            "sp.add_parser('run')\n"
        )
        skill = _write_skill(
            self.tmp,
            "subparser-skill",
            "Run `python3 scripts/sub.py run`.\n",
            {"sub.py": sub_script},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "unparsed")

    def test_unresolved_script_path_is_error(self) -> None:
        skill = _write_skill(
            self.tmp,
            "broken-path",
            "Run `python3 skills/broken-path/scripts/gen.py \"hi\" -o out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "error")
        self.assertIn("skills/broken-path/scripts/gen.py", findings[0].script_rel)


class TestCheckSkillCliExecutable(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cli_exits_zero_on_unparsed_and_one_on_error(self) -> None:
        sub_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_subparsers(dest='cmd')\n"
        )
        ok_skill = _write_skill(
            self.tmp,
            "ok-sub",
            "Run `python3 scripts/sub.py go`.\n",
            {"sub.py": sub_script},
        )
        res_ok = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "check-skill-cli"), str(ok_skill)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
        self.assertIn("unparsed", res_ok.stdout)

        bad_skill = _write_skill(
            self.tmp,
            "bad-flag",
            "Run `python3 scripts/gen.py \"hi\" -o out.png --bogus`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        res_bad = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "check-skill-cli"), str(bad_skill)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bad.returncode, 1)
        self.assertIn(": error", res_bad.stdout)
        self.assertIn("--bogus", res_bad.stdout)

    def test_mutex_group_opt_equals_stdin_and_references(self) -> None:
        mutex_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "g = p.add_mutually_exclusive_group(required=True)\n"
            "g.add_argument('--config')\n"
            "g.add_argument('--example', action='store_true')\n"
            "p.add_argument('src', nargs='?')\n"
        )
        skill = _write_skill(
            self.tmp,
            "mutex-skill",
            "Clean: `python3 scripts/m.py --config=a.json -`.\n",
            {"m.py": mutex_script},
            references={"guide.md": "Missing group: `python3 scripts/m.py`.\n"},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].file.name, "guide.md")
        self.assertEqual(findings[0].kind, "error")
        self.assertIn("--config", findings[0].message)


if __name__ == "__main__":
    unittest.main()

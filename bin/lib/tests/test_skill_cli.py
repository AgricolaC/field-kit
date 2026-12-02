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
    *,
    plugin: str = "demo",
    extra_files: dict[str, str] | None = None,
) -> Path:
    skill_dir = root / "plugins" / plugin / "skills" / name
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
    if extra_files:
        for rel, content in extra_files.items():
            target = skill_dir / rel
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

    def test_extracts_code_spans_fenced_blocks_and_backslash_continuations(self) -> None:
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

    def test_extracts_env_var_and_understory_paths_without_skipping(self) -> None:
        md = self.tmp / "SKILL.md"
        md.write_text(
            "```bash\n"
            "python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py\" index --vault .\n"
            "python3 $CLAUDE_PLUGIN_ROOT/scripts/vault_cli.py lint --vault .\n"
            "python3 .understory/scripts/study_cli.py review --json\n"
            "python3 \"$CUSTOM_ROOT/scripts/other.py\" --flag\n"
            "```\n",
            encoding="utf-8",
        )
        cmds = doc_commands(md)
        self.assertEqual(len(cmds), 4)
        self.assertEqual(cmds[0].script_rel, "${CLAUDE_PLUGIN_ROOT}/scripts/vault_cli.py")
        self.assertEqual(cmds[1].script_rel, "$CLAUDE_PLUGIN_ROOT/scripts/vault_cli.py")
        self.assertEqual(cmds[2].script_rel, ".understory/scripts/study_cli.py")
        self.assertEqual(cmds[3].script_rel, "$CUSTOM_ROOT/scripts/other.py")

    def test_matches_interpreter_flags_and_reports_unclosed_quotes(self) -> None:
        md = self.tmp / "SKILL.md"
        md.write_text(
            "```bash\n"
            "python -W default scripts/run.py \"ok\" -o out.png\n"
            "python3 -u -X utf8 scripts/run.py \"ok\" -o out.png\n"
            "python3 -m unittest discover -s scripts/tests\n"
            "python scripts/run.py \"unclosed quote\n"
            "```\n",
            encoding="utf-8",
        )
        cmds = doc_commands(md)
        self.assertEqual(len(cmds), 3)
        self.assertEqual(cmds[0], Command(md, 2, "scripts/run.py", ["ok", "-o", "out.png"]))
        self.assertEqual(cmds[1], Command(md, 3, "scripts/run.py", ["ok", "-o", "out.png"]))
        self.assertEqual(cmds[2].line, 5)
        self.assertEqual(cmds[2].script_rel, "scripts/run.py")
        self.assertEqual(cmds[2].tokenize_error, "could not tokenize")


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
            "p.add_argument('--tag', action='append_const', const='x')\n"
            "p.add_argument('--color', action=argparse.BooleanOptionalAction)\n"
            "p.parse_args()\n",
            encoding="utf-8",
        )
        spec = parser_spec(py)
        self.assertIsInstance(spec, ParserSpec)
        assert spec is not None
        self.assertTrue(spec.has_cli)
        self.assertEqual([pos.name for pos in spec.positionals], ["src", "extras"])
        self.assertEqual(spec.positionals[0].min_args, 1)
        self.assertEqual(spec.positionals[1].min_args, 0)
        self.assertIsNone(spec.positionals[1].max_args)
        flag_map = spec.option_map()
        self.assertTrue(flag_map["-o"].required)
        self.assertTrue(flag_map["--output"].required)
        self.assertEqual(flag_map["--pair"].min_args, 2)
        self.assertEqual(flag_map["--flag"].max_args, 0)
        self.assertEqual(flag_map["--tag"].max_args, 0)
        self.assertEqual(flag_map["--color"].max_args, 0)
        self.assertEqual(flag_map["--no-color"].max_args, 0)

    def test_returns_none_for_subparsers_parse_known_computed_getopt_click_argv_and_helper(self) -> None:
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

        getopt_py = self.tmp / "use_getopt.py"
        getopt_py.write_text("import getopt, sys\ngetopt.getopt(sys.argv[1:], 'o:')\n", encoding="utf-8")
        self.assertIsNone(parser_spec(getopt_py))

        click_py = self.tmp / "use_click.py"
        click_py.write_text("import click\n@click.command()\ndef cli(): pass\n", encoding="utf-8")
        self.assertIsNone(parser_spec(click_py))

        from_sys_argv = self.tmp / "use_argv.py"
        from_sys_argv.write_text("from sys import argv\nprint(argv[1:])\n", encoding="utf-8")
        self.assertIsNone(parser_spec(from_sys_argv))

        helper_py = self.tmp / "use_helper.py"
        helper_py.write_text(
            "from _cli import build_parser\n"
            "def main():\n"
            "    args = build_parser().parse_args()\n"
            "if __name__ == '__main__':\n"
            "    main()\n",
            encoding="utf-8",
        )
        self.assertIsNone(parser_spec(helper_py))

        helper_args_py = self.tmp / "use_helper_args.py"
        helper_args_py.write_text(
            "import argparse\n"
            "from _cli import add_common_args\n"
            "def main():\n"
            "    p = argparse.ArgumentParser()\n"
            "    add_common_args(p)\n"
            "    p.parse_args()\n",
            encoding="utf-8",
        )
        self.assertIsNone(parser_spec(helper_args_py))

    def test_script_with_no_cli_marked_has_cli_false(self) -> None:
        lib_py = self.tmp / "helper.py"
        lib_py.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        spec = parser_spec(lib_py)
        self.assertIsNotNone(spec)
        assert spec is not None
        self.assertFalse(spec.has_cli)


class TestCheckFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_unknown_flag_against_positional_prompt_without_spurious_extra_positional(self) -> None:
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
        self.assertFalse(any("unexpected positional" in f.message for f in errors), findings)

    def test_unknown_flag_value_not_reported_as_unexpected_positional(self) -> None:
        no_pos_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--output', required=True)\n"
        )
        skill = _write_skill(
            self.tmp,
            "no-pos",
            "Run `python3 scripts/t.py --journal nature`.\n",
            {"t.py": no_pos_script},
        )
        findings = check_skill(skill)
        msgs = [f.message for f in findings]
        self.assertEqual(len(findings), 2, findings)
        self.assertIn("unknown option --journal", msgs)
        self.assertIn("missing required option --output", msgs)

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

    def test_clean_command_with_placeholders_bundle_and_help(self) -> None:
        skill = _write_skill(
            self.tmp,
            "clean",
            "Run `python3 scripts/gen.py \"...\" -o <file> --iterations 2 -v`.\n"
            "Bundle: `python3 scripts/gen.py $VAR -vo out.png`.\n"
            "Help: `python3 scripts/gen.py --help`.\n"
            "Help middle: `python3 scripts/gen.py -h --iterations 1`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        self.assertEqual(check_skill(skill), [])

    def test_boolean_optional_action_and_append_const(self) -> None:
        py = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--cache', action=argparse.BooleanOptionalAction)\n"
            "p.add_argument('--tag', action='append_const', const='a')\n"
            "p.add_argument('src')\n"
        )
        skill = _write_skill(
            self.tmp,
            "bool-opt",
            "Run `python3 scripts/b.py --no-cache --tag input.txt`.\n"
            "Run `python3 scripts/b.py --cache input.txt`.\n",
            {"b.py": py},
        )
        self.assertEqual(check_skill(skill), [])

    def test_long_option_abbreviation_is_warning(self) -> None:
        skill = _write_skill(
            self.tmp,
            "abbrev",
            "Run `python3 scripts/gen.py \"prompt\" --out out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "warning")
        self.assertEqual(findings[0].message, "abbreviation of --output")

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

    def test_sibling_plugin_root_and_repo_root_paths_resolve_and_check_args(self) -> None:
        other_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--target', required=True)\n"
        )
        _write_skill(self.tmp, "other", "# Other\n", {"x.py": other_script}, plugin="demo")
        skill = _write_skill(
            self.tmp,
            "caller",
            "Sibling ok: `python3 ../other/scripts/x.py --target a`.\n"
            "Sibling bad: `python3 ../other/scripts/x.py --bogus a`.\n"
            "Plugin root ok: `python3 skills/other/scripts/x.py --target b`.\n"
            "Repo root ok: `python3 plugins/demo/skills/other/scripts/x.py --target c`.\n",
            plugin="demo",
        )
        findings = check_skill(skill)
        errors = [f for f in findings if f.kind == "error"]
        self.assertEqual(len(errors), 2, findings)
        self.assertTrue(any("--bogus" in f.message for f in errors), errors)
        self.assertTrue(any("--target" in f.message for f in errors), errors)

    def test_fk_run_commands_resolve_and_check_args(self) -> None:
        other_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--target', required=True)\n"
        )
        _write_skill(self.tmp, "other", "# Other\n", {"x.py": other_script}, plugin="demo")
        skill = _write_skill(
            self.tmp,
            "caller",
            "Good: `fk-run demo skills/other/scripts/x.py --target a`.\n"
            "Bad flag: `fk-run demo skills/other/scripts/x.py --bogus a`.\n"
            "Missing script: `fk-run demo skills/other/scripts/nope.py --target a`.\n",
            plugin="demo",
        )
        findings = check_skill(skill, require_plugin_root=True)
        errors = [f for f in findings if f.kind == "error"]
        self.assertEqual(len(errors), 3, findings)
        self.assertTrue(any("--bogus" in f.message for f in errors), errors)
        self.assertTrue(any("--target" in f.message for f in errors), errors)
        self.assertTrue(any("nope.py" in f.message for f in errors), errors)

    def test_relative_script_paths_must_use_plugin_root(self) -> None:
        other_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--target', required=True)\n"
        )
        _write_skill(self.tmp, "other", "# Other\n", {"x.py": other_script}, plugin="demo")
        skill = _write_skill(
            self.tmp,
            "caller",
            "Local: `python3 scripts/x.py --target a`.\n"
            "Sibling: `python3 ../other/scripts/x.py --target a`.\n"
            "Repo root: `python3 plugins/demo/skills/other/scripts/x.py --target c`.\n"
            "Claude-only: `python3 \"${CLAUDE_PLUGIN_ROOT}/skills/other/scripts/x.py\" --target d`.\n"
            "Portable: `fk-run demo skills/other/scripts/x.py --target e`.\n"
            "Vault runtime: `python3 .understory/scripts/x.py`.\n",
            {"x.py": other_script},
            plugin="demo",
        )
        findings = check_skill(skill, require_plugin_root=True)
        portability = [f for f in findings if "fk-run demo" in f.message and f.kind == "error"]
        self.assertEqual([f.line for f in portability], [1, 2, 3, 4], findings)
        self.assertIn("fk-run demo skills/caller/scripts/x.py", portability[0].message)
        self.assertIn("fk-run demo skills/other/scripts/x.py", portability[1].message)
        self.assertIn("fk-run demo skills/other/scripts/x.py", portability[3].message)
        self.assertEqual(len([f for f in check_skill(skill) if "fk-run demo" in f.message]), 0)

    def test_unresolved_script_path_lists_tried_bases(self) -> None:
        skill = _write_skill(
            self.tmp,
            "broken-path",
            "Run `python3 skills/nonexistent/scripts/gen.py \"hi\" -o out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "error")
        self.assertIn("skill directory", findings[0].message)
        self.assertIn("plugin root", findings[0].message)
        self.assertIn("repo root", findings[0].message)

    def test_claude_plugin_root_understory_and_other_vars(self) -> None:
        plugin_script = self.tmp / "plugins" / "vault" / "scripts" / "tool.py"
        plugin_script.parent.mkdir(parents=True, exist_ok=True)
        plugin_script.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--vault', required=True)\n",
            encoding="utf-8",
        )
        horizon_script = self.tmp / "plugins" / "vault" / "scripts" / "horizon.py"
        horizon_script.write_text(
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--days', type=int)\n",
            encoding="utf-8",
        )
        skill = _write_skill(
            self.tmp,
            "vault-skill",
            "Ok plugin root: `python3 \"${CLAUDE_PLUGIN_ROOT}/scripts/tool.py\" --vault .`.\n"
            "Bad plugin root: `python3 $CLAUDE_PLUGIN_ROOT/scripts/tool.py --bogus`.\n"
            "Ok understory: `python3 .understory/scripts/horizon.py --days 7`.\n"
            "Bad understory: `python3 .understory/scripts/horizon.py --nope`.\n"
            "Other var: `python3 \"$CUSTOM_DIR/scripts/x.py\" --foo`.\n",
            plugin="vault",
        )
        findings = check_skill(skill)
        errors = [f for f in findings if f.kind == "error"]
        unparsed = [f for f in findings if f.kind == "unparsed"]
        self.assertEqual(len(unparsed), 1, findings)
        self.assertIn("CUSTOM_DIR", unparsed[0].message)
        self.assertTrue(any("--bogus" in f.message for f in errors), errors)
        self.assertTrue(any("--vault" in f.message for f in errors), errors)
        self.assertTrue(any("--nope" in f.message for f in errors), errors)

    def test_script_with_no_cli_is_distinct_error(self) -> None:
        skill = _write_skill(
            self.tmp,
            "no-cli",
            "Run `python3 scripts/lib.py`.\n",
            {"lib.py": "VALUE = 42\n"},
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "error")
        self.assertEqual(findings[0].message, "script has no CLI")

    def test_scans_assets_and_playbooks_and_reports_unclosed_quote_as_unparsed(self) -> None:
        skill = _write_skill(
            self.tmp,
            "extra-dirs",
            "# Ok\n",
            {"gen.py": SIMPLE_SCRIPT},
            extra_files={
                "assets/checklist.md": "Run `python3 scripts/gen.py \"ok\"`.\n",
                "playbooks/run.md": "```bash\npython3 scripts/gen.py \"unclosed\n```\n",
            },
        )
        findings = check_skill(skill)
        self.assertEqual(len(findings), 2, findings)
        by_file = {f.file.name: f for f in findings}
        self.assertEqual(by_file["checklist.md"].kind, "error")
        self.assertIn("-o", by_file["checklist.md"].message)
        self.assertEqual(by_file["run.md"].kind, "unparsed")
        self.assertEqual(by_file["run.md"].message, "could not tokenize")


class TestCheckSkillCliExecutable(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cli_exits_zero_on_unparsed_and_warning_and_one_on_error(self) -> None:
        sub_script = (
            "import argparse\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_subparsers(dest='cmd')\n"
        )
        ok_skill = _write_skill(
            self.tmp,
            "ok-sub",
            "Run `fk-run demo skills/ok-sub/scripts/sub.py go`.\n"
            "Run `fk-run demo skills/ok-sub/scripts/gen.py \"hi\" --out out.png`.\n",
            {"sub.py": sub_script, "gen.py": SIMPLE_SCRIPT},
        )
        res_ok = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "check-skill-cli"), str(ok_skill)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
        self.assertIn("unparsed", res_ok.stdout)
        self.assertIn("warning: abbreviation of --output", res_ok.stdout)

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

    def test_default_scan_skips_shelf(self) -> None:
        _write_skill(
            self.tmp,
            "quarantined",
            "Run `python3 scripts/missing.py --bogus`.\n",
            plugin="shelf",
        )
        _write_skill(
            self.tmp,
            "active",
            "Run `fk-run core skills/active/scripts/gen.py \"hi\" -o out.png`.\n",
            {"gen.py": SIMPLE_SCRIPT},
            plugin="core",
        )
        res = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "check-skill-cli"), str(self.tmp / "plugins")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.strip(), "")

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

    def test_catches_non_py_relative_invocations_and_validates_fk_run_bin(self) -> None:
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        (bin_dir / "lint-tool").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
        skill = _write_skill(
            self.tmp,
            "poly",
            (
                "```bash\n"
                "plugins/core/skills/poly/scripts/run-it --flag\n"
                "node plugins/core/skills/poly/scripts/measure.mjs https://example.com\n"
                "bin/lint-tool path/to/file.md\n"
                "fk-run bin lint-tool path/to/file.md\n"
                "fk-run bin nonexistent-tool\n"
                "```\n"
                "Inline: `scripts/helper.sh arg1` and prose mention `scripts/helper.sh`.\n"
            ),
            {
                "run-it": "#!/bin/sh\necho ok\n",
                "measure.mjs": "console.log('ok');\n",
                "helper.sh": "#!/bin/sh\necho ok\n",
            },
            plugin="core",
        )
        findings = check_skill(skill, require_plugin_root=True)
        errors = [f for f in findings if f.kind == "error"]
        msgs = [f.message for f in errors]
        self.assertEqual(len(errors), 5, msgs)
        self.assertTrue(any("fk-run core skills/poly/scripts/run-it" in m for m in msgs), msgs)
        self.assertTrue(any("fk-run core skills/poly/scripts/measure.mjs" in m for m in msgs), msgs)
        self.assertTrue(any("fk-run bin lint-tool" in m for m in msgs), msgs)
        self.assertTrue(any("fk-run core skills/poly/scripts/helper.sh" in m for m in msgs), msgs)
        self.assertTrue(any("nonexistent-tool" in m for m in msgs), msgs)


if __name__ == "__main__":
    unittest.main()

"""Tests for plugin_review usage layer: Claude Skill, Claude Read, and Antigravity transcripts."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

PLUGINS = Path(__file__).parents[3]
sys.path.insert(0, str(PLUGINS / "meta" / "skills" / "plugin-review" / "scripts"))
import plugin_review as pr  # noqa: E402


def _claude_tool_use_line(name: str, tool_input: dict, ts: str = "2026-11-10T10:00:00Z") -> str:
    return json.dumps({
        "timestamp": ts,
        "message": {
            "content": [
                {"type": "tool_use", "name": name, "input": tool_input},
            ]
        },
    })


def _ag_tool_calls_line(tool_calls: list, ts: str = "2026-11-10T11:00:00Z") -> str:
    return json.dumps({
        "created_at": ts,
        "type": "PLANNER_RESPONSE",
        "tool_calls": tool_calls,
    })


class PluginReviewUsageTest(unittest.TestCase):
    def test_claude_skill_and_read_layouts_and_antigravity_doubly_encoded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            projects_dir = root / "claude_projects" / "proj-a"
            projects_dir.mkdir(parents=True)

            claude_session = projects_dir / "session-1.jsonl"
            claude_session.write_text(
                "\n".join([
                    # 1. Claude Skill call
                    _claude_tool_use_line("Skill", {"skill": "core:flow"}, "2026-11-10T10:00:00Z"),
                    # 2. Claude Read of SKILL.md in repo / worktree path
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/field-kit/.worktrees/chore/x/plugins/core/skills/flow/SKILL.md"},
                        "2026-11-10T10:01:00Z",
                    ),
                    # 3. Claude Read of SKILL.md in installed plugin cache path (must be research:paper-lookup, not 1.0.0:paper-lookup)
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/.claude/plugins/cache/field-kit/research/1.0.0/skills/paper-lookup/SKILL.md"},
                        "2026-11-10T10:02:00Z",
                    ),
                    # 4. Non-skill Read (must not count)
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/field-kit/plugins/core/skills/flow/references/routing.md"},
                        "2026-11-10T10:03:00Z",
                    ),
                    # 5. SKILL.md path fitting neither repo nor cache layout (must not count)
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/tmp/random/skills/unrelated/SKILL.md"},
                        "2026-11-10T10:04:00Z",
                    ),
                ]) + "\n",
                encoding="utf-8",
            )

            # Antigravity transcript with doubly JSON-encoded args
            ag_log = root / "ag" / "brain" / "conv-1" / ".system_generated" / "logs" / "transcript.jsonl"
            ag_log.parent.mkdir(parents=True)
            ag_log.write_text(
                "\n".join([
                    _ag_tool_calls_line([
                        {
                            "name": "view_file",
                            "args": {
                                "AbsolutePath": json.dumps("/Users/dev/field-kit/plugins/core/skills/flow/SKILL.md"),
                                "toolAction": json.dumps("Reading flow skill"),
                            },
                        },
                        {
                            "name": "run_command",
                            "args": {
                                "CommandLine": json.dumps("sed -n '1,20p' /Users/dev/field-kit/plugins/craft/skills/tdd/SKILL.md"),
                            },
                        },
                        # Non-matching layout in Antigravity should not count
                        {
                            "name": "view_file",
                            "args": {
                                "AbsolutePath": json.dumps("/tmp/other/skills/nope/SKILL.md"),
                            },
                        },
                    ], "2026-11-10T12:00:00Z"),
                ]) + "\n",
                encoding="utf-8",
            )

            usage = pr.collect_skill_usage(
                root / "claude_projects",
                window_days=None,
                antigravity_transcripts=[ag_log],
            )

            self.assertIn("core:flow", usage)
            self.assertEqual(usage["core:flow"]["skill_tool"], 1)
            self.assertEqual(usage["core:flow"]["path_read"], 1)
            self.assertEqual(usage["core:flow"]["antigravity"], 1)
            self.assertEqual(usage["core:flow"]["sessions"], 2)
            self.assertNotIn("count", usage["core:flow"])

            self.assertIn("research:paper-lookup", usage)
            self.assertNotIn("1.0.0:paper-lookup", usage)
            self.assertEqual(usage["research:paper-lookup"]["skill_tool"], 0)
            self.assertEqual(usage["research:paper-lookup"]["path_read"], 1)
            self.assertEqual(usage["research:paper-lookup"]["antigravity"], 0)

            self.assertIn("craft:tdd", usage)
            self.assertEqual(usage["craft:tdd"]["antigravity"], 1)
            self.assertEqual(usage["craft:tdd"]["skill_tool"], 0)
            self.assertEqual(usage["craft:tdd"]["path_read"], 0)

            self.assertNotIn("random:unrelated", usage)
            self.assertNotIn("other:nope", usage)

    def test_layer_usage_and_render_split_by_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo_root = root / "repo"
            (repo_root / "plugins" / "core" / "skills" / "flow").mkdir(parents=True)
            (repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md").write_text("---\nname: flow\n---\n")

            projects_dir = root / "claude_projects" / "p"
            projects_dir.mkdir(parents=True)
            (projects_dir / "s1.jsonl").write_text(
                _claude_tool_use_line("Skill", {"skill": "core:flow"}) + "\n"
                + _claude_tool_use_line("Read", {"file_path": str(repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md")}) + "\n",
                encoding="utf-8",
            )

            ag_log = root / "ag.jsonl"
            ag_log.write_text(
                _ag_tool_calls_line([
                    {"name": "client_view_file", "args": {"absolute_path": json.dumps(str(repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md"))}},
                ]) + "\n",
                encoding="utf-8",
            )

            report = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(repo_root, report, projects_dir.parent, None, antigravity_transcripts=[ag_log])

            by_skill = report.facts["usage"]["by_skill"]
            self.assertEqual(by_skill["core:flow"]["skill_tool"], 1)
            self.assertEqual(by_skill["core:flow"]["path_read"], 1)
            self.assertEqual(by_skill["core:flow"]["antigravity"], 1)
            self.assertNotIn("count", by_skill["core:flow"])

            rendered = pr.render(report)
            self.assertIn("skill_tool", rendered)
            self.assertIn("path_read", rendered)
            self.assertIn("antigravity", rendered)

    def test_default_antigravity_transcript_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            t3_log = (
                home / ".t3" / "userdata" / "providers" / "antigravity" / "abc123"
                / "antigravity-acp" / "brain" / "conv-1" / ".system_generated" / "logs" / "transcript.jsonl"
            )
            gem_log = (
                home / ".gemini" / "antigravity-cli" / "brain" / "conv-2" / ".system_generated" / "logs" / "transcript.jsonl"
            )
            for p in (t3_log, gem_log):
                p.parent.mkdir(parents=True)
                p.write_text("", encoding="utf-8")

            found = pr.default_antigravity_transcripts(home)
            self.assertEqual(sorted(found), sorted([t3_log, gem_log]))

    def test_installed_gemini_and_agents_paths_resolve_unique_repo_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo_root = root / "repo"
            for plugin, skill in [
                ("core", "flow"),
                ("craft", "tdd"),
                ("core", "shared"),
                ("vault", "shared"),
            ]:
                d = repo_root / "plugins" / plugin / "skills" / skill
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")

            projects_dir = root / "claude_projects" / "p"
            projects_dir.mkdir(parents=True)
            (projects_dir / "s1.jsonl").write_text(
                "\n".join([
                    # Unique bare name in .agents/skills -> counts under path_read as core:flow
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/vault/.agents/skills/flow/SKILL.md"},
                    ),
                    # Ambiguous bare name (core:shared and vault:shared) -> not counted
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/vault/.agents/skills/shared/SKILL.md"},
                    ),
                    # Builtin path matching unique repo skill -> not counted
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/.gemini/antigravity/builtin/skills/flow/SKILL.md"},
                    ),
                ]) + "\n",
                encoding="utf-8",
            )

            ag_log = root / "ag.jsonl"
            ag_log.write_text(
                "\n".join([
                    _ag_tool_calls_line([
                        # Unique bare name in .gemini/skills -> counts under antigravity as core:flow
                        {
                            "name": "view_file",
                            "args": {"AbsolutePath": json.dumps("/Users/dev/vault/.gemini/skills/flow/SKILL.md")},
                        },
                        # Unique bare name via run_command -> counts under antigravity as craft:tdd
                        {
                            "name": "run_command",
                            "args": {"CommandLine": json.dumps('cat ".gemini/skills/tdd/SKILL.md"')},
                        },
                        # Ambiguous bare name -> not counted
                        {
                            "name": "view_file",
                            "args": {"AbsolutePath": json.dumps("/Users/dev/vault/.gemini/skills/shared/SKILL.md")},
                        },
                        # Unknown bare name -> not counted
                        {
                            "name": "view_file",
                            "args": {"AbsolutePath": json.dumps("/Users/dev/vault/.gemini/skills/no-such-skill/SKILL.md")},
                        },
                        # Builtin path matching unique repo skill -> not counted
                        {
                            "name": "view_file",
                            "args": {"AbsolutePath": json.dumps("/Users/dev/.gemini/antigravity/builtin/skills/flow/SKILL.md")},
                        },
                    ]),
                ]) + "\n",
                encoding="utf-8",
            )

            # Without bare_skills mapping, installed .gemini/.agents layouts stay uncounted
            plain_usage = pr.collect_skill_usage(
                root / "claude_projects",
                None,
                antigravity_transcripts=[ag_log],
            )
            self.assertEqual(plain_usage, {})

            report = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(repo_root, report, root / "claude_projects", None, antigravity_transcripts=[ag_log])

            by_skill = report.facts["usage"]["by_skill"]
            self.assertEqual(by_skill["core:flow"]["path_read"], 1)
            self.assertEqual(by_skill["core:flow"]["antigravity"], 1)
            self.assertEqual(by_skill["core:flow"]["skill_tool"], 0)
            self.assertEqual(by_skill["craft:tdd"]["antigravity"], 1)
            self.assertNotIn("core:shared", by_skill)
            self.assertNotIn("vault:shared", by_skill)
            self.assertNotIn("shared", by_skill)
            self.assertNotIn("no-such-skill", by_skill)

    def test_run_command_counts_only_reading_commands_and_layer_usage_drops_non_repo_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo_root = root / "repo"
            for plugin, skill in [("core", "flow"), ("craft", "tdd")]:
                d = repo_root / "plugins" / plugin / "skills" / skill
                d.mkdir(parents=True)
                (d / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")

            projects_dir = root / "claude_projects" / "p"
            projects_dir.mkdir(parents=True)
            (projects_dir / "s1.jsonl").write_text(
                "\n".join([
                    # Foreign Claude Skill call (not in repo) -> dropped from usage counts
                    _claude_tool_use_line("Skill", {"skill": "foreign:other"}),
                    # Foreign/retired path Read (not in repo) -> dropped from usage counts
                    _claude_tool_use_line(
                        "Read",
                        {"file_path": "/Users/dev/field-kit/plugins/missing/skills/ghost/SKILL.md"},
                    ),
                    # Owned repo skill -> kept
                    _claude_tool_use_line("Skill", {"skill": "core:flow"}),
                ]) + "\n",
                encoding="utf-8",
            )

            flow_path = str(repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md")
            tdd_path = str(repo_root / "plugins" / "craft" / "skills" / "tdd" / "SKILL.md")
            ghost_path = str(repo_root / "plugins" / "missing" / "skills" / "ghost" / "SKILL.md")

            ag_log = root / "ag.jsonl"
            ag_log.write_text(
                _ag_tool_calls_line([
                    # Non-reading python3 -c mentioning placeholder & real paths -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(
                                f"python3 -c \x27print(\"plugins/<plugin>/skills/<name>/SKILL.md\", \"{flow_path}\")\x27"
                            ),
                        },
                    },
                    # Heredoc cat writing text mentioning a real skill path -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(
                                f"cat <<\x27EOF\x27 >> /tmp/report.md\nRead {flow_path} and plugins/<plugin>/skills/<name>/SKILL.md\nEOF"
                            ),
                        },
                    },
                    # echo mentioning a real skill path -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"echo {flow_path} > /tmp/out.txt"),
                        },
                    },
                    # grep using a skill path as the search PATTERN, not file arg -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"grep -n {flow_path} /tmp/report.md"),
                        },
                    },
                    # sed in-place edit -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"sed -i \x27\x27 \x27s/a/b/\x27 {flow_path}"),
                        },
                    },
                    # Genuine reading commands: cat (multi-arg), head, sed, grep -> MUST count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"cat {flow_path} {tdd_path}"),
                        },
                    },
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"head -n 20 {flow_path} && sed -n \x271,10p\x27 {tdd_path}"),
                        },
                    },
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"grep -n \x27name:\x27 {flow_path}"),
                        },
                    },
                    # rg, bat, less reading commands -> MUST count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"rg -n \x27name:\x27 {flow_path} && bat -r 1:20 {tdd_path} && less {flow_path}"),
                        },
                    },
                    # rg using a skill path as search PATTERN -> must NOT count
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"rg -n {flow_path} /tmp/report.md"),
                        },
                    },
                    # Reading command on a non-repo skill -> dropped in layer_usage
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": json.dumps(f"cat {ghost_path}"),
                        },
                    },
                ]) + "\n",
                encoding="utf-8",
            )

            report = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(repo_root, report, root / "claude_projects", None, antigravity_transcripts=[ag_log])

            usage = report.facts["usage"]
            by_skill = usage["by_skill"]
            self.assertEqual(set(by_skill.keys()), {"core:flow", "craft:tdd"})
            self.assertEqual(by_skill["core:flow"]["skill_tool"], 1)
            self.assertEqual(by_skill["core:flow"]["antigravity"], 5)
            self.assertEqual(by_skill["craft:tdd"]["antigravity"], 3)
            self.assertEqual(usage["by_source"], {"skill_tool": 1, "path_read": 0, "antigravity": 8})

            rendered = pr.render(report)
            self.assertNotIn("<plugin>:<name>", rendered)
            self.assertNotIn("foreign:other", rendered)
            self.assertNotIn("missing:ghost", rendered)

    def test_antigravity_counts_only_reading_tools(self) -> None:
        p = "/r/plugins/core/skills/flow/SKILL.md"
        cases = [
            ("edit_file", "Path", []),
            ("write_file", "Path", []),
            ("replace_file_content", "TargetFile", []),
            ("view_file", "target_file", ["core:flow"]),
            ("read_file", "Path", ["core:flow"]),
            ("client_view_file", "absolute_path", ["core:flow"]),
        ]
        for tool_name, key, expected in cases:
            with self.subTest(tool=tool_name, key=key):
                call = {"name": tool_name, "args": {key: json.dumps(p)}}
                self.assertEqual(pr._antigravity_skills_from_call(call), expected)

    def test_reading_command_paths_table(self) -> None:
        p = "/r/plugins/core/skills/flow/SKILL.md"
        t = "/r/plugins/craft/skills/tdd/SKILL.md"
        cases = [
            (f"cat notes.txt\n\necho {p}", []),
            (f"cat notes.txt\n\nsed -i '' 's/a/b/' {p}", []),
            (f"cd /r &&\ncat {p}", [p]),
            (f"cd /r\n\ncat {p}", [p]),
            (f"(cd /r);cat {p}", [p]),
            (f'grep foo <<< "$x"\ncat {p}', [p]),
            (f"cat <<'EOF' >> /tmp/r.md\nRead {p}\nEOF\ncat {t}", [t]),
            (f"cat <<-EOF\n\t{p}\n\tEOF\nhead -5 {t}", [t]),
            (f"cat {p} 2>&1 | head -5", [p]),
            (f"cat {p} >> /tmp/o;\ncat {t}", [p, t]),
            (f"cat > {p} <<'EOF'\nx\nEOF", []),
            (f"grep -n {p} /tmp/report.md", []),
        ]
        for cmd, expected in cases:
            with self.subTest(cmd=cmd):
                self.assertEqual(pr._reading_command_paths(cmd), expected)

    def test_layer_usage_reports_antigravity_source_and_cli_can_skip_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo_root = root / "repo"
            flow_path = repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md"
            flow_path.parent.mkdir(parents=True)
            flow_path.write_text("---\nname: flow\ndescription: x\n---\n", encoding="utf-8")

            projects_dir = root / "claude_projects"
            session = projects_dir / "proj" / "sess.jsonl"
            session.parent.mkdir(parents=True)
            session.write_text(
                json.dumps(
                    {
                        "timestamp": "2026-11-15T10:00:00Z",
                        "message": {
                            "content": [
                                {"type": "tool_use", "name": "Skill", "input": {"skill": "core:flow"}}
                            ]
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            ag_log = root / "ag" / "transcript.jsonl"
            ag_log.parent.mkdir(parents=True)
            ag_log.write_text(
                json.dumps(
                    {
                        "created_at": "2026-11-15T11:00:00Z",
                        "tool_calls": [
                            {"name": "view_file", "args": {"AbsolutePath": json.dumps(str(flow_path))}}
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            report0 = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(repo_root, report0, projects_dir, None, antigravity_transcripts=[])
            self.assertEqual(report0.facts["usage"]["antigravity_transcripts"], 0)
            self.assertEqual(report0.facts["usage"]["by_source"]["antigravity"], 0)

            report1 = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(repo_root, report1, projects_dir, None, antigravity_transcripts=[ag_log])
            self.assertEqual(report1.facts["usage"]["antigravity_transcripts"], 1)
            self.assertEqual(report1.facts["usage"]["by_source"]["antigravity"], 1)

            out_json = root / "report.json"
            rc = pr.main(
                [
                    str(repo_root),
                    "--layers",
                    "usage",
                    "--repo-root",
                    str(repo_root),
                    "--projects-dir",
                    str(projects_dir),
                    "--no-antigravity",
                    "--json",
                    str(out_json),
                ]
            )
            self.assertEqual(rc, 0)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["facts"]["usage"]["antigravity_transcripts"], 0)
            self.assertEqual(payload["facts"]["usage"]["by_source"]["antigravity"], 0)
            self.assertEqual(payload["facts"]["usage"]["by_source"]["skill_tool"], 1)

    def test_reading_command_paths_redirects_quotes_keywords_and_wrappers(self) -> None:
        p = "/r/plugins/core/skills/flow/SKILL.md"
        cases = [
            (f"cat x >| {p}", []),
            (f"cat x &>> {p}", []),
            (f"grep '|' {p}", [p]),
            (f'grep "|" {p}', [p]),
            (f"if true; then cat {p}; fi", [p]),
            (f"if true; then\ncat {p}\nfi", [p]),
            (f"sudo cat {p}", [p]),
            (f"env FOO=1 cat {p}", [p]),
            (f"xargs -0 cat {p}", [p]),
            (f"sudo -u root head -n 5 {p}", [p]),
            (f"command cat {p}", [p]),
        ]
        for cmd, expected in cases:
            with self.subTest(cmd=cmd):
                self.assertEqual(pr._reading_command_paths(cmd), expected)

    def test_layer_usage_window_counts_scanned_antigravity_files_and_renders_count(self) -> None:
        import os
        import time

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo_root = root / "repo"
            flow_path = repo_root / "plugins" / "core" / "skills" / "flow" / "SKILL.md"
            flow_path.parent.mkdir(parents=True)
            flow_path.write_text("---\nname: flow\ndescription: x\n---\n", encoding="utf-8")

            old_log = root / "ag" / "old.jsonl"
            new_log = root / "ag" / "new.jsonl"
            old_log.parent.mkdir(parents=True)
            for p in (old_log, new_log):
                p.write_text(
                    json.dumps(
                        {
                            "created_at": "2026-11-15T11:00:00Z",
                            "tool_calls": [
                                {"name": "view_file", "args": {"AbsolutePath": json.dumps(str(flow_path))}}
                            ],
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )
            old_mtime = time.time() - 10 * 86_400
            os.utime(old_log, (old_mtime, old_mtime))

            report = pr.ReviewReport(target=str(repo_root))
            pr.layer_usage(
                repo_root,
                report,
                root / "missing_claude_projects",
                window_days=1,
                antigravity_transcripts=[old_log, new_log],
            )
            self.assertEqual(report.facts["usage"]["antigravity_transcripts"], 1)
            self.assertEqual(report.facts["usage"]["by_source"]["antigravity"], 1)
            rendered = pr.render(report)
            self.assertIn("1 Antigravity transcript(s)", rendered)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Behavioral contracts for Codex source-linked discovery and isolation."""
import json
import importlib.util
import importlib.machinery
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tomllib
from unittest import mock

from marketplace import Marketplace


class CodexDiscovery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.root = self.base / "field-kit"
        self.repo = self.base / "repo"
        self.deep = self.repo / "packages" / "app"
        for p in (self.home, self.root, self.deep):
            p.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.root / ".claude-plugin").mkdir()
        (self.root / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"name": "field-kit", "plugins": [{"name": "core"}, {"name": "craft"}]})
        )
        for plugin, slug, policy in (
            ("core", "flow", ""),
            ("core", "manual", "interface:\n  display_name: Manual\npolicy:\n  allow_implicit_invocation: false\n"),
            ("craft", "tdd", ""),
        ):
            skill = self.root / "plugins" / plugin / "skills" / slug
            (skill / "agents").mkdir(parents=True, exist_ok=True)
            (skill / "SKILL.md").write_text(
                f"---\nname: {slug}\ndescription: {slug} discovery description\n---\n"
            )
            if policy:
                (skill / "agents" / "openai.yaml").write_text(policy)
        unlinked = self.root / "plugins" / "craft" / "skills" / "unlinked"
        unlinked.mkdir()
        (unlinked / "SKILL.md").write_text("---\nname: unlinked\ndescription: should stay invisible\n---\n")
        user_skills = self.home / ".agents" / "skills"
        user_skills.mkdir(parents=True)
        links = {}
        for plugin, slug in (("core", "flow"), ("core", "manual")):
            name = f"field-kit--{plugin}--{slug}"
            target = self.root / "plugins" / plugin / "skills" / slug
            (user_skills / name).symlink_to(target)
            links[name] = str(target)
        project_skills = self.repo / ".agents" / "skills"
        project_skills.mkdir(parents=True)
        (project_skills / "field-kit--craft--tdd").symlink_to(self.root / "plugins/craft/skills/tdd")
        ancestor_skills = self.base / ".agents" / "skills"
        ancestor_skills.mkdir(parents=True)
        (ancestor_skills / "field-kit--craft--unlinked").symlink_to(self.root / "plugins/craft/skills/unlinked")
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "field-kit.json").write_text(json.dumps({
            "root": str(self.root), "plugins": ["core"], "links": links,
        }))
        # A conflicting Claude profile must never affect Codex discovery.
        (self.home / ".claude").mkdir()
        (self.home / ".claude" / "settings.json").write_text(json.dumps({
            "enabledPlugins": ["valid-JSON-wrong-shape"]
        }))

    def tearDown(self):
        self.tmp.cleanup()

    def test_only_actual_source_links_are_discovered_and_codex_policy_sets_cost(self):
        m = Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")
        self.assertEqual({s.name for s in m.skills()}, {"flow", "manual", "tdd"})
        self.assertNotIn("unlinked", {s.name for s in m.skills()})
        manual = next(s for s in m.skills() if s.name == "manual")
        self.assertTrue(manual.deferred)
        self.assertFalse(next(s for s in m.skills() if s.name == "flow").deferred)

    def test_nearest_project_config_overrides_user_and_nested_config_overrides_parent(self):
        (self.home / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "' + str(self.home.resolve() / ".agents/skills/field-kit--core--flow/SKILL.md") +
            '"\nenabled = false\n\n[projects."' + str(self.repo.resolve()) + '"]\ntrust_level = "trusted"\n'
        )
        (self.repo / ".codex").mkdir()
        (self.repo / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "' + str(self.root / "plugins/core/skills/manual/SKILL.md") +
            '"\nenabled = false\n'
        )
        repo_view = Marketplace.discover(cwd=self.repo, home=self.home, harness="codex")
        self.assertIn("flow", {s.name for s in repo_view.plugin("core").skills})
        self.assertNotIn("manual", {s.name for s in repo_view.plugin("core").skills})
        (self.deep / ".codex").mkdir()
        (self.deep / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "../../../../field-kit/plugins/core/skills/flow/SKILL.md"\nenabled = false\n'
        )
        m = Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")
        self.assertNotIn("flow", {s.name for s in m.plugin("core").skills})
        self.assertIn("manual", {s.name for s in m.plugin("core").skills})
        self.assertTrue(m.plugin("craft").enabled)

    def test_project_config_is_ignored_when_repo_is_untrusted(self):
        (self.home / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "' + str(self.home.resolve() / ".agents/skills/field-kit--core--flow/SKILL.md") +
            '"\nenabled = false\n\n[projects."' + str(self.repo.resolve()) + '"]\ntrust_level = "untrusted"\n'
        )
        (self.repo / ".codex").mkdir()
        (self.repo / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "' + str(self.root / "plugins/core/skills/flow/SKILL.md") +
            '"\nenabled = true\n'
        )
        m = Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")
        self.assertNotIn("flow", {s.name for s in m.plugin("core").skills})

    def test_explicit_harnesses_remain_isolated(self):
        codex = Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")
        (self.home / ".claude" / "settings.json").write_text(json.dumps({
            "enabledPlugins": {"core@field-kit": False, "craft@field-kit": True}
        }))
        claude = Marketplace.discover(root=self.root, cwd=self.repo, home=self.home, harness="claude")
        self.assertTrue(codex.plugin("core").enabled)
        self.assertFalse(claude.plugin("core").enabled)
        self.assertEqual(len(claude.skills()), 4)

    def test_codex_onboarding_refuses_to_claim_plugins_without_actual_links(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "meta" / "skills" / "onboard" / "scripts" / "profile"
        loader = importlib.machinery.SourceFileLoader("fieldkit_profile", str(script))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        profile = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = profile
        spec.loader.exec_module(profile)
        registry = json.loads((self.home / ".codex" / "field-kit.json").read_text())
        with mock.patch.object(profile, "_codex_root", return_value=(self.root, registry)), \
             mock.patch.object(profile.pathlib.Path, "home", return_value=self.home):
            code = profile.write_codex_profile(self.deep, {"core", "vault"})
        self.assertEqual(code, 1)
        self.assertFalse((self.deep / ".codex" / "config.toml").exists())

    def test_codex_onboarding_writes_effective_link_paths_idempotently(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "meta" / "skills" / "onboard" / "scripts" / "profile"
        loader = importlib.machinery.SourceFileLoader("fieldkit_profile_write", str(script))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        profile = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = profile
        spec.loader.exec_module(profile)
        config = self.deep / ".codex" / "config.toml"
        config.parent.mkdir()
        config.write_text('model = "preserve-me"\n')
        (self.home / ".codex" / "config.toml").write_text(
            '[[skills.config]]\npath = "/foreign/SKILL.md"\nenabled = false\n'
        )
        registry = json.loads((self.home / ".codex" / "field-kit.json").read_text())
        target = self.root / "plugins/craft/skills/tdd"
        (self.home / ".agents/skills/field-kit--craft--tdd").symlink_to(target)
        registry["links"]["field-kit--craft--tdd"] = str(target)
        with mock.patch.object(profile, "_codex_root", return_value=(self.root, registry)), \
             mock.patch.object(profile.pathlib.Path, "home", return_value=self.home):
            self.assertEqual(profile.write_codex_profile(self.deep, {"core"}), 0)
            first = config.read_text()
            self.assertEqual(profile.write_codex_profile(self.deep, {"core"}), 0)
        self.assertEqual(config.read_text(), first)
        parsed = tomllib.loads(first)
        items = {item["path"]: item["enabled"] for item in parsed["skills"]["config"]}
        self.assertEqual(set(items), {
            "/foreign/SKILL.md",
            str(Path(os.path.abspath(self.home / ".agents/skills/field-kit--core--flow/SKILL.md"))),
            str(Path(os.path.abspath(self.home / ".agents/skills/field-kit--core--manual/SKILL.md"))),
            str(Path(os.path.abspath(self.home / ".agents/skills/field-kit--craft--tdd/SKILL.md"))),
            str(self.repo / ".agents/skills/field-kit--craft--tdd/SKILL.md"),
        })
        self.assertTrue(items[str(Path(os.path.abspath(self.home / ".agents/skills/field-kit--core--flow/SKILL.md")))])
        self.assertFalse(items[str(Path(os.path.abspath(self.home / ".agents/skills/field-kit--craft--tdd/SKILL.md")))])
        self.assertFalse(items[str(self.repo / ".agents/skills/field-kit--craft--tdd/SKILL.md")])
        self.assertFalse(items["/foreign/SKILL.md"])
        self.assertEqual(parsed["model"], "preserve-me")

    def test_codex_onboarding_honors_repo_link_missing_from_registry(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "meta" / "skills" / "onboard" / "scripts" / "profile"
        loader = importlib.machinery.SourceFileLoader("fieldkit_profile_local_link", str(script))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        profile = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = profile
        spec.loader.exec_module(profile)
        registry = json.loads((self.home / ".codex" / "field-kit.json").read_text())
        with mock.patch.object(profile, "_codex_root", return_value=(self.root, registry)), \
             mock.patch.object(profile.pathlib.Path, "home", return_value=self.home):
            self.assertEqual(profile.write_codex_profile(self.deep, {"core", "craft"}), 0)
        parsed = tomllib.loads((self.deep / ".codex" / "config.toml").read_text())
        entries = {item["path"]: item["enabled"] for item in parsed["skills"]["config"]}
        project_link = str(self.repo / ".agents/skills/field-kit--craft--tdd/SKILL.md")
        self.assertTrue(entries[project_link])

    def test_malformed_codex_toml_is_a_visible_error(self):
        (self.home / ".codex" / "config.toml").write_text("[skills\ninvalid")
        with self.assertRaisesRegex(ValueError, "cannot read valid Codex config"):
            Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")

    def test_malformed_codex_skill_policy_is_a_visible_error(self):
        policy = self.root / "plugins/core/skills/manual/agents/openai.yaml"
        policy.write_text("interface: broken\n")
        with self.assertRaisesRegex(ValueError, "malformed Codex skill policy"):
            Marketplace.discover(cwd=self.deep, home=self.home, harness="codex")

    def test_runtime_detection_is_codex_only_with_codex_markers(self):
        from unittest.mock import patch
        from marketplace import detect_harness
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(detect_harness(), "claude")
        with patch.dict(os.environ, {"CODEX_THREAD_ID": "thread"}, clear=True):
            self.assertEqual(detect_harness(), "codex")

    def test_inventory_cli_uses_explicit_codex_harness_and_reports_only_live_links(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "core" / "skills" / "flow" / "scripts" / "inventory"
        env = {"HOME": str(self.home), "PATH": os.environ.get("PATH", "")}
        result = subprocess.run(
            [sys.executable, str(script), "--harness", "codex", "--full"],
            cwd=self.deep, env=env, text=True, capture_output=True, check=True,
        )
        self.assertIn("ON  core", result.stdout)
        self.assertIn("core:flow", result.stdout)
        self.assertIn("[explicit-only]", result.stdout)
        self.assertIn("Static Codex config view only", result.stdout)
        self.assertNotIn("unlinked", result.stdout)

    def test_profile_codex_cost_and_market_name_do_not_read_claude_settings(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "meta" / "skills" / "onboard" / "scripts" / "profile"
        env = {"HOME": str(self.home), "PATH": os.environ.get("PATH", "")}
        result = subprocess.run(
            [sys.executable, str(script), "--harness", "codex", "--json"],
            cwd=self.deep, env=env, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["marketplace"], "field-kit")
        self.assertIn("core", payload["enabled_now"])
        self.assertIn("static config view only", payload["discovery_note"])

    def test_profile_recommends_unlinked_source_plugin_and_refuses_write_until_linked(self):
        script = Path(__file__).resolve().parents[4] / "plugins" / "meta" / "skills" / "onboard" / "scripts" / "profile"
        package = self.deep / "package.json"
        package.write_text('{"dependencies":{"next":"1"}}')
        (self.repo / ".agents/skills/field-kit--craft--tdd").unlink()
        env = {"HOME": str(self.home), "PATH": os.environ.get("PATH", "")}
        result = subprocess.run(
            [sys.executable, str(script), "--harness", "codex", "--json"],
            cwd=self.deep, env=env, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertIn("web", payload["recommend"])
        written = subprocess.run(
            [sys.executable, str(script), "--harness", "codex", "--write"],
            cwd=self.deep, env=env, text=True, capture_output=True,
        )
        self.assertEqual(written.returncode, 1)
        expected_setup = (
            f"{self.root.resolve()}/bin/setup-codex --home {self.home} --source-root {self.root.resolve()} "
            "--plugins core,factory,web"
        )
        self.assertIn(expected_setup, written.stderr)
        self.assertIn("Append --write to apply it.", written.stderr)
        self.assertFalse((self.deep / ".codex" / "config.toml").exists())


if __name__ == "__main__":
    unittest.main()

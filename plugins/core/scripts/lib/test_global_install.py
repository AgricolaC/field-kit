"""Global install: every installed file is a symlink back into the clone."""
import os
import tempfile
import time
import unittest
from pathlib import Path

import global_install as gi


class GlobalInstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "clone"
        self.home = base / "home"
        self.home.mkdir()
        plugin = self.root / "harness" / "antigravity"
        (plugin / "hooks").mkdir(parents=True)
        (plugin / "plugin.json").write_text('{"name": "field-kit"}\n')
        (plugin / "hooks.json").write_text("{}\n")
        guard = self.root / "plugins" / "core" / "hooks" / "deny-dangerous.sh"
        guard.parent.mkdir(parents=True)
        guard.write_text("#!/bin/sh\n")
        (plugin / "hooks" / "deny-dangerous.sh").symlink_to("../../../plugins/core/hooks/deny-dangerous.sh")
        (self.root / "rules").mkdir()
        (self.root / "rules" / "global.md").write_text("# Global rules\n")
        self.plugin_dir = self.home / ".gemini" / "config" / "plugins" / "field-kit"

    def test_install_links_every_plugin_file_and_check_passes(self):
        report = gi.install(self.root, self.home)
        self.assertEqual(report.problems, [])
        linked = self.plugin_dir / "hooks" / "deny-dangerous.sh"
        self.assertTrue(linked.is_symlink())
        self.assertEqual(os.readlink(linked), str(self.root / "harness" / "antigravity" / "hooks" / "deny-dangerous.sh"))
        self.assertEqual(linked.read_text(), "#!/bin/sh\n")
        self.assertTrue(self.plugin_dir.is_dir() and not self.plugin_dir.is_symlink())
        self.assertEqual(gi.check(self.root, self.home).problems, [])

    def test_t3_antigravity_home_gets_its_own_plugin_links(self):
        t3_home = self.home / ".t3" / "userdata" / "providers" / "antigravity" / "abc123"
        (t3_home / "config").mkdir(parents=True)
        t3_plugin = t3_home / "config" / "plugins" / "field-kit"
        self.assertTrue(any(str(t3_plugin) in p for p in gi.check(self.root, self.home).problems))
        self.assertEqual(gi.install(self.root, self.home).problems, [])
        self.assertEqual(os.readlink(t3_plugin / "plugin.json"), str(self.root / "harness" / "antigravity" / "plugin.json"))
        self.assertTrue((self.plugin_dir / "plugin.json").is_symlink())
        self.assertEqual(gi.check(self.root, self.home).problems, [])

    def test_t3_dir_without_config_is_not_an_antigravity_home(self):
        (self.home / ".t3" / "userdata" / "providers" / "antigravity" / "junk").mkdir(parents=True)
        gi.install(self.root, self.home)
        self.assertEqual(gi.plugin_dirs(self.home), [self.plugin_dir])

    def test_guard_plugin_must_be_enabled_in_claude_settings(self):
        settings = self.home / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        self.assertTrue(gi.claude_guard_plugin(self.home))
        settings.write_text('{"enabledPlugins": {"core@field-kit": false}}')
        self.assertTrue(gi.claude_guard_plugin(self.home))
        settings.write_text('{"enabledPlugins": {"core@field-kit": true}}')
        self.assertEqual(gi.claude_guard_plugin(self.home), [])

    def test_install_is_idempotent(self):
        gi.install(self.root, self.home)
        again = gi.install(self.root, self.home)
        self.assertEqual(again.problems, [])
        self.assertEqual(again.actions, [])

    def test_check_reports_missing_links_before_install(self):
        report = gi.check(self.root, self.home)
        self.assertTrue(any("missing" in p for p in report.problems))

    def test_never_replaces_a_regular_file(self):
        target = self.plugin_dir / "plugin.json"
        target.parent.mkdir(parents=True)
        target.write_text("mine\n")
        report = gi.install(self.root, self.home)
        self.assertTrue(any("plugin.json" in p and "not a field-kit link" in p for p in report.problems))
        self.assertEqual(target.read_text(), "mine\n")

    def test_never_replaces_a_foreign_symlink(self):
        elsewhere = self.home / "other.json"
        elsewhere.write_text("{}\n")
        target = self.plugin_dir / "plugin.json"
        target.parent.mkdir(parents=True)
        target.symlink_to(elsewhere)
        report = gi.install(self.root, self.home)
        self.assertTrue(any("plugin.json" in p for p in report.problems))
        self.assertEqual(os.readlink(target), str(elsewhere))

    def test_removes_stale_links_into_the_clone(self):
        gi.install(self.root, self.home)
        (self.root / "harness" / "antigravity" / "plugin.json").unlink()
        report = gi.install(self.root, self.home)
        self.assertFalse((self.plugin_dir / "plugin.json").is_symlink())
        self.assertTrue(any("removed" in a for a in report.actions))

    def test_refuses_when_a_source_is_missing(self):
        (self.root / "rules" / "global.md").unlink()
        report = gi.install(self.root, self.home)
        self.assertTrue(any("global.md" in p and "source" in p for p in report.problems))

    def test_install_links_fk_run_into_local_bin(self):
        fk_run = self.root / "bin" / "fk-run"
        fk_run.parent.mkdir(parents=True, exist_ok=True)
        fk_run.write_text("#!/usr/bin/env python3\n")
        report = gi.install(self.root, self.home)
        self.assertEqual(report.problems, [])
        linked = self.home / ".local" / "bin" / "fk-run"
        self.assertTrue(linked.is_symlink())
        self.assertEqual(os.readlink(linked), str(fk_run))
        self.assertEqual(gi.check(self.root, self.home).problems, [])

    def test_codex_idle_days(self):
        self.assertIsNone(gi.codex_idle_days(self.home))
        session = self.home / ".codex" / "sessions" / "2026" / "rollout.jsonl"
        session.parent.mkdir(parents=True)
        session.write_text("{}\n")
        old = time.time() - 40 * 86400
        os.utime(session, (old, old))
        self.assertEqual(gi.codex_idle_days(self.home), 40)

    def test_antigravity_skill_sync_prunes_broken_and_retires_legacy_json(self):
        # Create minimal marketplace with one active skill, one deferred skill, and one shelf skill
        (self.root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (self.root / ".claude-plugin" / "marketplace.json").write_text(
            '{"name":"field-kit","plugins":[{"name":"core","source":"./plugins/core"},{"name":"shelf","source":"./plugins/shelf"}]}\n'
        )
        flow = self.root / "plugins" / "core" / "skills" / "flow"
        flow.mkdir(parents=True, exist_ok=True)
        (flow / "SKILL.md").write_text("---\nname: flow\ndescription: route\n---\n")
        deferred = self.root / "plugins" / "core" / "skills" / "deferred-one"
        deferred.mkdir(parents=True, exist_ok=True)
        (deferred / "SKILL.md").write_text(
            "---\nname: deferred-one\ndescription: opt\ndisable-model-invocation: true\n---\n"
        )
        shelf = self.root / "plugins" / "shelf" / "skills" / "exp"
        shelf.mkdir(parents=True, exist_ok=True)
        (shelf / "SKILL.md").write_text("---\nname: exp\ndescription: shelf\n---\n")

        skills_dir = self.home / ".gemini" / "config" / "skills"
        skills_dir.mkdir(parents=True, exist_ok=True)
        # Broken field-kit symlink + foreign symlink + legacy field-kit-plugins.json
        (skills_dir / "old-trimmed").symlink_to(self.root / "plugins" / "research" / "skills" / "old-trimmed")
        foreign = self.home / "ext-skill"
        foreign.mkdir()
        (skills_dir / "foreign-skill").symlink_to(foreign)
        legacy_json = self.home / ".gemini" / "config" / "field-kit-plugins.json"
        legacy_json.write_text("{}\n")
        # Even if Claude disables core@field-kit, Antigravity still syncs non-shelf plugins (ADR-0040 Q6).
        claude_settings = self.home / ".claude" / "settings.json"
        claude_settings.parent.mkdir(parents=True, exist_ok=True)
        claude_settings.write_text('{"enabledPlugins": {"core@field-kit": false}}\n')

        report = gi.install(self.root, self.home)
        self.assertEqual(report.problems, [])
        self.assertTrue((skills_dir / "flow").is_symlink())
        self.assertFalse((skills_dir / "deferred-one").exists())
        self.assertFalse((skills_dir / "exp").exists())
        self.assertFalse((skills_dir / "old-trimmed").is_symlink())
        self.assertTrue((skills_dir / "foreign-skill").is_symlink())
        self.assertFalse(legacy_json.exists())
        self.assertEqual(gi.check(self.root, self.home).problems, [])

    def test_mcp_config_updates_only_field_kit_vault_when_understory_mcp_present(self):
        mcp_bin = self.home / ".local" / "bin" / "understory-mcp"
        mcp_bin.parent.mkdir(parents=True)
        mcp_bin.write_text("#!/bin/sh\n")
        t3_home = self.home / ".t3" / "userdata" / "providers" / "antigravity" / "abc123"
        (t3_home / "config").mkdir(parents=True)

        gem_mcp = self.home / ".gemini" / "config" / "mcp_config.json"
        gem_mcp.parent.mkdir(parents=True, exist_ok=True)
        gem_mcp.write_text(
            '{\n  "mcpServers": {\n'
            '    "field-kit-vault": {"command": "/old/python", "args": ["/old/mcp_server.py"], "env": {"OBSIDIAN_VAULT_PATH": "/custom/vault"}},\n'
            '    "other-server": {"command": "npx", "args": ["foo"]}\n'
            '  }\n}\n'
        )
        t3_mcp = t3_home / "config" / "mcp_config.json"
        t3_mcp.write_text('{"mcpServers": {"field-kit-vault": {"command": "/old/python"}}}\n')

        problems = gi.check(self.root, self.home).problems
        self.assertTrue(any("mcp_config.json" in p for p in problems), problems)

        report = gi.install(self.root, self.home)
        self.assertEqual(report.problems, [])
        self.assertEqual(gi.check(self.root, self.home).problems, [])

        import json
        gem_data = json.loads(gem_mcp.read_text())
        self.assertEqual(gem_data["mcpServers"]["other-server"], {"command": "npx", "args": ["foo"]})
        self.assertEqual(
            gem_data["mcpServers"]["field-kit-vault"],
            {"command": str(mcp_bin), "args": [], "env": {"OBSIDIAN_VAULT_PATH": "/custom/vault"}},
        )
        t3_data = json.loads(t3_mcp.read_text())
        self.assertEqual(
            t3_data["mcpServers"]["field-kit-vault"],
            {"command": str(mcp_bin), "args": [], "env": {"OBSIDIAN_VAULT_PATH": str(self.home / "Documents" / "Obsidian Vault")}},
        )

        # Idempotent on second run
        self.assertEqual(gi.install(self.root, self.home).actions, [])

    def test_mcp_config_reports_malformed_json_without_overwriting(self):
        mcp_bin = self.home / ".local" / "bin" / "understory-mcp"
        mcp_bin.parent.mkdir(parents=True)
        mcp_bin.write_text("#!/bin/sh\n")
        gem_mcp = self.home / ".gemini" / "config" / "mcp_config.json"
        gem_mcp.parent.mkdir(parents=True, exist_ok=True)
        gem_mcp.write_text("{not json\n")

        report = gi.install(self.root, self.home)
        self.assertTrue(any("mcp_config.json" in p for p in report.problems), report.problems)
        self.assertEqual(gem_mcp.read_text(), "{not json\n")

    def test_fk_guard_freshness_warning(self):
        src = self.root / "guards" / "fk-guard" / "src"
        src.mkdir(parents=True)
        (self.root / "guards" / "fk-guard" / "Cargo.toml").write_text('[package]\nname="fk-guard"\n')
        (src / "main.rs").write_text("fn main() {}\n")
        report = gi.check(self.root, self.home)
        self.assertTrue(any("fk-guard" in p for p in report.problems))
        binary = self.root / "bin" / "fk-guard"
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_text("#!/bin/sh\n")
        binary.chmod(0o755)
        now = time.time() + 10
        os.utime(binary, (now, now))
        self.assertIsNone(gi._fk_guard_problem(self.root))


if __name__ == "__main__":
    unittest.main()

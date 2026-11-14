"""Temporary-home tests for the Codex source installer."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
import tomllib

from codex_install import InstallError, install, update_skill_config


class SkillConfigTests(unittest.TestCase):
    def test_replaces_exact_managed_paths_without_touching_other_tables(self):
        original = '''# keep this comment
model = "gpt-6"

[[skills.config]]
path = "/old/path/SKILL.md"
enabled = true
note = "preserve"

[[skills.config]]
path = "/managed/path/SKILL.md"
enabled = false # keep this annotation
other = 4

[[skills.config]]
path = "/also/keep/SKILL.md"
enabled = true

[mcp_servers.other]
command = "secret-command"
args = ["token-looking-value"]

[[mcp_servers.other.environments]]
name = "nested-preserved"
'''
        updated = update_skill_config(original, {"/managed/path/SKILL.md": True, "/new/path/SKILL.md": False})
        parsed = tomllib.loads(updated)
        configs = parsed["skills"]["config"]
        by_path = {item["path"]: item for item in configs}
        self.assertEqual(by_path["/managed/path/SKILL.md"]["enabled"], True)
        self.assertIn("enabled = true # keep this annotation", updated)
        self.assertEqual(by_path["/managed/path/SKILL.md"]["other"], 4)
        self.assertEqual(by_path["/new/path/SKILL.md"]["enabled"], False)
        self.assertEqual(by_path["/old/path/SKILL.md"]["enabled"], True)
        self.assertEqual(by_path["/also/keep/SKILL.md"]["enabled"], True)
        self.assertEqual(parsed["mcp_servers"]["other"]["command"], "secret-command")
        self.assertEqual(parsed["mcp_servers"]["other"]["environments"][0]["name"], "nested-preserved")
        self.assertEqual(updated.count("[[skills.config]]"), 4)
        self.assertEqual(update_skill_config(updated, {"/managed/path/SKILL.md": True, "/new/path/SKILL.md": False}), updated)

    def test_duplicate_managed_config_records_are_collapsed(self):
        original = (
            '[[skills.config]]\npath = "/managed/SKILL.md"\nenabled = false\n\n'
            '[[skills.config]]\npath = "/managed/SKILL.md"\nenabled = false\n'
        )
        updated = update_skill_config(original, {"/managed/SKILL.md": True})
        entries = tomllib.loads(updated)["skills"]["config"]
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0]["enabled"])


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home with spaces"
        self.home.mkdir()
        self.source = self.base / "source root with spaces"
        self._skill("core", "flow")
        self._skill("vault", "vault-health")
        (self.source / "plugins/core/hooks").mkdir(parents=True, exist_ok=True)
        (self.source / "plugins/vault/hooks").mkdir(parents=True, exist_ok=True)
        (self.source / "plugins/vault/scripts").mkdir(parents=True, exist_ok=True)
        for relative in (
            "plugins/core/hooks/deny-dangerous.sh",
            "plugins/vault/hooks/pursuit-context.sh",
            "plugins/vault/hooks/vault-sync-check.sh",
            "plugins/vault/scripts/mcp_server.py",
        ):
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("#!/bin/sh\nexit 0\n")

    def _skill(self, plugin, name):
        path = self.source / "plugins" / plugin / "skills" / name
        path.mkdir(parents=True, exist_ok=True)
        (path / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test\n---\n")
        return path

    def test_write_is_idempotent_preserves_user_config_and_installs_selected_plugins(self):
        codex = self.home / ".codex"
        codex.mkdir()
        config = codex / "config.toml"
        selected_skill = str(self.home.resolve() / ".agents/skills/field-kit--core--flow/SKILL.md")
        original = (
            '# private marker\nmodel = "gpt-6"\n\n'
            f'[[skills.config]]\npath = {json.dumps(selected_skill)}\nenabled = false # selected deliberately\nsource = "user"\n\n'
            '[mcp_servers.other]\ncommand = "keep"\nargs = ["secret-value"]\n'
        )
        config.write_text(original)
        config.chmod(0o600)
        hooks = codex / "hooks.json"
        hooks.write_text(json.dumps({"description": "keep", "hooks": {
            "SessionStart": [{"hooks": [{"type": "command", "command": "user-session"}]}],
            "UserEvent": [{"matcher": "*", "hooks": [{"type": "command", "command": "user-event"}]}],
        }}))
        other = self.home / ".agents/skills/user-skill"
        other.mkdir(parents=True)

        first = install(self.home, self.source, ["core", "vault"], write=True)
        registry = json.loads((codex / "field-kit.json").read_text())
        self.assertEqual(registry["plugins"], ["core", "vault"])
        self.assertEqual(set(registry["links"]), {"field-kit--core--flow", "field-kit--vault--vault-health"})
        self.assertEqual(os.readlink(self.home / ".agents/skills/field-kit--core--flow"), str((self.source / "plugins/core/skills/flow").resolve()))
        self.assertTrue(other.is_dir())
        parsed = tomllib.loads(config.read_text())
        self.assertEqual(parsed["mcp_servers"]["other"]["args"], ["secret-value"])
        self.assertEqual(parsed["mcp_servers"]["field-kit-vault"]["cwd"], str(self.source.resolve()))
        skill_config = {item["path"]: item for item in parsed["skills"]["config"]}
        link_skill = str(self.home.resolve() / ".agents/skills/field-kit--core--flow/SKILL.md")
        self.assertTrue(skill_config[link_skill]["enabled"])
        self.assertEqual(skill_config[link_skill]["source"], "user")
        self.assertIn("enabled = true # selected deliberately", config.read_text())
        hook_data = json.loads(hooks.read_text())
        self.assertEqual(len(hook_data["hooks"]["SessionStart"]), 3)
        self.assertEqual(hook_data["hooks"]["UserEvent"][0]["hooks"][0]["command"], "user-event")
        hook_cmd = hook_data["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertIn("'", hook_cmd)
        self.assertEqual(config.stat().st_mode & 0o777, 0o600)
        self.assertEqual(first.changed, True)

        second = install(self.home, self.source, ["core", "vault"], write=True)
        self.assertFalse(second.changed)
        self.assertEqual(config.read_text().count("[mcp_servers.field-kit-vault]"), 1)

    def test_check_reports_drift_without_mutating(self):
        (self.source / "plugins/vault/scripts/mcp_server.py").unlink()
        report = install(self.home, self.source, ["core"], write=False)
        self.assertTrue(report.changed)
        self.assertTrue(report.actions)
        self.assertFalse((self.home / ".agents/skills/field-kit--core--flow").exists())
        self.assertFalse((self.home / ".codex/field-kit.json").exists())

    def test_collision_is_rejected_and_other_links_are_preserved(self):
        skills = self.home / ".agents/skills"
        skills.mkdir(parents=True)
        collision = skills / "field-kit--core--flow"
        collision.mkdir()
        keep = skills / "unrelated"
        keep.symlink_to(self._skill("core", "unrelated"), target_is_directory=True)
        with self.assertRaisesRegex(InstallError, "collision"):
            install(self.home, self.source, ["core"], write=True)
        self.assertTrue(collision.is_dir())
        self.assertTrue(keep.is_symlink())

    def test_preexisting_same_target_link_is_discoverable_but_never_owned(self):
        skills = self.home / ".agents/skills"
        skills.mkdir(parents=True)
        link = skills / "field-kit--core--flow"
        target = (self.source / "plugins/core/skills/flow").resolve()
        link.symlink_to(target, target_is_directory=True)

        first = install(self.home, self.source, ["core"], write=True)
        self.assertTrue(first.changed)
        registry = json.loads((self.home / ".codex/field-kit.json").read_text())
        self.assertEqual(registry["links"][link.name], str(target))
        self.assertNotIn(link.name, registry["managed"]["owned_links"])

        second = install(self.home, self.source, ["core"], write=True)
        self.assertFalse(second.changed)
        install(self.home, self.source, [], write=True)
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), target)

    def test_setup_does_not_modify_source_project_codex_configuration(self):
        project_config = self.source / ".codex/config.toml"
        project_config.parent.mkdir(parents=True)
        project_config.write_text('model = "project-owned"\n')
        install(self.home, self.source, ["core"], write=True)
        self.assertEqual(project_config.read_text(), 'model = "project-owned"\n')

    def test_deselection_removes_only_owned_links_and_restores_vault_config(self):
        install(self.home, self.source, ["vault"], write=True)
        config = self.home / ".codex/config.toml"
        config.write_text(config.read_text() + '\n[mcp_servers.other]\ncommand = "keep"\n\n[[mcp_servers.other.environments]]\nname = "nested-keep"\n')
        skills = self.home / ".agents/skills"
        user_link_target = self._skill("vault", "user-owned")
        user_link = skills / "user-link"
        user_link.symlink_to(user_link_target, target_is_directory=True)
        install(self.home, self.source, [], write=True)
        self.assertFalse((skills / "field-kit--vault--vault-health").exists())
        self.assertTrue(user_link.is_symlink())
        parsed = tomllib.loads((self.home / ".codex/config.toml").read_text())
        self.assertNotIn("field-kit-vault", parsed.get("mcp_servers", {}))
        self.assertEqual(parsed["mcp_servers"]["other"]["environments"][0]["name"], "nested-keep")
        skill_config = {item["path"]: item for item in parsed["skills"]["config"]}
        self.assertFalse(skill_config[str(self.home.resolve() / ".agents/skills/field-kit--vault--vault-health/SKILL.md")]["enabled"])
        self.assertNotIn("SessionStart", json.loads((self.home / ".codex/hooks.json").read_text()).get("hooks", {}))

    def test_different_mcp_server_conflict_fails_without_echoing_config(self):
        codex = self.home / ".codex"
        codex.mkdir()
        config = codex / "config.toml"
        secret = "DO_NOT_PRINT_987654"
        config.write_text(f'[mcp_servers.field-kit-vault]\ncommand = "mine"\nargs = ["{secret}"]\n')
        with self.assertRaisesRegex(InstallError, "conflict") as ctx:
            install(self.home, self.source, ["vault"], write=True)
        self.assertNotIn(secret, str(ctx.exception))
        self.assertEqual(config.read_text().find(secret) >= 0, True)

    def test_untrusted_registry_link_name_cannot_escape_skills_directory(self):
        codex = self.home / ".codex"
        codex.mkdir()
        victim_target = self._skill("vault", "victim")
        (codex / "field-kit.json").write_text(json.dumps({
            "links": {"../../victim": str(victim_target.resolve())},
            "managed": {},
        }))
        victim = self.home / "victim"
        victim.symlink_to(victim_target, target_is_directory=True)
        with self.assertRaises(InstallError):
            install(self.home, self.source, ["core"], write=True)
        self.assertTrue(victim.is_symlink())


if __name__ == "__main__":
    unittest.main()

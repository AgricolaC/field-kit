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


if __name__ == "__main__":
    unittest.main()

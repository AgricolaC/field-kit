#!/usr/bin/env python3
"""Unit tests for Marketplace discovery, settings precedence, and frontmatter parsing."""
from contextlib import redirect_stderr
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from marketplace import (
    CostReport,
    Marketplace,
    Plugin,
    Skill,
    enabled_map,
    frontmatter,
    marketplace_name,
    parse_frontmatter,
)


class TestFrontmatter(unittest.TestCase):
    def test_basic_frontmatter(self):
        text = "---\nname: test-skill\ndescription: A test skill\n---\n# Body"
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("name"), "test-skill")
        self.assertEqual(meta.get("description"), "A test skill")

    def test_quoted_values(self):
        text = '---\nname: "quoted-name"\ndescription: \'single-quoted desc\'\n---\n'
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("name"), "quoted-name")
        self.assertEqual(meta.get("description"), "single-quoted desc")

    def test_colons_in_value(self):
        text = '---\nname: colon-skill\ndescription: "Format: key: value and sub: val"\n---\n'
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("description"), "Format: key: value and sub: val")

    def test_crlf_line_endings(self):
        text = "---\r\nname: crlf-skill\r\ndescription: CRLF desc\r\n---\r\n# Content"
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("name"), "crlf-skill")
        self.assertEqual(meta.get("description"), "CRLF desc")

    def test_missing_frontmatter(self):
        text = "# Just markdown\nNo frontmatter here."
        meta = parse_frontmatter(text)
        self.assertEqual(meta, {})

    def test_folded_block_scalar_description(self):
        """`description: >-` costs what its body costs, not what its marker costs."""
        text = (
            "---\n"
            "name: folded\n"
            "description: >-\n"
            "  First line of the fold.\n"
            "  Second line of the fold.\n"
            "allowed-tools: Read\n"
            "---\n"
        )
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("name"), "folded")
        self.assertEqual(
            meta.get("description"),
            "First line of the fold. Second line of the fold.",
        )
        self.assertEqual(meta.get("allowed-tools"), "Read")

    def test_literal_block_scalar_description(self):
        """`|` keeps its newlines; the key is that the body is not dropped."""
        text = (
            "---\n"
            "name: literal\n"
            "description: |\n"
            "  Line one.\n"
            "  Line two.\n"
            "---\n"
        )
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("description"), "Line one.\nLine two.")

    def test_block_scalar_marker_is_never_the_value(self):
        """A bare marker as the value is the exact shape of the cost under-report."""
        for marker in (">", ">-", ">+", "|", "|-", "|+"):
            with self.subTest(marker=marker):
                text = f"---\nname: m\ndescription: {marker}\n  Body text.\n---\n"
                self.assertEqual(parse_frontmatter(text).get("description"), "Body text.")

    def test_block_scalar_blank_line_separates_paragraphs(self):
        text = (
            "---\n"
            "name: para\n"
            "description: >\n"
            "  One.\n"
            "\n"
            "  Two.\n"
            "---\n"
        )
        self.assertEqual(parse_frontmatter(text).get("description"), "One.\nTwo.")

    def test_custom_key_and_deferred(self):
        text = (
            "---\n"
            "name: special\n"
            "disable-model-invocation: true\n"
            "custom-key: manual invocation only\n"
            "---\n"
        )
        meta = parse_frontmatter(text)
        self.assertEqual(meta.get("disable-model-invocation"), "true")
        self.assertEqual(meta.get("custom-key"), "manual invocation only")


def _load_check_routable():
    root = Path(__file__).resolve().parents[4]
    bin_path = root / "bin" / "check-routable"
    loader = importlib.machinery.SourceFileLoader("check_routable_mod", str(bin_path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class TestCheckRoutableBansRouterExempt(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        (self.root / ".claude-plugin").mkdir(parents=True)
        (self.root / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"name": "test-market", "plugins": [{"name": "core", "source": "plugins/core"}]})
        )
        (self.root / ".claude").mkdir(parents=True)
        (self.root / ".claude" / "settings.json").write_text(
            json.dumps({"enabledPlugins": {"core@test-market": True}})
        )
        (self.root / "plugins" / "core" / ".claude-plugin").mkdir(parents=True)
        (self.root / "plugins" / "core" / ".claude-plugin" / "plugin.json").write_text(
            json.dumps({"name": "core"})
        )
        flow_dir = self.root / "plugins" / "core" / "skills" / "flow"
        flow_dir.mkdir(parents=True)
        (flow_dir / "SKILL.md").write_text("---\nname: flow\ndescription: flow router\n---\n# Flow\n")
        skill_dir = self.root / "plugins" / "core" / "skills" / "exempt-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: exempt-skill\ndescription: an exempt skill\nrouter-exempt: manual invocation only\n---\n# Body\n"
        )
        self.mod = _load_check_routable()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_router_exempt_causes_check_routable_failure(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            exit_code = self.mod.check_routable(self.root)
        self.assertEqual(exit_code, 1)
        err = stderr.getvalue()
        self.assertIn("router-exempt", err)
        self.assertIn("remove router-exempt; make the skill routable or set disable-model-invocation: true", err)


class TestSettingsPrecedence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.home_dir = self.base / "home"
        self.root_dir = self.base / "repo"
        self.cwd_dir = self.root_dir / "subdir"

        self.home_dir.mkdir(parents=True)
        self.root_dir.mkdir(parents=True)
        self.cwd_dir.mkdir(parents=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_precedence_resolution(self):
        market = "test-market"

        # 1. Home settings: base plugin state
        home_settings = self.home_dir / ".claude" / "settings.json"
        home_settings.parent.mkdir(parents=True)
        home_settings.write_text(json.dumps({
            "enabledPlugins": {
                f"alpha@{market}": True,
                f"beta@{market}": False,
                f"gamma@{market}": False,
                f"delta@{market}": True,
                "other@other-market": True,
            }
        }))

        # 2. Root settings.json overrides beta -> True
        root_settings = self.root_dir / ".claude" / "settings.json"
        root_settings.parent.mkdir(parents=True)
        root_settings.write_text(json.dumps({
            "enabledPlugins": {
                f"beta@{market}": True,
            }
        }))

        # 3. Root settings.local.json overrides gamma -> True
        root_local = self.root_dir / ".claude" / "settings.local.json"
        root_local.write_text(json.dumps({
            "enabledPlugins": {
                f"gamma@{market}": True,
            }
        }))

        # 4. CWD settings.local.json overrides delta -> False
        cwd_local = self.cwd_dir / ".claude" / "settings.local.json"
        cwd_local.parent.mkdir(parents=True)
        cwd_local.write_text(json.dumps({
            "enabledPlugins": {
                f"delta@{market}": False,
            }
        }))

        resolved = enabled_map(market, root=self.root_dir, cwd=self.cwd_dir, home=self.home_dir)
        self.assertTrue(resolved.get("alpha"))   # from home
        self.assertTrue(resolved.get("beta"))    # overridden by root settings
        self.assertTrue(resolved.get("gamma"))   # overridden by root local
        self.assertFalse(resolved.get("delta"))  # overridden by cwd local
        self.assertNotIn("other", resolved)      # foreign marketplace ignored
        self.assertNotIn("omega", resolved)      # unmentioned plugin absent


class TestMarketplaceDiscoveryMock(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = (Path(self.temp_dir.name) / "mock_project").resolve()
        self.root.mkdir(parents=True)

        # Create .claude-plugin/marketplace.json
        meta_dir = self.root / ".claude-plugin"
        meta_dir.mkdir(parents=True)
        (meta_dir / "marketplace.json").write_text(json.dumps({
            "name": "mock-kit",
            "plugins": [
                {"name": "core", "source": "./plugins/core"},
                {"name": "craft", "source": "./plugins/craft"},
            ]
        }))

        # Create settings.local.json
        claude_dir = self.root / ".claude"
        claude_dir.mkdir(parents=True)
        (claude_dir / "settings.local.json").write_text(json.dumps({
            "enabledPlugins": {
                "core@mock-kit": True,
                "craft@mock-kit": False,
            }
        }))

        # Plugin core: 1 routed skill (50 chars), 1 explicit-only skill (100 chars)
        core_s1 = self.root / "plugins" / "core" / "skills" / "flow"
        core_s1.mkdir(parents=True)
        (core_s1 / "SKILL.md").write_text(
            "---\nname: flow\ndescription: The router skill description here.\n---\n"
        )
        core_s2 = self.root / "plugins" / "core" / "skills" / "action-first"
        core_s2.mkdir(parents=True)
        (core_s2 / "SKILL.md").write_text(
            "---\nname: action-first\ndescription: Explicit only skill description.\ndisable-model-invocation: true\n---\n"
        )

        # Plugin craft: 1 routed skill (craft disabled)
        craft_s1 = self.root / "plugins" / "craft" / "skills" / "tdd"
        craft_s1.mkdir(parents=True)
        (craft_s1 / "SKILL.md").write_text(
            "---\nname: tdd\ndescription: Test driven development.\n---\n"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_upward_discovery_from_nested_subdir(self):
        deep_dir = self.root / "plugins" / "core" / "skills" / "flow"
        m = Marketplace.discover(cwd=deep_dir, harness="claude")
        self.assertEqual(m.root, self.root)
        self.assertEqual(m.name, "mock-kit")
        self.assertEqual(len(m.plugins()), 2)

    def test_skills_and_enabled_filtering(self):
        m = Marketplace.discover(root=self.root, harness="claude")
        self.assertTrue(m.is_enabled("core"))
        self.assertFalse(m.is_enabled("craft"))

        all_skills = m.skills(include_deferred=True)
        self.assertEqual(len(all_skills), 3)

        routed_skills = m.skills(include_deferred=False)
        self.assertEqual(len(routed_skills), 2)
        routed_names = {s.name for s in routed_skills}
        self.assertEqual(routed_names, {"flow", "tdd"})

    def test_cost_summary(self):
        m = Marketplace.discover(root=self.root, harness="claude")
        cost = m.cost_summary()
        self.assertIsInstance(cost, CostReport)
        self.assertEqual(cost.total_plugins, 2)
        self.assertEqual(cost.enabled_plugins, 1)
        self.assertEqual(cost.total_skills, 3)
        # Only core is enabled, and core has 1 always-on skill ("flow")
        self.assertEqual(cost.always_on_skills, 1)
        expected_chars = len("flow") + len("The router skill description here.")
        self.assertEqual(cost.always_on_chars, expected_chars)
        self.assertEqual(cost.estimated_tokens, round(expected_chars / 4))


class TestLiveFieldKit(unittest.TestCase):
    """Assert invariants, never counts.

    This test used to pin eight snapshot numbers of a marketplace that changes
    whenever a skill is added, which is the staleness `inventory` exists to
    avoid. It went red at 13 != 14 and nothing noticed, because no gate ran it.
    """

    @classmethod
    def setUpClass(cls):
        cls.m = Marketplace.discover(root=Path(__file__).resolve().parents[4], harness="claude")

    def test_discovers_this_marketplace(self):
        self.assertEqual(self.m.name, "field-kit")
        self.assertTrue(self.m.plugins())
        self.assertTrue(self.m.skills())

    def test_every_skill_has_a_name_and_a_description(self):
        for s in self.m.skills():
            with self.subTest(skill=s.name):
                self.assertTrue(s.name.strip(), "skill has no name")
                self.assertTrue(s.description.strip(), "skill has no description")

    def test_no_description_is_a_bare_block_scalar_marker(self):
        """Regression guard: the parser must read the fold, not report its marker.

        Four shelf skills wrote `description: >` and were priced at one char
        apiece while carrying 3,297 chars between them.
        """
        for s in self.m.skills():
            with self.subTest(skill=s.name):
                self.assertNotIn(
                    s.description.strip(),
                    {">", ">-", ">+", "|", "|-", "|+"},
                    f"{s.name}: description parsed as a YAML block marker, not its body",
                )

    def test_cost_summary_agrees_with_the_skills_it_counts(self):
        cost = self.m.cost_summary()
        plugins = self.m.plugins()
        enabled = [p for p in plugins if p.enabled]
        routed = [s for p in enabled for s in p.skills if not s.deferred]

        self.assertEqual(cost.total_plugins, len(plugins))
        self.assertEqual(cost.enabled_plugins, len(enabled))
        self.assertEqual(cost.total_skills, len(self.m.skills()))
        self.assertEqual(cost.always_on_skills, len(routed))
        self.assertEqual(
            cost.always_on_chars,
            sum(len(s.name) + len(s.description) for s in routed),
        )
        self.assertEqual(cost.estimated_tokens, round(cost.always_on_chars / 4))


if __name__ == "__main__":
    unittest.main()

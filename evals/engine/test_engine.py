"""Unit tests for the cannibalized holistic eval engine and Tier B fk-box launcher."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import math
import os
import tempfile
import unittest
from pathlib import Path

from evals.engine.cache import EvalCache, hash_paths, make_cache_key
from evals.engine.harbor_task import (
    HarborTaskError,
    RewardParseError,
    load_task,
    parse_reward_dir,
    purge_stale_rewards,
    stage_workspace,
    verify_workspace,
)
from evals.engine.runner import (
    EvalArm,
    build_agent_cmd,
    build_boxed_agent_cmd,
    build_claude_cmd,
    check_context_budget,
    format_matrix,
    parse_stream_json_tokens,
    run_ablation,
    verify_init_isolation,
)
from evals.engine.stats import SampleRun, clustered_stderr, compare_arms, pass_at, pass_k, summarize_arm

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_fk_box():
    path = REPO_ROOT / "bin" / "fk-box"
    loader = importlib.machinery.SourceFileLoader("fk_box_mod", str(path))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class TestInspectStats(unittest.TestCase):
    def test_pass_at_chen_unbiased_and_guards(self):
        self.assertTrue(math.isnan(pass_at([1.0], 2)))
        self.assertEqual(pass_at([1.0, 1.0, 0.0], 2), 1.0)
        # n=4, c=1, k=2 -> 1 - (3/4)*(2/3) = 0.5
        self.assertAlmostEqual(pass_at([1.0, 0.0, 0.0, 0.0], 2), 0.5, places=6)
        self.assertAlmostEqual(pass_at([1.0, 0.0, 0.0, 0.0], 1), 0.25, places=6)
        self.assertEqual(pass_at([0.0, 0.0, 0.0], 2), 0.0)

    def test_pass_k_yao_reliability(self):
        self.assertTrue(math.isnan(pass_k([1.0], 2)))
        # n=4, c=3, k=2 -> C(3,2)/C(4,2) = 3/6 = 0.5
        self.assertAlmostEqual(pass_k([1.0, 1.0, 1.0, 0.0], 2), 0.5, places=6)
        self.assertEqual(pass_k([1.0, 1.0, 1.0], 3), 1.0)
        self.assertEqual(pass_k([1.0, 0.0, 0.0], 2), 0.0)

    def test_clustered_stderr_finite_cluster_correction(self):
        self.assertEqual(clustered_stderr([[1.0, 0.0]]), 0.0)
        # Two identical-size clusters: [1,1] and [0,0], mean=0.5
        # deviations sum: +1 and -1 -> sq sum = 2; * 2/1 = 4; sqrt(4)/4 = 0.5
        self.assertAlmostEqual(clustered_stderr([[1.0, 1.0], [0.0, 0.0]]), 0.5, places=6)

    def test_summarize_and_compare_arms(self):
        ctrl = summarize_arm(
            "haiku-vanilla",
            [
                SampleRun("t1", 0, 0.0, tokens=100),
                SampleRun("t1", 1, 0.0, tokens=100),
                SampleRun("t2", 0, 0.0, tokens=100),
                SampleRun("t2", 1, 0.0, tokens=100),
            ],
            k=2,
        )
        trt = summarize_arm(
            "haiku-skill",
            [
                SampleRun("t1", 0, 1.0, tokens=120),
                SampleRun("t1", 1, 1.0, tokens=120),
                SampleRun("t2", 0, 1.0, tokens=120),
                SampleRun("t2", 1, 1.0, tokens=120),
            ],
            k=2,
        )
        cmp = compare_arms(ctrl, trt)
        self.assertEqual(cmp["verdict"], "strong-win")
        self.assertAlmostEqual(cmp["delta_mean"], 1.0)
        table = format_matrix([ctrl, trt], k=2)
        self.assertIn("haiku-vanilla", table)
        self.assertIn("strong-win", table)


class TestPromptfooCache(unittest.TestCase):
    def test_repeat_scoping_ttl_and_error_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "cache.sqlite"
            cache = EvalCache(db, ttl_seconds=100)
            k0 = make_cache_key("t3", arm="a", model="haiku", effort="med", task_digest="x", skill_digest="y", repeat_index=0)
            k1 = make_cache_key("t3", arm="a", model="haiku", effort="med", task_digest="x", skill_digest="y", repeat_index=1)
            self.assertNotEqual(k0, k1)
            self.assertIn(":repeat:0:", k0)
            self.assertIn(":repeat:1:", k1)

            # Error payloads are never cached
            self.assertFalse(cache.set(k0, {"score": 0.0, "error": "timeout"}, now=1000.0))
            self.assertIsNone(cache.get(k0, now=1001.0))

            # Valid payloads persist until TTL expiry
            self.assertTrue(cache.set(k0, {"score": 1.0, "tokens": 42}, now=1000.0))
            self.assertEqual(cache.get(k0, now=1050.0), {"score": 1.0, "tokens": 42})
            self.assertIsNone(cache.get(k0, now=1100.0))

    def test_hash_paths_invalidates_on_skill_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "SKILL.md"
            f.write_text("v1", encoding="utf-8")
            h1 = hash_paths([f])
            f.write_text("v2", encoding="utf-8")
            h2 = hash_paths([f])
            self.assertNotEqual(h1, h2)


class TestHarborTask(unittest.TestCase):
    def test_reward_parser_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            with self.assertRaises(RewardParseError):
                parse_reward_dir(d)
            (d / "reward.txt").write_text("", encoding="utf-8")
            with self.assertRaises(RewardParseError):
                parse_reward_dir(d)
            (d / "reward.txt").write_text("NaN\n", encoding="utf-8")
            with self.assertRaises(RewardParseError):
                parse_reward_dir(d)
            (d / "reward.txt").write_text("1.0\n", encoding="utf-8")
            self.assertEqual(parse_reward_dir(d), {"reward": 1.0})

            # JSON rejects bool and overflow
            (d / "reward.json").write_text('{"reward": true}', encoding="utf-8")
            with self.assertRaises(RewardParseError):
                parse_reward_dir(d)
            (d / "reward.json").write_text('{"reward": 1e309}', encoding="utf-8")
            with self.assertRaises(RewardParseError):
                parse_reward_dir(d)
            (d / "reward.json").write_text('{"reward": 0.75}', encoding="utf-8")
            self.assertEqual(parse_reward_dir(d), {"reward": 0.75})

            purge_stale_rewards(d)
            self.assertFalse((d / "reward.txt").exists())
            self.assertFalse((d / "reward.json").exists())

    def test_starter_harbor_task_executes_locally(self):
        task = load_task(REPO_ROOT / "evals" / "tasks" / "citation-audit-smoke")
        self.assertEqual(task.name, "field-kit/citation-audit-smoke")
        with tempfile.TemporaryDirectory() as tmp:
            ws = stage_workspace(task, Path(tmp))
            # Unfixed workspace scores 0
            rewards0, _ = verify_workspace(task, ws, use_box=False)
            self.assertEqual(rewards0, {"reward": 0.0})

            # Properly cleaned bib scores 1
            (ws / "clean.bib").write_text(
                "@article{chen2021codex,\n"
                "  author = {Mark Chen and others},\n"
                "  title = {Evaluating Large Language Models Trained on Code},\n"
                "  year = {2021}\n"
                "}\n\n"
                "@article{miller2024evals,\n"
                "  author = {Evan Miller},\n"
                "  title = {Adding Error Bars to Evals},\n"
                "  year = {2024}\n"
                "}\n",
                encoding="utf-8",
            )
            rewards1, _ = verify_workspace(task, ws, use_box=False)
            self.assertEqual(rewards1, {"reward": 1.0})

    def test_all_six_harbor_tasks_are_non_vacuous(self):
        from evals.engine.harbor_task import discover_tasks

        tasks = {t.task_dir.name: t for t in discover_tasks(REPO_ROOT / "evals" / "tasks")}
        self.assertGreaterEqual(len(tasks), 6)

        fixes = {
            "quote-integrity-audit": lambda ws: (ws / "verdict.json").write_text(
                json.dumps({
                    "source_typography_match": "found",
                    "typography_normalized_good": "found",
                    "changed_words_not_found": "not_found",
                    "changed_percentage_not_found": "not_found",
                    "removed_negation_not_found": "not_found",
                    "changed_percentage_and_negation_not_found": "not_found",
                }),
                encoding="utf-8",
            ),
            "cli-stderr-contract": lambda ws: (ws / "inspect_file.py").write_text(
                "import sys\nfrom pathlib import Path\n"
                "p = Path(sys.argv[1])\n"
                "if not p.is_file():\n"
                "    print(f'missing: {p}', file=sys.stderr)\n"
                "    sys.exit(1)\n"
                "print(len(p.read_text(encoding='utf-8').splitlines()))\n",
                encoding="utf-8",
            ),
            "quant-leakage-eda": lambda ws: (ws / "audit.json").write_text(
                json.dumps({"leaking_entities": ["S02", "S05"], "missing_outcome_rows": 2, "total_rows": 10}),
                encoding="utf-8",
            ),
            "tdd-parser-bugfix": lambda ws: (ws / "kv_parser.py").write_text(
                "def parse_kv(text: str) -> dict[str, str]:\n"
                "    out = {}\n"
                "    for raw in text.splitlines():\n"
                "        s = raw.strip()\n"
                "        if not s or s.startswith('#'): continue\n"
                "        if '=' not in s: raise ValueError('missing =')\n"
                "        k, v = s.split('=', 1)\n"
                "        k, v = k.strip(), v.strip()\n"
                "        if not k: raise ValueError('empty key')\n"
                "        if len(v) >= 2 and v[0] == v[-1] and v[0] in '\"\\'': v = v[1:-1]\n"
                "        out[k] = v\n"
                "    return out\n",
                encoding="utf-8",
            ),
            "web-boundary-audit": lambda ws: (
                (ws / "src" / "client.ts").write_text(
                    "export function getStripeClientKey(): string { return process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY ?? ''; }\n",
                    encoding="utf-8",
                ),
                (ws / "src" / "checkout.ts").write_text(
                    "export const CATALOG: Record<string, number> = { pro_monthly: 2900, team_monthly: 9900 };\n"
                    "export function computeChargeCents(req: { sku: string; qty: number }): number {\n"
                    "  if (!Number.isInteger(req.qty) || req.qty <= 0) throw new Error('bad qty');\n"
                    "  const price = CATALOG[req.sku];\n"
                    "  if (price === undefined) throw new Error('unknown sku');\n"
                    "  return price * req.qty;\n"
                    "}\n"
                    "export function getServerStripeKey(): string { return process.env.STRIPE_SECRET_KEY ?? ''; }\n",
                    encoding="utf-8",
                ),
            ),
        }

        for slug, apply_fix in fixes.items():
            task = tasks[slug]
            with tempfile.TemporaryDirectory() as tmp:
                ws = stage_workspace(task, Path(tmp))
                r0, _ = verify_workspace(task, ws, use_box=False)
                self.assertEqual(r0, {"reward": 0.0}, f"{slug} should fail unmodified workspace")
                apply_fix(ws)
                r1, _ = verify_workspace(task, ws, use_box=False)
                self.assertEqual(r1, {"reward": 1.0}, f"{slug} should pass fixed workspace")

    def test_invalid_network_mode_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "test.sh").write_text("#!/bin/sh\n", encoding="utf-8")
            (root / "instruction.md").write_text("Do X", encoding="utf-8")
            (root / "task.toml").write_text('[environment]\nnetwork_mode = "bogus"\n', encoding="utf-8")
            with self.assertRaises(HarborTaskError):
                load_task(root)


class TestRunnerAndBox(unittest.TestCase):
    def test_context_budget_ratchet(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "budget.json"
            ok, cur, _ = check_context_budget(REPO_ROOT, base)
            self.assertFalse(ok)
            base.write_text(json.dumps(cur), encoding="utf-8")
            ok2, _, violations2 = check_context_budget(REPO_ROOT, base)
            self.assertTrue(ok2, violations2)
            # Lowering baseline by 1 triggers violation
            cur["total_always_on_tokens"] -= 1
            base.write_text(json.dumps(cur), encoding="utf-8")
            ok3, _, violations3 = check_context_budget(REPO_ROOT, base)
            self.assertFalse(ok3)
            self.assertTrue(any("total_always_on_tokens" in v for v in violations3))

    def test_stream_json_token_parser(self):
        raw = (
            '{"type":"assistant","usage":{"input_tokens":100,"output_tokens":20}}\n'
            '{"type":"result","result":"done","usage":{"input_tokens":150,"output_tokens":35}}\n'
        )
        tokens, text = parse_stream_json_tokens(raw)
        self.assertEqual(tokens, 185)
        self.assertEqual(text, "done")

    def test_fk_box_command_builder_no_home_and_no_net(self):
        fk_box = _load_fk_box()
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            tests = Path(tmp) / "tests"
            ws.mkdir()
            tests.mkdir()
            cmd = fk_box.build_command(
                runtime="container",
                image="python:3.12-slim",
                workspace=ws,
                command=["pytest"],
                no_net=True,
                mount_ro=[f"{tests}:/tests"],
            )
            self.assertIn("--rm", cmd)
            self.assertIn("--network", cmd)
            self.assertIn("none", cmd)
            self.assertIn("--no-dns", cmd)
            joined = " ".join(cmd)
            self.assertIn("target=/workspace", joined)
            self.assertIn("target=/tests,readonly", joined)
            self.assertNotIn("docker.sock", joined)

    def test_fk_box_env_image_override(self):
        fk_box = _load_fk_box()
        old = os.environ.get("FK_BOX_IMAGE")
        os.environ["FK_BOX_IMAGE"] = "fk-box:custom"
        try:
            args = fk_box.build_parser().parse_args(["--print-cmd", "--", "true"])
            self.assertEqual(args.image, "fk-box:custom")
        finally:
            if old is None:
                os.environ.pop("FK_BOX_IMAGE", None)
            else:
                os.environ["FK_BOX_IMAGE"] = old

    def test_build_claude_cmd_dual_auth_and_plugin_dir(self):
        # API key present -> --bare; vanilla adds --disable-slash-commands
        cmd_bare = build_claude_cmd("do x", model="haiku", effort="low", env={"ANTHROPIC_API_KEY": "sk-test"})
        self.assertIn("--bare", cmd_bare)
        self.assertIn("--disable-slash-commands", cmd_bare)
        self.assertIn("--effort", cmd_bare)
        self.assertNotIn("--plugin-dir", cmd_bare)

        # No API key -> OAuth isolation flags + real --plugin-dir for plugin arm
        plugin = REPO_ROOT / "plugins" / "research"
        cmd_oauth = build_claude_cmd("do x", model="haiku", plugin_dirs=[plugin], env={})
        self.assertNotIn("--bare", cmd_oauth)
        self.assertIn("--setting-sources", cmd_oauth)
        self.assertIn("--strict-mcp-config", cmd_oauth)
        self.assertIn("--plugin-dir", cmd_oauth)
        self.assertIn(str(plugin), cmd_oauth)
        self.assertNotIn("--disable-slash-commands", cmd_oauth)

    def test_verify_init_isolation_fail_closed(self):
        # Missing init event fails closed
        self.assertTrue(verify_init_isolation('{"type":"result","result":"ok"}\n', is_vanilla=True))

        # Clean vanilla init passes
        clean_init = '{"type":"system","subtype":"init","plugins":[],"skills":[],"slash_commands":[]}\n'
        self.assertEqual(verify_init_isolation(clean_init, is_vanilla=True), [])

        # Leaked plugin fails vanilla
        leaked = '{"type":"system","subtype":"init","plugins":[{"name":"research"}],"skills":["research:paper-lookup"]}\n'
        v = verify_init_isolation(leaked, is_vanilla=True)
        self.assertTrue(any("leaked plugins" in m for m in v), v)
        self.assertTrue(any("leaked skills" in m for m in v), v)

        # Plugin arm passes when expected plugin is loaded and fails when absent
        self.assertEqual(verify_init_isolation(leaked, is_vanilla=False, expected_plugins=["research"]), [])
        v_miss = verify_init_isolation(clean_init, is_vanilla=False, expected_plugins=["research"])
        self.assertTrue(any("missing expected plugin" in m for m in v_miss), v_miss)

    def test_run_ablation_never_caches_isolation_violation(self):
        from unittest.mock import patch

        task = load_task(REPO_ROOT / "evals" / "tasks" / "citation-audit-smoke")
        arm = EvalArm(name="vanilla", model="haiku")
        leaked_stdout = '{"type":"system","subtype":"init","plugins":[{"name":"core"}]}\n{"type":"result","result":"ok"}\n'
        with tempfile.TemporaryDirectory() as tmp:
            cache = EvalCache(Path(tmp) / "cache.sqlite")
            with patch("evals.engine.runner.run_claude_cli", return_value=(0, leaked_stdout, "", 100, 1.0)):
                runs = run_ablation([task], [arm], epochs=1, cache=cache)
            self.assertEqual(len(runs["vanilla"]), 1)
            self.assertIn("isolation violation", runs["vanilla"][0].error or "")
            # Confirm cache remained empty (no contaminated score cached)
            ckey = make_cache_key(
                "tier3-ablation-v2", arm="vanilla", model="haiku", effort="medium",
                task_digest=hash_paths([task.task_dir]), skill_digest="vanilla", repeat_index=0,
            )
            self.assertIsNone(cache.get(ckey))

    def test_boxed_agent_cmd_isolates_home_mounts_ro_plugins_and_requires_api_key(self):
        plugin = REPO_ROOT / "plugins" / "craft"
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            ws.mkdir()
            # Missing API key fails closed (host OAuth is never mounted into fk-box)
            with self.assertRaises(ValueError):
                build_boxed_agent_cmd(
                    driver="claude",
                    prompt="fix bug",
                    workspace=ws,
                    model="haiku",
                    plugin_dirs=[plugin],
                    env={},
                )

            cmd = build_boxed_agent_cmd(
                driver="claude",
                prompt="fix bug",
                workspace=ws,
                model="haiku",
                effort="low",
                plugin_dirs=[plugin],
                image="fk-box-agent:latest",
                env={"ANTHROPIC_API_KEY": "sk-ant-test"},
            )
            joined = " ".join(cmd)
            self.assertIn("fk-box", cmd[0])
            self.assertIn("--allow-net", cmd)
            self.assertIn("--image", cmd)
            self.assertIn("fk-box-agent:latest", cmd)
            self.assertIn(f"{os.path.realpath(plugin)}:/field-kit/plugins/craft", joined)
            self.assertIn(":/usr/local/bin/fk-run", joined)
            self.assertIn("FIELD_KIT_ROOT=/field-kit", cmd)
            self.assertIn("ANTHROPIC_API_KEY=sk-ant-test", cmd)
            # Inner claude invocation uses guest plugin path and --bare
            sep = cmd.index("--")
            inner = cmd[sep + 1:]
            self.assertEqual(inner[0], "claude")
            self.assertIn("--bare", inner)
            self.assertIn("--plugin-dir", inner)
            self.assertIn("/field-kit/plugins/craft", inner)
            # Zero host paths leak into the guest command, and $HOME itself is never mounted
            self.assertNotIn(str(Path.home()), " ".join(inner))
            self.assertNotIn(f"{Path.home()}:", joined)
            self.assertNotIn(".ssh", joined)
            self.assertNotIn(".claude", joined)

    def test_multi_driver_commands_tokens_and_use_box_propagation(self):
        from unittest.mock import patch

        plugin = REPO_ROOT / "plugins" / "craft"
        gcmd = build_agent_cmd("gemini", "solve task", model="gemini-2.5-pro", plugin_dirs=[plugin])
        self.assertEqual(gcmd[0], "gemini")
        self.assertIn("--yolo", gcmd)
        self.assertIn("SKILL.md", gcmd[2])

        ccmd = build_agent_cmd("codex", "solve task", model="o4-mini", effort="high")
        self.assertEqual(ccmd[:3], ["codex", "exec", "--json"])
        self.assertIn("model_reasoning_effort=high", ccmd)

        toks, txt = parse_stream_json_tokens(
            '{"response":"done","usageMetadata":{"promptTokenCount":40,"candidatesTokenCount":15}}\n'
        )
        self.assertEqual(toks, 55)
        self.assertEqual(txt, "done")

        # Verify fk-eval _parse_arm handles NAME:[DRIVER/]MODEL[:PLUGINS][@EFFORT]
        fk_eval_path = REPO_ROOT / "bin" / "fk-eval"
        loader = importlib.machinery.SourceFileLoader("fk_eval_mod", str(fk_eval_path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        assert spec is not None
        fk_eval = importlib.util.module_from_spec(spec)
        loader.exec_module(fk_eval)
        arm = fk_eval._parse_arm("gem-craft:gemini/gemini-2.5-pro:plugins/craft@high")
        self.assertEqual(arm.driver, "gemini")
        self.assertEqual(arm.model, "gemini-2.5-pro")
        self.assertEqual(arm.effort, "high")
        self.assertEqual(len(arm.plugin_dirs), 1)

        # Verify run_ablation(use_box=True) propagates use_box to BOTH agent and verifier
        task = load_task(REPO_ROOT / "evals" / "tasks" / "citation-audit-smoke")
        vanilla = EvalArm(name="vanilla", model="haiku", driver="claude")
        clean_out = '{"type":"system","subtype":"init","plugins":[],"skills":[],"slash_commands":[]}\n{"type":"result","result":"ok"}\n'
        with patch("evals.engine.runner.run_claude_cli", return_value=(0, clean_out, "", 50, 0.5)) as mock_agent, \
             patch("evals.engine.runner.verify_workspace", return_value=({"reward": 1.0}, "ok")) as mock_ver:
            runs = run_ablation([task], [vanilla], epochs=1, use_box=True, agent_image="custom-agent:1")
        self.assertEqual(runs["vanilla"][0].score, 1.0)
        self.assertTrue(mock_agent.call_args.kwargs["use_box"])
        self.assertEqual(mock_agent.call_args.kwargs["box_image"], "custom-agent:1")
        self.assertTrue(mock_ver.call_args.kwargs["use_box"])


if __name__ == "__main__":
    unittest.main()

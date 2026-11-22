"""Offline unit tests for plugins/shelf/skills/pr-ops/scripts/pr-wait."""

from __future__ import annotations

import contextlib
import fcntl
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "pr-wait"


def load_pr_wait():
    if not SCRIPT_PATH.is_file():
        raise FileNotFoundError(f"pr-wait script not found at {SCRIPT_PATH}")
    loader = importlib.machinery.SourceFileLoader("pr_wait_mod", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def make_pr(
    *,
    state: str = "OPEN",
    head: str = "abcdef1234567890",
    base: str = "main",
    base_oid: str = "11111112222222",
    merge_state: str = "CLEAN",
    author: str = "alice",
    viewer: str = "alice",
    comments: list[dict] | None = None,
    reviews: list[dict] | None = None,
    threads: list[dict] | None = None,
) -> dict:
    return {
        "url": "https://github.com/acme/widget/pull/42",
        "state": state,
        "headRefOid": head,
        "baseRefName": base,
        "mergeStateStatus": merge_state,
        "author": {"login": author},
        "viewer": viewer,
        "baseRef": {"target": {"oid": base_oid}},
        "comments": {"nodes": comments or []},
        "reviews": {"nodes": reviews or []},
        "reviewThreads": {"nodes": threads or []},
    }


def make_check(name: str, bucket: str = "pass", link: str = "https://ci/1", description: str = "") -> dict:
    return {"name": name, "bucket": bucket, "link": link, "description": description}


class PrWaitTest(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = load_pr_wait()
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmpdir.cleanup)
        self.orig_state_dir = self.mod.STATE_DIR
        self.mod.STATE_DIR = Path(self.tmpdir.name)
        self.addCleanup(setattr, self.mod, "STATE_DIR", self.orig_state_dir)

    def _run_poll(self, watcher) -> tuple[int | None, str]:
        buf = io.StringIO()
        code: int | None = None
        with contextlib.redirect_stdout(buf):
            try:
                watcher.poll()
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
        return code, buf.getvalue()

    def test_parse_gating_bots_default_empty_and_normalizes(self) -> None:
        self.assertEqual(self.mod.GATING_BOTS, ())
        self.assertEqual(self.mod.parse_gating_bots(None), ())
        self.assertEqual(self.mod.parse_gating_bots(""), ())
        self.assertEqual(self.mod.parse_gating_bots("  ,  "), ())
        self.assertEqual(
            self.mod.parse_gating_bots("Greptile, macroscope, greptile, "),
            ("greptile", "macroscope"),
        )

    def test_ready_without_gating_bots_exits_0_when_green_and_no_unresolved(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"ci"}
        watcher.fetch_pr = mock.Mock(return_value=make_pr())
        watcher.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pass")})
        watcher.behind = mock.Mock(return_value="")

        # Poll 1 establishes snapshot stability; poll 2 confirms stability and exits 0.
        code1, _ = self._run_poll(watcher)
        self.assertIsNone(code1)
        watcher.baseline = False

        code2, out2 = self._run_poll(watcher)
        self.assertEqual(code2, 0)
        self.assertIn("#42 ready on abcdef1:", out2)
        self.assertNotIn("Greptile", out2)
        self.assertNotIn("Macroscope", out2)

    def test_ready_with_gating_bots_waits_until_bot_finishes(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5, gating_bots=("greptile",))
        watcher.required = {"ci"}
        watcher.behind = mock.Mock(return_value="")
        watcher.fetch_pr = mock.Mock(return_value=make_pr())

        # Baseline poll: CI is still pending.
        watcher.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pending")})
        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False

        # Polls 2 and 3: CI finishes and stabilizes, but no gating bot has reviewed head yet.
        watcher.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pass")})
        self.assertIsNone(self._run_poll(watcher)[0])
        code3, out3 = self._run_poll(watcher)
        self.assertIsNone(code3)
        self.assertIn("no greptile yet", out3)

        # Poll 4: greptile reviews the head commit -> ready exits 0.
        review = {
            "id": "rev1",
            "url": "https://github.com/acme/widget/pull/42#pullrequestreview-1",
            "state": "COMMENTED",
            "body": "Looks good.",
            "commit": {"oid": "abcdef1234567890"},
            "author": {"login": "greptile-apps", "__typename": "Bot"},
        }
        watcher.fetch_pr = mock.Mock(return_value=make_pr(reviews=[review]))
        code4, out4 = self._run_poll(watcher)
        self.assertEqual(code4, 0)
        self.assertIn("#42 ready on abcdef1:", out4)

    def test_exit_1_on_failed_required_check(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"tests"}
        watcher.fetch_pr = mock.Mock(return_value=make_pr())
        watcher.fetch_checks = mock.Mock(return_value={"tests": make_check("tests", "fail", "https://ci/fail")})

        code, out = self._run_poll(watcher)
        self.assertEqual(code, 1)
        self.assertIn("required check failed: tests https://ci/fail", out)

    def test_exit_1_on_dirty_merge_state(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"tests"}
        watcher.fetch_pr = mock.Mock(return_value=make_pr(merge_state="DIRTY"))
        watcher.fetch_checks = mock.Mock(return_value={"tests": make_check("tests", "pass")})

        code, out = self._run_poll(watcher)
        self.assertEqual(code, 1)
        self.assertIn("merge state is DIRTY", out)

    def test_exit_1_on_unresolved_threads_when_ready(self) -> None:
        thread = {
            "isResolved": False,
            "path": "src/app.py",
            "line": 10,
            "comments": {
                "nodes": [
                    {
                        "id": "tc1",
                        "url": "https://github.com/acme/widget/pull/42#discussion_r1",
                        "body": "Please rename this.",
                        "author": {"login": "bob", "__typename": "User"},
                    }
                ]
            },
        }
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"tests"}
        watcher.fetch_pr = mock.Mock(return_value=make_pr(threads=[thread]))
        watcher.fetch_checks = mock.Mock(return_value={"tests": make_check("tests", "pass")})

        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False
        code, out = self._run_poll(watcher)
        self.assertEqual(code, 1)
        self.assertIn("blocked by 1 unresolved threads", out)
        self.assertIn("discussion_r1", out)

    def test_exit_1_on_behind_merge_state_when_ready(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"tests"}
        watcher.fetch_pr = mock.Mock(return_value=make_pr(merge_state="BEHIND"))
        watcher.fetch_checks = mock.Mock(return_value={"tests": make_check("tests", "pass")})

        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False
        code, out = self._run_poll(watcher)
        self.assertEqual(code, 1)
        self.assertIn("merge state is BEHIND", out)

    def test_exit_0_on_merged_and_exit_1_on_closed(self) -> None:
        w_merged = self.mod.Watcher("acme/widget", 42, "ready", 5)
        w_merged.fetch_pr = mock.Mock(return_value=make_pr(state="MERGED"))
        code, out = self._run_poll(w_merged)
        self.assertEqual(code, 0)
        self.assertIn("merged:", out)

        w_closed = self.mod.Watcher("acme/widget", 43, "ready", 5)
        w_closed.fetch_pr = mock.Mock(return_value=make_pr(state="CLOSED"))
        code, out = self._run_poll(w_closed)
        self.assertEqual(code, 1)
        self.assertIn("closed without merging:", out)

    def test_exit_2_on_bad_args_and_lock_collision(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.mod.parse_target("", "acme/widget")
        self.assertEqual(ctx.exception.code, 2)

        with contextlib.redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.mod.parse_target("not-a-pr", "acme/widget")
        self.assertEqual(ctx.exception.code, 2)

        # Hold the lock file externally with fcntl.flock to simulate another watcher.
        lock_path = self.mod.STATE_DIR / "acme__widget__42.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        holder = open(lock_path, "a+")
        self.addCleanup(holder.close)
        fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
        holder.seek(0)
        holder.truncate()
        holder.write("99999")
        holder.flush()

        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            with self.assertRaises(SystemExit) as ctx:
                self.mod.lock("acme/widget", 42)
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("pid 99999 already watches acme/widget#42", buf2.getvalue())

    def test_base_file_touch_detection(self) -> None:
        watcher = self.mod.Watcher("acme/widget", 42, "any-change", 5)
        watcher.required = {"ci"}
        watcher.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pending")})

        # Baseline poll records initial base_oid.
        watcher.fetch_pr = mock.Mock(return_value=make_pr(base_oid="1111111aaaa"))
        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False

        # Base moves, overlapping files reported.
        watcher.fetch_pr = mock.Mock(return_value=make_pr(base_oid="2222222bbbb"))
        watcher.base_overlap = mock.Mock(return_value=["src/a.py", "src/b.py"])
        code, out = self._run_poll(watcher)
        self.assertEqual(code, 0)
        self.assertIn("main moved to 2222222 and touches files in this PR: src/a.py, src/b.py", out)

    def test_advisory_and_status_bot_filtering(self) -> None:
        comments = [
            {
                "id": "c-gha",
                "url": "https://github.com/acme/widget/pull/42#issuecomment-1",
                "body": "Build deployed",
                "author": {"login": "github-actions[bot]", "__typename": "Bot"},
            },
            {
                "id": "c-vercel",
                "url": "https://github.com/acme/widget/pull/42#issuecomment-2",
                "body": "Preview ready",
                "author": {"login": "vercel", "__typename": "Bot"},
            },
            {
                "id": "c-human",
                "url": "https://github.com/acme/widget/pull/42#issuecomment-3",
                "body": "Nice fix",
                "author": {"login": "carol", "__typename": "User"},
            },
        ]
        watcher = self.mod.Watcher("acme/widget", 42, "ready", 5)
        watcher.required = {"ci"}
        # CodeRabbit check is still pending; because it is advisory, ready must not wait on it.
        checks = {
            "ci": make_check("ci", "pass"),
            "CodeRabbit": make_check("CodeRabbit", "pending", description="Review in progress"),
        }
        watcher.fetch_checks = mock.Mock(return_value=checks)
        watcher.behind = mock.Mock(return_value="")

        # Baseline poll with no comments yet.
        watcher.fetch_pr = mock.Mock(return_value=make_pr(comments=[]))
        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False

        # Second poll: status bots skipped, human comment emitted, advisory pending check ignored -> ready exits 0.
        watcher.fetch_pr = mock.Mock(return_value=make_pr(comments=comments))
        code, out = self._run_poll(watcher)
        self.assertEqual(code, 0)
        self.assertNotIn("github-actions", out)
        self.assertNotIn("vercel", out)
        self.assertIn("comment from carol: Nice fix", out)
        self.assertIn("#42 ready on abcdef1:", out)

    def test_state_persistence_across_restarts(self) -> None:
        first = self.mod.Watcher("acme/widget", 42, "any-change", 5)
        self.assertTrue(first.baseline)
        first.required = {"ci"}
        first.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pending")})
        c1 = {
            "id": "c1",
            "url": "https://github.com/acme/widget/pull/42#issuecomment-1",
            "body": "Old comment",
            "author": {"login": "bob", "__typename": "User"},
        }
        first.fetch_pr = mock.Mock(return_value=make_pr(comments=[c1]))
        self._run_poll(first)
        first.save()

        # Restarted watcher loads saved state and reports only newly arrived comment.
        second = self.mod.Watcher("acme/widget", 42, "any-change", 5)
        self.assertFalse(second.baseline)
        second.required = {"ci"}
        second.fetch_checks = mock.Mock(return_value={"ci": make_check("ci", "pending")})
        c2 = {
            "id": "c2",
            "url": "https://github.com/acme/widget/pull/42#issuecomment-2",
            "body": "New comment",
            "author": {"login": "bob", "__typename": "User"},
        }
        second.fetch_pr = mock.Mock(return_value=make_pr(comments=[c1, c2]))
        code, out = self._run_poll(second)
        self.assertEqual(code, 0)
        self.assertNotIn("Old comment", out)
        self.assertIn("comment from bob: New comment", out)

    def test_no_required_checks_excludes_known_review_bots_from_ci_gate(self) -> None:
        """With no required checks and no --gating-bots, known review-bot checks (failing or pending)
        must not fail or block green/ready, and their summary comments must be filtered."""
        for until in ("green", "ready"):
            for bot_bucket in ("fail", "pending"):
                with self.subTest(until=until, bot_bucket=bot_bucket):
                    watcher = self.mod.Watcher("acme/widget", 42, until, 5)
                    watcher.required = set()
                    checks = {
                        "ci": make_check("ci", "pass"),
                        "Macroscope - Correctness Check": make_check(
                            "Macroscope - Correctness Check",
                            bot_bucket,
                            link="https://macro/1",
                        ),
                        "Greptile Review": make_check("Greptile Review", bot_bucket, link="https://grep/1"),
                    }
                    bot_comments = [
                        {
                            "id": "c-macro",
                            "url": "https://github.com/acme/widget/pull/42#issuecomment-9",
                            "body": "Macroscope summary for abcdef1",
                            "author": {"login": "macroscope[bot]", "__typename": "Bot"},
                        },
                        {
                            "id": "c-greptile",
                            "url": "https://github.com/acme/widget/pull/42#issuecomment-10",
                            "body": "Greptile summary for abcdef1",
                            "author": {"login": "greptile-apps[bot]", "__typename": "Bot"},
                        },
                    ]
                    watcher.fetch_pr = mock.Mock(return_value=make_pr(comments=bot_comments))
                    watcher.fetch_checks = mock.Mock(return_value=checks)
                    watcher.behind = mock.Mock(return_value="")

                    # First poll stabilizes snapshot; second poll exits 0 cleanly without failing on bot checks.
                    self.assertIsNone(self._run_poll(watcher)[0])
                    watcher.baseline = False
                    code, out = self._run_poll(watcher)
                    self.assertEqual(code, 0, f"expected exit 0, got {code}: {out}")
                    self.assertIn(f"#42 {until} on abcdef1:", out)
                    self.assertNotIn("check failed: Macroscope", out)
                    self.assertNotIn("comment from macroscope", out)
                    self.assertNotIn("comment from greptile", out)

    def test_ready_with_multiple_gating_bots_waits_for_all_listed_bots(self) -> None:
        watcher = self.mod.Watcher(
            "acme/widget",
            42,
            "ready",
            5,
            gating_bots=("greptile", "macroscope"),
        )
        watcher.required = {"ci"}
        watcher.behind = mock.Mock(return_value="")

        # Poll 1 & 2: ci pass, greptile done, macroscope still pending -> must NOT exit ready yet.
        checks_one_done = {
            "ci": make_check("ci", "pass"),
            "Greptile Review": make_check("Greptile Review", "pass"),
            "Macroscope - Correctness Check": make_check("Macroscope - Correctness Check", "pending"),
        }
        watcher.fetch_pr = mock.Mock(return_value=make_pr())
        watcher.fetch_checks = mock.Mock(return_value=checks_one_done)
        self.assertIsNone(self._run_poll(watcher)[0])
        watcher.baseline = False
        code, _ = self._run_poll(watcher)
        self.assertIsNone(code, "ready must wait until every listed gating bot finishes")

        # Poll 3 & 4: macroscope also finishes -> exits 0 once snapshot stabilizes.
        checks_both_done = {
            "ci": make_check("ci", "pass"),
            "Greptile Review": make_check("Greptile Review", "pass"),
            "Macroscope - Correctness Check": make_check("Macroscope - Correctness Check", "pass"),
        }
        watcher.fetch_checks = mock.Mock(return_value=checks_both_done)
        self.assertIsNone(self._run_poll(watcher)[0])
        code, out = self._run_poll(watcher)
        self.assertEqual(code, 0)
        self.assertIn("#42 ready on abcdef1:", out)

    def test_cli_help_documents_gating_bots(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("--gating-bots", proc.stdout)
        self.assertTrue(os.access(SCRIPT_PATH, os.X_OK), "pr-wait must be executable")


if __name__ == "__main__":
    unittest.main()

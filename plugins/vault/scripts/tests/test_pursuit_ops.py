#!/usr/bin/env python3
"""TDD contract and HTTP tests for ADR-0049: surgical PURSUIT.md mutations & biogenic dip/SRI."""

from __future__ import annotations

import json
import sys
import tempfile
import textwrap
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import study_server
from study import dashboard_api as api
from study import pursuit_ops

NOW = 1_800_000_000  # 2027-01-15T08:00:00Z


def _write(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return p


SAMPLE_PURSUIT = """
---
type: pursuit
pursuit-id: "JEPA-Thesis"
status: active
# Keep this YAML comment intact!
milestones:
  - date: 2027-01-20
    event: "First weekly report"
    done: false
  - {date: 2027-01-25, event: "Literature freeze", done: false}
---

# JEPA Thesis

## Execution Checklist

- [ ] Email supervisor with draft
- [x] Register thesis title

```markdown
- [ ] Fake checkbox inside code fence must be ignored
```

Keep trailing prose intact.
"""


class TestPursuitOps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault = Path(self.tmp.name)
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".understory").mkdir()
        self.rel = "30_Academic Operations/JEPA/PURSUIT.md"
        _write(self.vault, self.rel, SAMPLE_PURSUIT)

    def tearDown(self):
        self.tmp.cleanup()

    def test_path_confinement_rejects_non_pursuit_and_traversal(self):
        _write(self.vault, "40_Journal/2027-01-15.md", "---\ntype: daily\n---\n")
        with self.assertRaises(ValueError):
            pursuit_ops.read_pursuit_detail(self.vault, "40_Journal/2027-01-15.md")
        with self.assertRaises(ValueError):
            pursuit_ops.read_pursuit_detail(self.vault, "../outside/PURSUIT.md")

    def test_read_parses_milestones_tasks_and_ignores_code_fence(self):
        detail = pursuit_ops.read_pursuit_detail(self.vault, self.rel)
        self.assertEqual(len(detail["milestones"]), 2)
        self.assertEqual(detail["milestones"][0]["event"], "First weekly report")
        self.assertEqual(detail["milestones"][1]["event"], "Literature freeze")
        self.assertFalse(detail["milestones"][0]["done"])
        self.assertEqual(len(detail["tasks"]), 2)
        self.assertEqual(detail["tasks"][0]["text"], "Email supervisor with draft")
        self.assertFalse(detail["tasks"][0]["done"])
        self.assertTrue(detail["tasks"][1]["done"])
        self.assertTrue(len(detail["file_sha256"]) >= 16)

    def test_milestone_settle_note_add_delete_preserve_comments_and_prose(self):
        d0 = pursuit_ops.read_pursuit_detail(self.vault, self.rel)
        sha0 = d0["file_sha256"]

        # Settle block milestone
        d1 = pursuit_ops.settle_milestone(self.vault, self.rel, 0, done=True, expected_sha=sha0)
        self.assertTrue(d1["milestones"][0]["done"])
        raw = (self.vault / self.rel).read_text(encoding="utf-8")
        self.assertIn("# Keep this YAML comment intact!", raw)
        self.assertIn("Keep trailing prose intact.", raw)

        # Stale SHA raises ConflictError
        with self.assertRaises(pursuit_ops.ConflictError):
            pursuit_ops.settle_milestone(self.vault, self.rel, 1, done=True, expected_sha=sha0)

        # Settle flow-style milestone + add note
        d2 = pursuit_ops.settle_milestone(self.vault, self.rel, 1, done=True, expected_sha=d1["file_sha256"])
        self.assertTrue(d2["milestones"][1]["done"])
        d3 = pursuit_ops.note_milestone(self.vault, self.rel, 0, "Sent PDF + AI declaration", expected_sha=d2["file_sha256"])
        self.assertEqual(d3["milestones"][0]["note"], "Sent PDF + AI declaration")

        # Update note & clear note
        d4 = pursuit_ops.note_milestone(self.vault, self.rel, 0, "Updated note", expected_sha=d3["file_sha256"])
        self.assertEqual(d4["milestones"][0]["note"], "Updated note")

        # Add milestone
        d5 = pursuit_ops.add_milestone(self.vault, self.rel, "2027-02-01", "Midpoint defense", note="Room 3B", expected_sha=d4["file_sha256"])
        self.assertEqual(len(d5["milestones"]), 3)
        self.assertEqual(d5["milestones"][2]["event"], "Midpoint defense")
        self.assertEqual(d5["milestones"][2]["note"], "Room 3B")

        # Delete milestones down to empty
        d6 = pursuit_ops.delete_milestone(self.vault, self.rel, 2, expected_sha=d5["file_sha256"])
        d7 = pursuit_ops.delete_milestone(self.vault, self.rel, 1, expected_sha=d6["file_sha256"])
        d8 = pursuit_ops.delete_milestone(self.vault, self.rel, 0, expected_sha=d7["file_sha256"])
        self.assertEqual(d8["milestones"], [])
        raw_end = (self.vault / self.rel).read_text(encoding="utf-8")
        self.assertIn("# Keep this YAML comment intact!", raw_end)
        self.assertIn("Keep trailing prose intact.", raw_end)

    def test_task_toggle_and_add(self):
        d0 = pursuit_ops.read_pursuit_detail(self.vault, self.rel)
        line_no = d0["tasks"][0]["line_no"]
        d1 = pursuit_ops.toggle_task(self.vault, self.rel, line_no, expected_sha=d0["file_sha256"])
        self.assertTrue(d1["tasks"][0]["done"])
        d2 = pursuit_ops.add_task(self.vault, self.rel, "Prepare ablation table", expected_sha=d1["file_sha256"])
        self.assertEqual(len(d2["tasks"]), 3)
        self.assertEqual(d2["tasks"][2]["text"], "Prepare ablation table")
        self.assertFalse(d2["tasks"][2]["done"])

    def test_http_routes_enforce_csrf_and_conflict(self):
        srv = study_server.DashboardHTTPServer(
            ("127.0.0.1", 0),
            study_server.DashboardRequestHandler,
            vault=self.vault,
            token="secret-tok",
            ui_dir=SCRIPTS_DIR / "dashboard_ui",
            fixed_now_ts=NOW,
        )
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            url_detail = f"http://127.0.0.1:{port}/api/pursuit/detail?file={urllib.parse.quote(self.rel)}"
            with urllib.request.urlopen(url_detail, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                sha = data["file_sha256"]

            # Missing CSRF -> 403
            req_bad = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/pursuit/milestone/settle",
                data=json.dumps({"file": self.rel, "index": 0, "done": True, "expected_sha": sha}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_err:
                urllib.request.urlopen(req_bad, timeout=5)
            self.assertEqual(ctx_err.exception.code, 403)

            # Valid CSRF -> 200
            req_ok = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/pursuit/milestone/settle",
                data=json.dumps({"file": self.rel, "index": 0, "done": True, "expected_sha": sha}).encode(),
                headers={"Content-Type": "application/json", "X-Dashboard-Token": "secret-tok"},
                method="POST",
            )
            with urllib.request.urlopen(req_ok, timeout=5) as resp:
                res = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(res["ok"])
                self.assertTrue(res["milestones"][0]["done"])

            # Replay stale SHA -> 409
            with self.assertRaises(urllib.error.HTTPError) as ctx_conflict:
                urllib.request.urlopen(req_ok, timeout=5)
            self.assertEqual(ctx_conflict.exception.code, 409)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_telemetry_includes_dip_pct_and_sri_fields(self):
        tel = api.get_telemetry(self.vault, NOW, days=7)
        row = tel["biogenic"]["sleep_days"][0]
        self.assertIn("dip_pct", row)
        self.assertIn("sri", row)


if __name__ == "__main__":
    unittest.main()

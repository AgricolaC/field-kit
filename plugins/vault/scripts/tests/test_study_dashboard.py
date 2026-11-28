#!/usr/bin/env python3
"""Contract and HTTP integration tests for the local Study Dashboard (ADR-0045)."""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import os
import sqlite3
import sys
import tempfile
import textwrap
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pulse_store  # noqa: E402
import study_cli  # noqa: E402
import telemetry_port  # noqa: E402
import vault_config  # noqa: E402

NOW = 1_800_000_000  # 2027-01-15T08:00:00Z


def _iso(days: int) -> str:
    return (datetime.datetime.fromtimestamp(NOW).date() + datetime.timedelta(days=days)).isoformat()


def _make_tempdir() -> tempfile.TemporaryDirectory:
    base = tempfile.gettempdir()
    if any(p.startswith(".") for p in Path(base).parts) and Path("/tmp").is_dir():
        return tempfile.TemporaryDirectory(dir="/tmp")
    return tempfile.TemporaryDirectory()


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return path


def build_dashboard_vault(root: Path, *, with_activity: bool = False) -> None:
    (root / ".obsidian").mkdir(exist_ok=True)
    (root / ".understory").mkdir(exist_ok=True)
    _write(root, "20_Concepts/Statistics/MLE.md", """
        ---
        title: Maximum Likelihood Estimation
        ---
        # Maximum Likelihood Estimation
        Choose $\\hat{\\theta} = \\arg\\max_\\theta L(\\theta)$.
        """)
    _write(root, "30_Academic Operations/GRE/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: GRE-Test
        status: active
        aliases: [GRE]
        target-date: {_iso(14)}
        covers: ["[[Vocab]]"]
        ---
        # GRE
        """)
    _write(root, "30_Academic Operations/GRE/Vocab.md", """
        # Vocab
        <!-- srs-begin: Theory::GRE-Vocab::Tier1 -->
        **Q:** Define GRE word: **laud** ($x^2 = 4$)
        **A:** praise highly ($x = \\pm 2$)
        **Q:** Define GRE word: **extol**
        **A:** praise enthusiastically
        <!-- srs-end -->
        """)
    _write(root, "30_Academic Operations/GRE/awa.html", """
        <!DOCTYPE html>
        <html><body><h1>AWA Test Applet</h1></body></html>
        """)
    _write(root, "30_Academic Operations/MSM/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: MSM-Test
        status: active
        aliases: [MSM]
        target-date: {_iso(45)}
        covers: ["[[MLE]]"]
        syllabus:
          - "[[MLE]]"
          - "Unwritten Topic A"
          - topic: "Unwritten Topic B"
            hours: 2
        ---
        # MSM
        """)
    _write(root, "30_Academic Operations/JEPA/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: JEPA-Test
        domain: academic/research
        status: active
        milestones:
          - date: {_iso(-2)}
            event: "First meeting"
            done: true
          - date: {_iso(5)}
            event: "First deliverable"
            done: false
        ---
        # JEPA
        - [x] Register thesis
        - [ ] Finish reading register
        """)
    _write(root, "30_Academic Operations/JEPA/Reading Register.md", """
        ---
        type: resource-index
        ---
        # Reading register

        ## Core
        | Source | Purpose | Status |
        |---|---|---|
        | Paper A | Foundation | 4-field-done |
        | Paper B | Dynamics | skimmed |
        | Paper C | Probing | unread |

        ## Adaptation
        | Source | Purpose | Status |
        |---|---|---|
        | Paper D | Fine-tuning | unread |

        ## Candidate additions (not assigned)
        | Source | Purpose | Status |
        |---|---|---|
        | Candidate X | Extra | 4-field-done |
        | Candidate Y | Extra | unread |
        """)
    _write(root, "60_Projects/health/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: Biogenic-Test
        domain: domain/biogenic/health
        primary-telemetry-axis: vitality
        status: active
        wake-step-target: "11:00"
        target-date: {_iso(30)}
        milestones:
          - date: {_iso(3)}
            event: "Quit date"
            done: false
        ---
        # Health
        """)
    _write(root, "40_Journal/" + _iso(0) + ".md", f"""
        ---
        date: {_iso(0)}
        study-output: Finish GRE vocab set and MLE derivation
        study-budget: 30
        actuals:
          deep: 120
          deep-modes: {{absorb: 30, generate: 60, solve: 30}}
        habits:
          sleep-anchor: false
          deep-focus: true
          physical-movement: true
          concept-synthesis: false
        biometrics:
          wake-time: "12:30"
          sleep-duration-hours: 7.5
        ---
        # Daily
        """)
    _write(root, ".understory/vault_config.json", json.dumps({
        "study": {
            "sort-deck": "Theory::GRE-Vocab",
        },
        "dashboard": {
            "port": 47321,
            "applets": [
                {
                    "id": "gre-awa",
                    "title": "GRE AWA Studio",
                    "path": "30_Academic Operations/GRE/awa.html",
                    "pursuit": "GRE-Test",
                    "mode": "iframe",
                }
            ],
        },
    }, indent=2))
    # Sync cards and concepts into srs.sqlite
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = study_cli.main(["sync", "--vault", str(root), "--now", str(NOW), "--json"])
    assert rc == 0
    if with_activity:
        pulse_store.initialize(root)


class VaultConfigDashboardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self._tmp.name)
        (self.vault / ".understory").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_neutral_defaults_include_dashboard_section(self):
        cfg = vault_config.load(self.vault)
        self.assertIn("dashboard", cfg)
        self.assertEqual(cfg["dashboard"]["port"], 47321)
        self.assertEqual(cfg["dashboard"]["applets"], [])

    def test_valid_dashboard_applets_load_cleanly(self):
        _write(self.vault, ".understory/vault_config.json", json.dumps({
            "dashboard": {
                "port": 48000,
                "applets": [
                    {"id": "gre-awa", "title": "AWA", "path": "GRE/awa.html", "pursuit": "GRE", "mode": "iframe"}
                ],
            }
        }))
        cfg = vault_config.load(self.vault)
        self.assertEqual(cfg["dashboard"]["port"], 48000)
        self.assertEqual(len(cfg["dashboard"]["applets"]), 1)

    def test_rejects_invalid_port_traversal_and_duplicate_ids(self):
        bad_configs = [
            {"dashboard": {"port": 80}},
            {"dashboard": {"port": True}},
            {"dashboard": {"applets": [{"id": "bad", "title": "X", "path": "../etc/passwd"}]}},
            {"dashboard": {"applets": [{"id": "bad", "title": "X", "path": "/etc/passwd"}]}},
            {"dashboard": {"applets": [{"id": "BAD ID", "title": "X", "path": "a.html"}]}},
            {"dashboard": {"applets": [
                {"id": "dup", "title": "A", "path": "a.html"},
                {"id": "dup", "title": "B", "path": "b.html"},
            ]}},
            {"dashboard": {"applets": [{"id": "ok", "title": "A", "path": "a.html", "mode": "popup"}]}},
        ]
        for raw in bad_configs:
            _write(self.vault, ".understory/vault_config.json", json.dumps(raw))
            with self.assertRaises(ValueError, msg=f"expected ValueError for {raw}"):
                vault_config.load(self.vault)


class TelemetryPortPointTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self._tmp.name)
        (self.vault / ".understory").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_record_point_missing_activity_store_returns_unrecorded(self):
        res = telemetry_port.record_point(
            self.vault, NOW, "hard_work_start", source="dashboard",
            payload={"pursuit": "GRE-Test"}, external_key="dashboard:pomo:t1:hard_work_start",
        )
        self.assertFalse(res["recorded"])
        self.assertEqual(res["reason"], "activity_store_missing")

    def test_record_point_writes_idempotently_to_activity_store(self):
        pulse_store.initialize(self.vault)
        r1 = telemetry_port.record_point(
            self.vault, NOW, "hard_work_start", source="dashboard",
            payload={"pursuit": "GRE-Test", "planned_minutes": 25},
            external_key="dashboard:pomo:t1:hard_work_start",
        )
        r2 = telemetry_port.record_point(
            self.vault, NOW, "hard_work_start", source="dashboard",
            payload={"pursuit": "GRE-Test", "planned_minutes": 25},
            external_key="dashboard:pomo:t1:hard_work_start",
        )
        self.assertTrue(r1["recorded"])
        self.assertTrue(r2["recorded"])
        with sqlite3.connect(self.vault / ".understory/activity.sqlite") as conn:
            rows = conn.execute(
                "SELECT source, event_kind, external_key FROM point_events"
            ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0], ("dashboard", "hard_work_start", "dashboard:pomo:t1:hard_work_start"))


class DashboardApiContractTests(unittest.TestCase):
    def setUp(self):
        self._tmp = _make_tempdir()
        self.vault = Path(self._tmp.name)
        build_dashboard_vault(self.vault, with_activity=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_overview_is_strictly_read_only(self):
        from study import dashboard_api

        before = dashboard_api.get_overview(self.vault, NOW)
        self.assertEqual(before["today"], _iso(0))
        self.assertEqual(before["study_output"], "Finish GRE vocab set and MLE derivation")
        self.assertTrue(len(before["pursuits"]) >= 2)
        self.assertIn("radar", before)
        self.assertIn("weak_points", before)
        self.assertIn("budget", before)

        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            radar_rows = conn.execute("SELECT COUNT(*) FROM study_radar_log").fetchone()[0]
            sess_rows = conn.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0]
        self.assertEqual(radar_rows, 0, "GET overview must never write to study_radar_log")
        self.assertEqual(sess_rows, 0, "GET overview must never persist a session")

    def test_overview_filters_by_pursuit(self):
        from study import dashboard_api

        filtered = dashboard_api.get_overview(self.vault, NOW, pursuit="GRE-Test")
        pids = {c["pursuit_id"] for c in filtered["radar"]["checkpoints"]}
        self.assertEqual(pids, {"GRE-Test"})

    def test_readiness_returns_daily_trajectory(self):
        from study import dashboard_api

        res = dashboard_api.get_readiness(self.vault, NOW, pursuit="GRE-Test", days=7)
        self.assertEqual(res["pursuit_id"], "GRE-Test")
        self.assertTrue(len(res["checkpoints"]) >= 1)
        pts = res["checkpoints"][0]["readiness"]
        self.assertEqual(len(pts), 8)  # today + 7 days inclusive

    def test_review_and_relearn_log_exact_adr0044_windows(self):
        from study import dashboard_api

        started = dashboard_api.start_session(self.vault, NOW, mode="auto")
        sid = started["session_id"]
        card_slots = [
            s for b in started["bundles"] for s in b["slots"]
            if s["kind"] == "card" and s["status"] == "open"
        ]
        self.assertTrue(len(card_slots) >= 1)
        cid = card_slots[0]["card_id"]

        ans = dashboard_api.submit_review_answer(
            self.vault, NOW + 12, session_id=sid, card_id=cid,
            rating=1, latency_ms=4200, active_ms=9800, rubric="review",
        )
        self.assertEqual(ans["rating"], 1)
        self.assertEqual(ans["status"], "committed")
        self.assertIsNotNone(ans["review_id"])

        relearn = dashboard_api.submit_relearn(
            self.vault, NOW + 25, session_id=sid, card_id=cid,
            duration_ms=6100, outcome="got",
        )
        self.assertTrue(relearn["recorded"])

        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            rev = conn.execute(
                "SELECT rating, review_latency_ms FROM srs_reviews WHERE review_id = ?",
                (ans["review_id"],),
            ).fetchone()
            acts = conn.execute(
                "SELECT kind, duration_ms, outcome, review_id FROM study_activity WHERE session_id = ? ORDER BY activity_id",
                (sid,),
            ).fetchall()
        self.assertEqual(rev, (1, 4200))
        self.assertEqual(acts, [
            ("review", 9800, None, ans["review_id"]),
            ("relearn", 6100, "got", None),
        ])

        finished = dashboard_api.finish_session(self.vault, NOW + 30, session_id=sid)
        self.assertEqual(finished["session_id"], sid)
        self.assertGreater(finished["day"]["minutes"], 0.0)

    def test_telemetry_returns_7_days_and_degrades_without_activity_db(self):
        from study import dashboard_api

        # Stamp a vault note mtime inside today's window so container_actuals_window exercises edit attribution
        note = self.vault / "20_Concepts/Statistics/MLE.md"
        os.utime(note, (NOW - 300, NOW - 300))

        res = dashboard_api.get_telemetry(self.vault, NOW, days=7)
        self.assertEqual(len(res["days"]), 7)
        self.assertEqual(res["days"][-1]["date"], _iso(0))
        self.assertIsNotNone(res["days"][-1]["span_actuals"])

        # Remove activity.sqlite and verify clean fallback
        (self.vault / ".understory/activity.sqlite").unlink()
        res2 = dashboard_api.get_telemetry(self.vault, NOW, days=7)
        self.assertEqual(len(res2["days"]), 7)
        self.assertIsNone(res2["days"][-1]["span_actuals"])

    def test_progress_syllabus_maturity_leeches_non_exam_and_generation_telemetry(self):
        from study import dashboard_api

        # Give one GRE card lapses > 0 and stability in consolidated band to exercise maturity + leeches
        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            cards = conn.execute(
                "SELECT card_id FROM srs_cards WHERE kind = 'card' ORDER BY card_id"
            ).fetchall()
            self.assertEqual(len(cards), 2)
            conn.execute(
                "UPDATE srs_cards SET state = 1, reps = 3, lapses = 3, stability = 1.5, difficulty = 8.2 WHERE card_id = ?",
                (cards[0][0],),
            )
            conn.execute(
                "UPDATE srs_cards SET state = 2, reps = 5, lapses = 0, stability = 30.0, difficulty = 4.0 WHERE card_id = ?",
                (cards[1][0],),
            )
            conn.commit()

        # Populate a minimal read-only gre_telemetry.sqlite to verify zero-import exam ability reading
        with sqlite3.connect(self.vault / ".understory/gre_telemetry.sqlite") as gconn:
            gconn.execute("""
                CREATE TABLE ability_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT NOT NULL,
                    theta REAL NOT NULL,
                    se REAL NOT NULL,
                    scaled_score INTEGER,
                    created_at INTEGER NOT NULL
                )
            """)
            gconn.execute("""
                CREATE TABLE section_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT NOT NULL,
                    raw_score INTEGER,
                    scaled_score INTEGER,
                    created_at INTEGER NOT NULL
                )
            """)
            gconn.execute(
                "INSERT INTO ability_history (domain, theta, se, scaled_score, created_at) VALUES ('quant', 1.4, 0.22, 167, ?)",
                (NOW - 3600,),
            )
            gconn.execute(
                "INSERT INTO section_runs (domain, raw_score, scaled_score, created_at) VALUES ('quant', 24, 167, ?)",
                (NOW - 3600,),
            )
            gconn.commit()

        ov = dashboard_api.get_overview(self.vault, NOW)
        by_pid = {p["pursuit_id"]: p for p in ov["pursuit_progress"]}

        # #1 Syllabus coverage on MSM-Test (1 covered + 2 gaps = 3 total)
        msm = by_pid["MSM-Test"]
        self.assertEqual(msm["syllabus"], {"total": 3, "covered": 1, "gaps": 2})

        # #2 4-stage Maturity funnel on GRE-Test (1 fragile + 1 consolidated = 2)
        gre = by_pid["GRE-Test"]
        self.assertEqual(gre["maturity"]["total"], 2)
        self.assertEqual(gre["maturity"]["fragile"], 1)
        self.assertEqual(gre["maturity"]["consolidated"], 1)
        self.assertEqual(gre["maturity"]["unseen"], 0)

        # #3 High-lapse leeches surfaced even without 20_Concepts links
        leeches = ov["weak_points"]["leeches"]
        self.assertEqual(len(leeches), 1)
        self.assertEqual(leeches[0]["card_id"], cards[0][0])
        self.assertEqual(leeches[0]["lapses"], 3)

        # Non-exam pursuits: JEPA milestones + markdown actions + Reading Register, Biogenic wake-step-target
        jepa = by_pid["JEPA-Test"]
        self.assertEqual(jepa["kind"], "deliverable")
        self.assertEqual(jepa["milestones"]["total"], 2)
        self.assertEqual(jepa["milestones"]["done"], 1)
        self.assertEqual(jepa["actions"], {"total": 2, "done": 1})
        self.assertEqual(
            jepa["reading_register"],
            {
                "file": "30_Academic Operations/JEPA/Reading Register.md",
                "total": 4,
                "done": 1,
                "skimmed": 1,
                "unread": 2,
                "other": 0,
                "papers_reviewed": 1,
                "touched": 2,
            },
        )
        self.assertIsNone(gre["reading_register"])

        bio = by_pid["Biogenic-Test"]
        self.assertEqual(bio["kind"], "biogenic")
        self.assertEqual(bio["wake_step_target"], "11:00")

        # #4 Exam ability + Deep generation + Biogenic telemetry
        tel = dashboard_api.get_telemetry(self.vault, NOW, days=7)
        gen = tel["deep_generation"]
        self.assertEqual(gen["absorb"], 30.0)
        self.assertEqual(gen["generate"], 60.0)
        self.assertEqual(gen["solve"], 30.0)
        self.assertAlmostEqual(gen["generation_ratio"], 0.75, places=3)

        self.assertEqual(tel["biogenic"]["wake_step_target"], "11:00")
        self.assertEqual(tel["biogenic"]["habits"]["deep-focus"]["done"], 1)
        self.assertEqual(tel["biogenic"]["sleep_days"][-1]["wake_time"], "12:30")

        exam = tel["exam_ability"]
        self.assertTrue(exam["db_present"])
        self.assertEqual(exam["section_runs_count"], 1)
        self.assertEqual(exam["latest_by_domain"]["quant"]["scaled_score"], 167)


class StudyServerHttpTests(unittest.TestCase):
    def setUp(self):
        self._tmp = _make_tempdir()
        self.vault = Path(self._tmp.name)
        build_dashboard_vault(self.vault, with_activity=True)
        import study_server

        self.server, self.token = study_server.create_server(
            self.vault, host="127.0.0.1", port=0, now_ts=NOW
        )
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self._thread.join(timeout=3)
        self._tmp.cleanup()

    def _req(self, path: str, *, method: str = "GET", body=None, headers=None):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, dict(resp.headers), resp.read()
        except urllib.error.HTTPError as err:
            return err.code, dict(err.headers), err.read()

    def test_refuses_non_loopback_host(self):
        import study_server

        with self.assertRaises(ValueError):
            study_server.create_server(self.vault, host="0.0.0.0", port=0)

    def test_index_and_overview_get(self):
        status, _, raw = self._req("/")
        self.assertEqual(status, 200)
        html = raw.decode("utf-8")
        self.assertIn(f'content="{self.token}"', html)

        status, _, raw = self._req("/api/overview")
        self.assertEqual(status, 200)
        payload = json.loads(raw)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["today"], _iso(0))

    def test_post_enforces_csrf_token_and_origin(self):
        # Missing token
        s1, _, _ = self._req("/api/weights/confirm", method="POST", body={})
        self.assertEqual(s1, 403)
        # Wrong token
        s2, _, _ = self._req(
            "/api/weights/confirm", method="POST", body={},
            headers={"X-Dashboard-Token": "wrong"},
        )
        self.assertEqual(s2, 403)
        # Cross-origin
        s3, _, _ = self._req(
            "/api/weights/confirm", method="POST", body={},
            headers={"X-Dashboard-Token": self.token, "Origin": "https://evil.example"},
        )
        self.assertEqual(s3, 403)
        # Valid token + loopback origin
        s4, _, raw4 = self._req(
            "/api/weights/confirm", method="POST", body={},
            headers={"X-Dashboard-Token": self.token, "Origin": self.base},
        )
        self.assertEqual(s4, 200)
        self.assertTrue(json.loads(raw4)["ok"])

    def test_end_to_end_review_and_pomodoro_over_http(self):
        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        s, _, raw = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        self.assertEqual(s, 200)
        sess = json.loads(raw)
        cid = next(sl["card_id"] for b in sess["bundles"] for sl in b["slots"] if sl["kind"] == "card")

        s, _, raw = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sess["session_id"], "card_id": cid, "rating": 3, "latency_ms": 2100, "active_ms": 5000},
        )
        self.assertEqual(s, 200)
        self.assertEqual(json.loads(raw)["rating"], 3)

        s, _, raw = self._req(
            "/api/pomodoro/event", method="POST", headers=hdrs,
            body={"kind": "hard_work_start", "pursuit": "GRE-Test", "planned_minutes": 25, "timer_id": "abc"},
        )
        self.assertEqual(s, 200)
        self.assertTrue(json.loads(raw)["recorded"])

    def test_applet_serving_and_path_confinement(self):
        status, headers, raw = self._req("/applets/gre-awa")
        self.assertEqual(status, 200)
        self.assertIn(b"AWA Test Applet", raw)
        csp = {k.lower(): v for k, v in headers.items()}.get("content-security-policy", "")
        self.assertIn("frame-ancestors 'self'", csp)

        status_missing, _, _ = self._req("/applets/unknown")
        self.assertEqual(status_missing, 404)

        status_trav, _, _ = self._req("/applets/../../etc/passwd")
        self.assertIn(status_trav, (400, 404))

        # Symlink escape test
        outside = Path(tempfile.mkstemp(suffix=".html")[1])
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        outside.write_text("<html>secret</html>", encoding="utf-8")
        escape_link = self.vault / "30_Academic Operations/GRE/escape.html"
        escape_link.symlink_to(outside)
        _write(self.vault, ".understory/vault_config.json", json.dumps({
            "dashboard": {
                "applets": [{"id": "escape", "title": "Esc", "path": "30_Academic Operations/GRE/escape.html"}]
            }
        }))
        status_esc, _, _ = self._req("/applets/escape")
        self.assertEqual(status_esc, 403)

    def test_static_assets_sort_sync_why_and_override_over_http(self):
        # Static assets & MIME types
        for asset, expected_mime in [
            ("/app.js", "application/javascript"),
            ("/styles/tokens.css", "text/css"),
            ("/vendor/katex/katex.min.js", "application/javascript"),
            ("/vendor/fonts/newsreader-latin-400-normal.woff2", "font/woff2"),
        ]:
            st_code, hdrs, data = self._req(asset)
            self.assertEqual(st_code, 200, asset)
            self.assertGreater(len(data), 100, asset)
            ctype = {k.lower(): v for k, v in hdrs.items()}.get("content-type", "")
            self.assertIn(expected_mime, ctype)

        # Ensure [hidden] overrides author display:flex rules (why drawer, review rail, notice bar)
        st_base, _, base_css = self._req("/styles/base.css")
        self.assertEqual(st_base, 200)
        self.assertIn("[hidden]", base_css.decode("utf-8"))
        self.assertIn("display: none !important", base_css.decode("utf-8"))

        # Static path traversal rejected
        s_bad, _, _ = self._req("/../study_cli.py")
        self.assertEqual(s_bad, 404)

        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        # Sync endpoint
        s_sync, _, raw_sync = self._req("/api/sync", method="POST", body={}, headers=hdrs)
        self.assertEqual(s_sync, 200)
        self.assertTrue(json.loads(raw_sync)["ok"])

        # Sort pass + why endpoint
        s_sort, _, raw_sort = self._req("/api/session/start", method="POST", body={"mode": "sort"}, headers=hdrs)
        self.assertEqual(s_sort, 200)
        sort_sess = json.loads(raw_sort)
        cid = sort_sess["bundles"][0]["slots"][0]["card_id"]

        s_why, _, raw_why = self._req(f"/api/why?item={cid}")
        self.assertEqual(s_why, 200)
        self.assertIn("score", json.loads(raw_why))

        s_ans, _, _ = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sort_sess["session_id"], "card_id": cid, "rating": 4, "latency_ms": 900, "rubric": "sort"},
        )
        self.assertEqual(s_ans, 200)

        # Pending grade override over HTTP
        from srs.db import SpacedRepetitionStore
        from study import sessions as ss

        store = SpacedRepetitionStore(vault_root=self.vault)
        auto_res = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        auto_sess = json.loads(auto_res[2])
        auto_cid = auto_sess["bundles"][0]["slots"][0]["card_id"]
        pending_gid = ss.record_grade(
            store, session_id=auto_sess["session_id"], card_id=auto_cid,
            grader="self", rating=2, rationale="test", rubric="review",
            latency_ms=1000, now_ts=NOW, commit=False,
        )
        s_ov, _, raw_ov = self._req(
            "/api/grade/override", method="POST", headers=hdrs,
            body={"grade_id": pending_gid, "rating": 4, "note": "actually easy"},
        )
        self.assertEqual(s_ov, 200)
        ov_data = json.loads(raw_ov)
        self.assertEqual(ov_data["rating"], 4)
        self.assertEqual(ov_data["supersedes"], pending_gid)

    def test_rejects_dns_rebinding_host_header(self):
        # Raw HTTP connection so we can override Host header accurately
        import http.client

        for path in ("/", "/api/overview"):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            conn.putrequest("GET", path, skip_host=True)
            conn.putheader("Host", f"attacker.example:{self.port}")
            conn.endheaders()
            resp = conn.getresponse()
            body = resp.read()
            conn.close()
            self.assertEqual(resp.status, 403, f"expected 403 for Host rebinding on {path}, got {resp.status}: {body}")

    def test_double_submit_returns_409_and_commits_once(self):
        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        _, _, raw = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        sess = json.loads(raw)
        sid = sess["session_id"]
        cid = next(sl["card_id"] for b in sess["bundles"] for sl in b["slots"] if sl["kind"] == "card")

        s1, _, _ = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sid, "card_id": cid, "rating": 3, "latency_ms": 1500, "active_ms": 4000},
        )
        self.assertEqual(s1, 200)

        s2, _, raw2 = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sid, "card_id": cid, "rating": 4, "latency_ms": 900, "active_ms": 2000},
        )
        self.assertEqual(s2, 409)
        self.assertFalse(json.loads(raw2)["ok"])

        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            revs = conn.execute("SELECT COUNT(*) FROM srs_reviews WHERE card_id = ?", (cid,)).fetchone()[0]
            acts = conn.execute(
                "SELECT COUNT(*) FROM study_activity WHERE session_id = ? AND card_id = ? AND kind = 'review'",
                (sid, cid),
            ).fetchone()[0]
        self.assertEqual(revs, 1)
        self.assertEqual(acts, 1)

    def test_bad_field_types_return_400_not_500(self):
        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        s1, _, _ = self._req(
            "/api/session/start", method="POST", headers=hdrs,
            body={"mode": "sort", "limit": "x"},
        )
        self.assertEqual(s1, 400)

        _, _, raw = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        sess = json.loads(raw)
        cid = next(sl["card_id"] for b in sess["bundles"] for sl in b["slots"] if sl["kind"] == "card")
        s2, _, _ = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sess["session_id"], "card_id": cid, "rating": 3, "latency_ms": None},
        )
        self.assertEqual(s2, 400)

    def test_pomodoro_dashboard_events_excluded_from_off_pc_spans_and_heartbeat_spans(self):
        import day_evidence

        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        # Open a Telegram off-PC span, then fire dashboard Pomodoro start+done inside it
        pulse_store.point(self.vault, NOW - 1800, "hard_work_start", source="telegram_button", external_key="telegram:tg1:start")
        s1, _, _ = self._req(
            "/api/pomodoro/event", method="POST", headers=hdrs,
            body={"kind": "hard_work_start", "pursuit": "GRE-Test", "planned_minutes": 25, "timer_id": "p1"},
        )
        s2, _, _ = self._req(
            "/api/pomodoro/event", method="POST", headers=hdrs,
            body={"kind": "done", "pursuit": "GRE-Test", "planned_minutes": 25, "timer_id": "p1"},
        )
        self.assertEqual(s1, 200)
        self.assertEqual(s2, 200)
        pulse_store.point(self.vault, NOW + 600, "done", source="telegram_button", external_key="telegram:tg1:done")

        snap = pulse_store.snapshot(self.vault)
        spans = day_evidence.off_pc_spans(snap["point_events"])
        # Only the Telegram span (NOW-1800 -> NOW+600) is counted; dashboard Pomodoro did not close it or add a span.
        self.assertEqual(len(spans), 1)
        self.assertEqual((spans[0]["start"], spans[0]["end"]), (NOW - 1800, NOW + 600))
        self.assertEqual(len(snap["heartbeat_spans"]), 0)

    def test_dashboard_pomodoro_never_disarms_con_slow_start(self):
        import day_evidence

        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        wake_ts = NOW - 5 * 3600
        pulse_store.point(self.vault, wake_ts, "awake", source="telegram_button", external_key="telegram:w1:awake")
        # Fire a dashboard Pomodoro start 10 minutes after waking (well inside 4h window)
        self.server.fixed_now_ts = wake_ts + 600
        s1, _, _ = self._req(
            "/api/pomodoro/event", method="POST", headers=hdrs,
            body={"kind": "hard_work_start", "pursuit": "GRE-Test", "planned_minutes": 25, "timer_id": "slow1"},
        )
        self.assertEqual(s1, 200)
        self.server.fixed_now_ts = NOW

        day_iso = datetime.datetime.fromtimestamp(wake_ts).date().isoformat()
        ev = day_evidence.compile_evidence(self.vault, day_iso, day_iso, as_of=NOW)
        codes = [c["id"] for c in ev["contradictions"]]
        self.assertIn("CON_SLOW_START", codes)

    def test_concurrent_double_submit_serializes_to_200_and_409(self):
        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        _, _, raw = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        sess = json.loads(raw)
        sid = sess["session_id"]
        cid = next(sl["card_id"] for b in sess["bundles"] for sl in b["slots"] if sl["kind"] == "card")

        barrier = threading.Barrier(2)
        statuses = []

        def worker():
            barrier.wait()
            code, _, _ = self._req(
                "/api/review/answer", method="POST", headers=hdrs,
                body={"session_id": sid, "card_id": cid, "rating": 3, "latency_ms": 1100, "active_ms": 2200},
            )
            statuses.append(code)

        t1 = threading.Thread(target=worker)
        t2 = threading.Thread(target=worker)
        t1.start(); t2.start()
        t1.join(timeout=5); t2.join(timeout=5)
        self.assertEqual(sorted(statuses), [200, 409])

        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            revs = conn.execute("SELECT COUNT(*) FROM srs_reviews WHERE card_id = ?", (cid,)).fetchone()[0]
        self.assertEqual(revs, 1)

    def test_committed_grade_override_over_http_replays_in_place(self):
        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        _, _, raw = self._req("/api/session/start", method="POST", body={"mode": "auto"}, headers=hdrs)
        sess = json.loads(raw)
        sid = sess["session_id"]
        cid = next(sl["card_id"] for b in sess["bundles"] for sl in b["slots"] if sl["kind"] == "card")

        s1, _, raw1 = self._req(
            "/api/review/answer", method="POST", headers=hdrs,
            body={"session_id": sid, "card_id": cid, "rating": 1, "latency_ms": 1200, "active_ms": 3000},
        )
        self.assertEqual(s1, 200)
        gid = json.loads(raw1)["grade_id"]

        s2, _, raw2 = self._req(
            "/api/grade/override", method="POST", headers=hdrs,
            body={"grade_id": gid, "rating": 3, "note": "fixed typo"},
        )
        self.assertEqual(s2, 200)
        self.assertEqual(json.loads(raw2)["rating"], 3)

        with sqlite3.connect(self.vault / ".understory/srs.sqlite") as conn:
            revs = conn.execute("SELECT rating FROM srs_reviews WHERE card_id = ?", (cid,)).fetchall()
        self.assertEqual(revs, [(3,)])

    def test_degrades_cleanly_when_telemetry_unavailable(self):
        from unittest import mock

        hdrs = {"X-Dashboard-Token": self.token, "Origin": self.base}
        with mock.patch.object(telemetry_port, "available", return_value=False):
            s_ov, _, raw_ov = self._req("/api/overview")
            self.assertEqual(s_ov, 200)
            self.assertFalse(json.loads(raw_ov)["telemetry_available"])

            s_tel, _, raw_tel = self._req("/api/telemetry?days=7")
            self.assertEqual(s_tel, 200)
            tel = json.loads(raw_tel)
            self.assertEqual(len(tel["days"]), 7)
            self.assertFalse(tel["telemetry_available"])

            s_pomo, _, raw_pomo = self._req(
                "/api/pomodoro/event", method="POST", headers=hdrs,
                body={"kind": "hard_work_start", "timer_id": "notel"},
            )
            self.assertEqual(s_pomo, 200)
            self.assertFalse(json.loads(raw_pomo)["recorded"])
            self.assertEqual(json.loads(raw_pomo)["reason"], "telemetry_unavailable")


if __name__ == "__main__":
    unittest.main()

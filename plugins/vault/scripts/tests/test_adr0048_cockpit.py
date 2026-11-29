#!/usr/bin/env python3
"""TDD contract tests for ADR-0048: subfolder AGENTS.md hygiene, pursuit discovery,
effort-telemetry opt-out, /api/health, and the 5-item Daily Cockpit API."""

from __future__ import annotations

import datetime
import json
import sys
import tempfile
import textwrap
import threading
import unittest
import urllib.request
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import day_boundary
import day_evidence
import study_server
import vault_config
from study import dashboard_api as api
from study import store as study_store

NOW = 1_800_000_000  # 2027-01-15T08:00:00Z


def _day(offset: int) -> str:
    return (datetime.datetime.fromtimestamp(NOW).date() + datetime.timedelta(days=offset)).isoformat()


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return path


class TestSubfolderAgentsHygiene(unittest.TestCase):
    def test_is_concept_note_ignores_agents_and_claude_md(self):
        self.assertFalse(study_store.is_concept_note("20_Concepts/AGENTS.md", {}))
        self.assertFalse(study_store.is_concept_note("20_Concepts/AI/CLAUDE.md", {}))
        self.assertTrue(study_store.is_concept_note("20_Concepts/Math/Bayes.md", {}))

    def test_day_evidence_treats_subfolder_agents_as_build_not_knowledge(self):
        self.assertTrue(day_evidence.is_build("20_Concepts/AGENTS.md"))
        self.assertTrue(day_evidence.is_build("50_Personal/AGENTS.md"))
        self.assertTrue(day_evidence.is_build("30_Academic Operations/CLAUDE.md"))
        self.assertFalse(day_evidence.is_knowledge("20_Concepts/AGENTS.md"))
        self.assertTrue(day_evidence.is_knowledge("20_Concepts/Math/Bayes.md"))


class TestDayBoundaryADR0048(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault = Path(self.tmp.name)
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".understory").mkdir()
        (self.vault / "40_Journal").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_discover_active_pursuits_reads_pursuit_frontmatter_only(self):
        _write(self.vault, "30_Academic Operations/ECAI/PURSUIT.md", """
            ---
            type: pursuit
            pursuit-id: PoliTO-ECAI-2026
            domain: academic/study
            status: active
            seasonal-role: focal
            target-date: 2027-02-15
            ---
            # ECAI
            """)
        _write(self.vault, "60_Projects/health/PURSUIT.md", """
            ---
            type: pursuit
            pursuit-id: Biogenic-Health-Architecture
            domain: domain/biogenic/health
            status: active
            seasonal-role: floor
            ---
            # Health
            """)
        _write(self.vault, "30_Academic Operations/GRE/PURSUIT.md", """
            ---
            type: pursuit
            pursuit-id: GRE-General-2026
            domain: academic/gre
            status: paused
            target-date: 2026-11-27
            ---
            # GRE
            """)
        # No 00_Life_Atlas.md at all -> discovers focal pursuits only (excludes floor & paused)
        rows = day_boundary.DayBoundaryEngine.discover_active_pursuits(self.vault)
        self.assertEqual(len(rows), 1)
        self.assertIn("PoliTO-ECAI-2026", rows[0])
        self.assertNotIn("Biogenic-Health-Architecture", rows[0])
        self.assertNotIn("GRE-General-2026", rows[0])

    def test_scaffold_omits_effort_telemetry_when_disabled_in_vault_config(self):
        (self.vault / ".understory" / "vault_config.json").write_text(
            json.dumps({"cockpit": {"include-effort-telemetry": False}}),
            encoding="utf-8",
        )
        cfg = vault_config.load(self.vault)
        self.assertFalse(cfg["cockpit"]["include-effort-telemetry"])
        res = day_boundary.DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2027-01-15",
            wake_time="08:30",
        )
        text = Path(res["path"]).read_text(encoding="utf-8")
        self.assertNotIn("effort-telemetry:", text)
        self.assertNotIn("## 4. Effort Telemetry", text)
        self.assertIn("Chassis Floors", text)


class TestFiveItemCockpitAndHealth(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.vault = Path(self.tmp.name)
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".understory").mkdir()
        _write(self.vault, "60_Projects/health/PURSUIT.md", """
            ---
            type: pursuit
            pursuit-id: Biogenic-Health-Architecture
            status: active
            wake-step-target: "10:00"
            ---
            # Health
            """)
        _write(self.vault, "30_Academic Operations/ECAI/PURSUIT.md", f"""
            ---
            type: pursuit
            pursuit-id: PoliTO-ECAI-2026
            status: active
            target-date: {_day(25)}
            milestones:
              - date: {_day(4)}
                event: "ECAI HW1 Delivery"
                done: false
              - date: {_day(18)}
                event: "Far Future Exam"
                done: false
            ---
            # ECAI
            """)
        _write(self.vault, "30_Academic Operations/GRE/PURSUIT.md", f"""
            ---
            type: pursuit
            pursuit-id: GRE-General-2026
            status: paused
            target-date: {_day(2)}
            ---
            # GRE
            """)
        # 3 consecutive trailing days with sleep-anchor broken, physical-movement only broken 2 days
        for offset, sleep_ok, move_ok in ((-3, False, True), (-2, False, False), (-1, False, False)):
            _write(self.vault, f"40_Journal/{_day(offset)}.md", f"""
                ---
                type: daily-cockpit
                date: {_day(offset)}
                status: frozen
                biometrics:
                  wake-time: "12:15"
                  sleep-duration-hours: 6.5
                habits:
                  sleep-anchor: {str(sleep_ok).lower()}
                  physical-movement: {str(move_ok).lower()}
                ---
                """)
        _write(self.vault, f"40_Journal/{_day(0)}.md", f"""
            ---
            type: daily-cockpit
            date: {_day(0)}
            status: active
            day-profile: study
            day-load: cruise
            study-output: "Finish ECAI HW1 report"
            biometrics:
              wake-time: "09:45"
              sleep-duration-hours: 7.4
            ---
            """)

    def tearDown(self):
        self.tmp.cleanup()

    def test_overview_includes_five_item_cockpit(self):
        ov = api.get_overview(self.vault, NOW)
        self.assertIn("cockpit", ov)
        c = ov["cockpit"]
        for key in ("study_output", "hard_deadlines_14d", "broken_floors_3d", "mode_budget", "biogenic_readiness"):
            self.assertIn(key, c)

        # 1. study_output
        self.assertEqual(c["study_output"]["text"], "Finish ECAI HW1 report")

        # 2. hard_deadlines_14d: includes ECAI HW1 (4d), excludes Far Future (18d) and paused GRE (2d)
        titles = [d["title"] for d in c["hard_deadlines_14d"]]
        self.assertIn("ECAI HW1 Delivery", titles)
        self.assertNotIn("Far Future Exam", titles)
        self.assertFalse(any("GRE" in d["pursuit_id"] for d in c["hard_deadlines_14d"]))

        # 3. broken_floors_3d: sleep-anchor broken 3 consecutive days, physical-movement only 2
        broken_ids = [b["id"] for b in c["broken_floors_3d"]]
        self.assertIn("sleep-anchor", broken_ids)
        self.assertNotIn("physical-movement", broken_ids)

        # 4. mode_budget
        mb = c["mode_budget"]
        self.assertEqual(mb["profile"], "study")
        self.assertEqual(mb["load"], "cruise")
        self.assertIn("deep", mb["containers"])
        self.assertIn("retrieval", mb["containers"])
        self.assertGreater(mb["study_minimum"], 0)

        # 5. biogenic_readiness
        br = c["biogenic_readiness"]
        self.assertEqual(br["wake_step_target"], "10:00")
        self.assertEqual(br["latest_wake_time"], "09:45")
        self.assertAlmostEqual(br["latest_sleep_hours"], 7.4, places=1)

        # 6. Paused GRE is frozen out of overview pursuits, pursuit_progress, and telemetry exam_ability
        self.assertNotIn("GRE-General-2026", [p["pursuit_id"] for p in ov["pursuits"]])
        self.assertNotIn("GRE-General-2026", [p["pursuit_id"] for p in ov["pursuit_progress"]])
        tel = api.get_telemetry(self.vault, NOW, days=7)
        self.assertFalse(tel["exam_ability"]["active"])
        self.assertEqual(tel["exam_ability"]["simulations"], [])
        self.assertIn("hr_min_bpm", tel["biogenic"]["sleep_days"][0])
        self.assertIn("rmssd_ms", tel["biogenic"]["sleep_days"][0])

    def test_cockpit_and_telemetry_fall_back_to_biometrics_sqlite_when_note_missing(self):
        import sqlite3
        import biometrics_nights as bn

        today_iso = _day(0)
        # Remove today's journal note so wake-time and sleep-duration-hours must come from biometrics.sqlite
        (self.vault / f"40_Journal/{today_iso}.md").unlink()
        onset_ms = int(datetime.datetime.fromisoformat(f"{today_iso}T01:30:00").timestamp() * 1000)
        wake_ms = int(datetime.datetime.fromisoformat(f"{today_iso}T09:15:00").timestamp() * 1000)
        db = bn.db_path(self.vault)
        db.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db))
        try:
            conn.executescript(bn.NIGHT_SLEEP_SQL + bn.NIGHT_PHYSIOLOGY_SQL)
            conn.execute(
                "INSERT INTO night_sleep (onset_ts_ms, wake_ts_ms, waking_day, total_sleep_min, efficiency, sri, algo_version, source_hash) "
                "VALUES (?, ?, ?, ?, ?, ?, '2', 'h')",
                (onset_ms, wake_ms, today_iso, 420.0, 0.923, 81.4),
            )
            conn.execute(
                "INSERT INTO night_physiology (onset_ts_ms, hr_min_bpm, hr_mean_bpm, dip_pct, rmssd_ms, beats_total, beats_kept, rejected_share, algo_version, source_hash) "
                "VALUES (?, ?, ?, ?, ?, 12000, 11400, 0.05, '2', 'h')",
                (onset_ms, 45.6, 52.1, 27.3, 64.2),
            )
            conn.commit()
        finally:
            conn.close()

        ov = api.get_overview(self.vault, NOW)
        br = ov["cockpit"]["biogenic_readiness"]
        self.assertEqual(br["latest_wake_time"], "09:15")
        self.assertEqual(br["latest_sleep_hours"], 7.0)
        self.assertEqual(br["sleep_efficiency"], 0.923)
        self.assertEqual(br["hr_min_3d"], [{"date": today_iso, "bpm": 45.6}])
        self.assertEqual(br["rmssd_3d"], [{"date": today_iso, "ms": 64.2}])

        tel = api.get_telemetry(self.vault, NOW, days=3)
        today_row = next(s for s in tel["biogenic"]["sleep_days"] if s["date"] == today_iso)
        self.assertEqual(today_row["wake_time"], "09:15")
        self.assertEqual(today_row["sleep_hours"], 7.0)
        self.assertEqual(today_row["efficiency"], 0.923)
        self.assertEqual(today_row["hr_min_bpm"], 45.6)
        self.assertEqual(today_row["rmssd_ms"], 64.2)
        self.assertEqual(today_row["dip_pct"], 27.3)
        self.assertEqual(today_row["sri"], 81.4)

    def test_applets_flags_paused_pursuit_applets(self):
        _write(self.vault, "30_Academic Operations/GRE/awa.html", "<html><body>AWA</body></html>")
        (self.vault / ".understory" / "vault_config.json").write_text(
            json.dumps({
                "dashboard": {
                    "applets": [
                        {"id": "gre-awa", "title": "GRE AWA Studio", "path": "30_Academic Operations/GRE/awa.html", "pursuit": "GRE-General-2026"},
                    ]
                }
            }),
            encoding="utf-8",
        )
        res = api.get_applets(self.vault)
        self.assertEqual(len(res["applets"]), 1)
        self.assertTrue(res["applets"][0]["paused"])

    def test_server_api_health_endpoint(self):
        srv = study_server.DashboardHTTPServer(
            ("127.0.0.1", 0),
            study_server.DashboardRequestHandler,
            vault=self.vault,
            token="test-token",
            ui_dir=SCRIPTS_DIR / "dashboard_ui",
            fixed_now_ts=NOW,
        )
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["status"], "healthy")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()

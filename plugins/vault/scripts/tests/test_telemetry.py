#!/usr/bin/env python3
"""
test_telemetry.py —— Unit tests for Narrative Recall & Calibrated Telemetry Engine.

Tests:
1. SQLite migration & table creation (daily_summary, effort_telemetry, indices, cascades).
2. Frontmatter parsing of biometrics, habits (including oral-hygiene), effort-telemetry.
3. Backward compatibility: older notes lacking biometrics or oral-hygiene parse cleanly.
4. Idempotent upsert into telemetry.sqlite.
5. Inferred baseline computation logic from biometrics, habits, and narrative recall text.
6. 7-day and 30-day moving averages and habit adherence stats calculation.
7. Pearson correlation coefficients calculation.
8. Compact JSON dump (< 50 tokens).
9. Three-phase day_boundary integration (scaffold_today, midday_pulse, seal_debrief).
"""

import json
import math
import shutil
import sqlite3
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

# Add scripts directory to sys.path
SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import day_boundary
import telemetry_sync


class TestTelemetrySchema(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_schema_")
        self.db_path = Path(self.tmp_dir) / "telemetry.sqlite"

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_migration_creates_tables_and_indices(self):
        telemetry_sync.ensure_schema(self.db_path)
        self.assertTrue(self.db_path.exists())

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check daily_summary columns
        cursor.execute("PRAGMA table_info(daily_summary);")
        cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("date", cols)
        self.assertIn("status", cols)
        self.assertIn("wake_time", cols)
        self.assertIn("sleep_time", cols)
        self.assertIn("sleep_duration_hours", cols)
        self.assertIn("sleep_quality", cols)
        self.assertIn("sleep_anchor", cols)
        self.assertIn("deep_focus", cols)
        self.assertIn("physical_movement", cols)
        self.assertIn("concept_synthesis", cols)
        self.assertIn("oral_hygiene", cols)
        self.assertIn("updated_at", cols)

        # Check effort_telemetry columns
        cursor.execute("PRAGMA table_info(effort_telemetry);")
        effort_cols = {row[1]: row[2] for row in cursor.fetchall()}
        self.assertIn("id", effort_cols)
        self.assertIn("date", effort_cols)
        self.assertIn("dimension", effort_cols)
        self.assertIn("score", effort_cols)
        self.assertIn("proof", effort_cols)
        self.assertIn("inferred_baseline", effort_cols)

        # Check indices
        cursor.execute("PRAGMA index_list(effort_telemetry);")
        indices = [row[1] for row in cursor.fetchall()]
        self.assertTrue(any("date" in idx.lower() for idx in indices))
        self.assertTrue(any("dimension" in idx.lower() for idx in indices))

        conn.close()

    def test_foreign_key_cascade(self):
        telemetry_sync.ensure_schema(self.db_path)
        conn = telemetry_sync.get_connection(self.db_path)
        conn.execute("INSERT INTO daily_summary (date, status, sleep_anchor, deep_focus, physical_movement, concept_synthesis, oral_hygiene) VALUES ('2026-09-30', 'active', 1, 1, 1, 0, 1)")
        conn.execute("INSERT INTO effort_telemetry (date, dimension, score, proof) VALUES ('2026-09-30', 'vitality', 8, 'Good sleep')")
        conn.commit()

        # Verify insertion
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM effort_telemetry WHERE date = '2026-09-30'")
        self.assertEqual(cur.fetchone()[0], 1)

        # Delete from daily_summary and verify cascade
        conn.execute("DELETE FROM daily_summary WHERE date = '2026-09-30'")
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM effort_telemetry WHERE date = '2026-09-30'")
        self.assertEqual(cur.fetchone()[0], 0)
        conn.close()


class TestFrontmatterParsing(unittest.TestCase):
    def test_parse_modern_daily_note(self):
        content = """---
type: daily-cockpit
date: 2026-09-30
status: active

biometrics:
  wake-time: "07:30"
  sleep-time: "23:15"
  sleep-duration-hours: 8.25
  sleep-quality: 90

habits:
  sleep-anchor: true
  deep-focus: true
  physical-movement: true
  concept-synthesis: false
  oral-hygiene: true

effort-telemetry:
  vitality:
    score: 8
    proof: "8.25h deep sleep, morning run, clean whole-food meal."
  intellectual-depth:
    score: 9
    proof: "Solved complex Rasch equating proof independently."
  strategic-agency:
    score: 7
    proof: "Handled carabinieri filing in person."
  character-integrity:
    score: 8
    proof: "Honored morning study block without distraction."
  relational-presence:
    score: 8
    proof: "Cooked lunch and walked with partner unhurried."
  attentional-slack:
    score: 7
    proof: "1.5h offline reading buffer preserved."
---

# Daily Cockpit — 2026-09-30

## 1. Morning Intake & Somatic Ground Truth
- **Waking Time**: 07:30

## 2. Mid-Day Pulse Calibration
- **Deliverables So Far**: Completed derivation.

## 3. Daily Narrative & Operational Recall
- Wrestled with mathematical model of item response theory unassisted.
- Completed 5km Zone-2 run and had whole-food lunch with salmon and salad.
- Visited police station to file lost document report.
- Spent calm evening reading fiction offline.

## 4. Catholic Effort Telemetry
- Vitality: 8
"""
        parsed = telemetry_sync.parse_daily_note(content, fallback_date="2026-09-30")
        self.assertEqual(parsed["date"], "2026-09-30")
        self.assertEqual(parsed["status"], "active")
        self.assertEqual(parsed["wake_time"], "07:30")
        self.assertEqual(parsed["sleep_time"], "23:15")
        self.assertEqual(parsed["sleep_duration_hours"], 8.25)
        self.assertEqual(parsed["sleep_quality"], 90)

        # Habits
        self.assertEqual(parsed["habits"]["sleep_anchor"], 1)
        self.assertEqual(parsed["habits"]["deep_focus"], 1)
        self.assertEqual(parsed["habits"]["physical_movement"], 1)
        self.assertEqual(parsed["habits"]["concept_synthesis"], 0)
        self.assertEqual(parsed["habits"]["oral_hygiene"], 1)

        # Effort Telemetry
        self.assertEqual(parsed["effort_telemetry"]["vitality"]["score"], 8)
        self.assertIn("8.25h deep sleep", parsed["effort_telemetry"]["vitality"]["proof"])
        self.assertEqual(parsed["effort_telemetry"]["intellectual-depth"]["score"], 9)

        # Narrative Recall
        self.assertIn("Wrestled with mathematical model", parsed["narrative_recall"])
        self.assertIn("Zone-2 run", parsed["narrative_recall"])

    def test_backward_compatibility_older_notes(self):
        # Older note lacking biometrics and oral-hygiene, with inline comments
        content = """---
type: daily-cockpit
date: 2026-09-29
status: frozen

habits:
  sleep-anchor: false       # Wake anchor slipped to 12:50
  deep-focus: true         # >= 3h study
  physical-movement: false  # Zero transit
  concept-synthesis: false

effort-telemetry:
  vitality:
    score: 2
    proof: "Woke at 12:50; zero food water fast; 2 joints."
  intellectual-depth:
    score: 7
    proof: "Spark RDD lineage analysis done."
---

# Daily Cockpit — 2026-09-29
## 1. Biological Ground Truth
- Woke at 12:50.
"""
        parsed = telemetry_sync.parse_daily_note(content, fallback_date="2026-09-29")
        self.assertEqual(parsed["date"], "2026-09-29")
        self.assertEqual(parsed["status"], "frozen")
        self.assertIsNone(parsed["wake_time"])
        self.assertIsNone(parsed["sleep_time"])
        self.assertIsNone(parsed["sleep_duration_hours"])
        self.assertIsNone(parsed["sleep_quality"])

        # Habits
        self.assertEqual(parsed["habits"]["sleep_anchor"], 0)
        self.assertEqual(parsed["habits"]["deep_focus"], 1)
        self.assertEqual(parsed["habits"]["physical_movement"], 0)
        self.assertEqual(parsed["habits"]["concept_synthesis"], 0)
        self.assertEqual(parsed["habits"]["oral_hygiene"], 0)  # Defaulted safely

        # Effort
        self.assertEqual(parsed["effort_telemetry"]["vitality"]["score"], 2)
        self.assertEqual(parsed["effort_telemetry"]["intellectual-depth"]["score"], 7)


class TestTelemetrySync(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_sync_")
        self.vault = Path(self.tmp_dir)
        (self.vault / ".obsidian").mkdir()
        (self.vault / "40_Journal").mkdir()
        (self.vault / ".understory").mkdir()
        self.db_path = self.vault / ".understory" / "telemetry.sqlite"

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_idempotent_sync(self):
        # Create two notes
        note1 = self.vault / "40_Journal" / "2026-09-28.md"
        note1.write_text("""---
type: daily-cockpit
date: 2026-09-28
status: frozen
habits:
  sleep-anchor: true
  deep-focus: true
  physical-movement: true
  concept-synthesis: false
  oral-hygiene: true
effort-telemetry:
  vitality:
    score: 8
    proof: "Restful sleep"
---
""", encoding="utf-8")

        note2 = self.vault / "40_Journal" / "2026-09-29.md"
        note2.write_text("""---
type: daily-cockpit
date: 2026-09-29
status: frozen
biometrics:
  wake-time: "12:50"
  sleep-duration-hours: 5.5
  sleep-quality: 50
habits:
  sleep-anchor: false
  deep-focus: true
  physical-movement: false
  concept-synthesis: false
  oral-hygiene: false
effort-telemetry:
  vitality:
    score: 2
    proof: "Fasting, depleted"
---
""", encoding="utf-8")

        # First sync
        stats1 = telemetry_sync.sync_vault(self.vault, self.db_path)
        self.assertEqual(stats1["notes_synced"], 2)

        conn = telemetry_sync.get_connection(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM daily_summary")
        self.assertEqual(cur.fetchone()[0], 2)
        cur.execute("SELECT COUNT(*) FROM effort_telemetry")
        self.assertEqual(cur.fetchone()[0], 2)

        # Second sync (idempotency check)
        stats2 = telemetry_sync.sync_vault(self.vault, self.db_path)
        self.assertEqual(stats2["notes_synced"], 2)

        cur.execute("SELECT COUNT(*) FROM daily_summary")
        self.assertEqual(cur.fetchone()[0], 2)
        cur.execute("SELECT COUNT(*) FROM effort_telemetry")
        self.assertEqual(cur.fetchone()[0], 2)

        # Check values
        cur.execute("SELECT wake_time, sleep_duration_hours, oral_hygiene FROM daily_summary WHERE date = '2026-09-29'")
        row = cur.fetchone()
        self.assertEqual(row[0], "12:50")
        self.assertEqual(row[1], 5.5)
        self.assertEqual(row[2], 0)

        conn.close()


class TestBaselineInference(unittest.TestCase):
    def test_infer_vitality_crisis(self):
        note = """---
type: daily-cockpit
date: 2026-09-29
status: frozen
biometrics:
  wake-time: "12:50"
  sleep-duration-hours: 4.5
  sleep-quality: 40
habits:
  sleep-anchor: false
  deep-focus: true
  physical-movement: false
  concept-synthesis: false
  oral-hygiene: false
---

## 3. Daily Narrative & Operational Recall
Woke up exhausted at 12:50. Full day water fast, zero calories consumed. Smoked 2 joints and stayed indoors all day.
"""
        res = telemetry_sync.infer_baselines_from_content(note, "2026-09-29")
        vitality = res["vitality"]
        # Sleep < 5h, water fast, substance, immobility -> anti-cope rule caps score at <= 4
        self.assertLessEqual(vitality["score"], 4)
        self.assertIn("vitality", vitality["dimension"])
        self.assertTrue(len(vitality["proof"]) > 0)

    def test_infer_vitality_strong(self):
        note = """---
type: daily-cockpit
date: 2026-09-30
status: active
biometrics:
  wake-time: "07:30"
  sleep-duration-hours: 8.5
  sleep-quality: 88
habits:
  sleep-anchor: true
  deep-focus: true
  physical-movement: true
  concept-synthesis: false
  oral-hygiene: true
---

## 3. Daily Narrative & Operational Recall
Woke up energized with morning sun. 40m Zone-2 aerobic run around campus. Ate two clean whole-food meals with salmon and vegetables. Full hydration and dental hygiene completed.
"""
        res = telemetry_sync.infer_baselines_from_content(note, "2026-09-30")
        vitality = res["vitality"]
        self.assertGreaterEqual(vitality["score"], 7)
        self.assertIn("8.5h", vitality["proof"])

    def test_infer_intellectual_depth_unassisted(self):
        note = """---
type: daily-cockpit
date: 2026-09-30
status: active
habits:
  deep-focus: true
  concept-synthesis: true
---

## 3. Daily Narrative & Operational Recall
Derived the Rasch model marginal maximum likelihood estimator by hand on paper unassisted. Solved 15 hard GRE quant geometry questions under timed conditions without consulting solutions.
"""
        res = telemetry_sync.infer_baselines_from_content(note, "2026-09-30")
        depth = res["intellectual-depth"]
        self.assertGreaterEqual(depth["score"], 7)
        self.assertTrue(len(depth["proof"]) > 0)

    def test_infer_strategic_agency_direct(self):
        note = """---
type: daily-cockpit
date: 2026-09-30
status: active
---

## 3. Daily Narrative & Operational Recall
Confronted the missing document bureaucracy directly. Went in-person to Questura and Poste Italiane, obtained the duplicate yellow kit, and settled the filing with the clerk.
"""
        res = telemetry_sync.infer_baselines_from_content(note, "2026-09-30")
        agency = res["strategic-agency"]
        self.assertGreaterEqual(agency["score"], 7)
        self.assertIn("in-person", agency["proof"].lower())


class TestStatsAndCorrelations(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_stats_")
        self.db_path = Path(self.tmp_dir) / "telemetry.sqlite"
        telemetry_sync.ensure_schema(self.db_path)

        conn = telemetry_sync.get_connection(self.db_path)
        base_date = date(2026, 9, 1)
        for i in range(14):
            dt_str = (base_date + timedelta(days=i)).isoformat()
            sleep_h = 7.0 + (i % 3) * 0.5   # 7.0, 7.5, 8.0
            sleep_q = 70 + (i % 3) * 10     # 70, 80, 90
            anchor = 1 if i % 2 == 0 else 0
            focus = 1 if i % 3 != 0 else 0
            move = 1 if i % 2 == 0 else 0
            synth = 1 if i % 4 == 0 else 0
            oral = 1
            vit_score = int(6 + (i % 3))     # 6, 7, 8
            depth_score = 8 if focus else 4

            conn.execute("""
                INSERT INTO daily_summary (
                    date, status, wake_time, sleep_duration_hours, sleep_quality,
                    sleep_anchor, deep_focus, physical_movement, concept_synthesis, oral_hygiene
                ) VALUES (?, 'frozen', '08:00', ?, ?, ?, ?, ?, ?, ?)
            """, (dt_str, sleep_h, sleep_q, anchor, focus, move, synth, oral))

            conn.execute("""
                INSERT INTO effort_telemetry (date, dimension, score, proof)
                VALUES (?, 'vitality', ?, 'Vit proof')
            """, (dt_str, vit_score))

            conn.execute("""
                INSERT INTO effort_telemetry (date, dimension, score, proof)
                VALUES (?, 'intellectual-depth', ?, 'Depth proof')
            """, (dt_str, depth_score))

        conn.commit()
        conn.close()

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_moving_averages_stats(self):
        stats = telemetry_sync.compute_stats(self.db_path, ref_date="2026-09-14")
        self.assertIn("7d", stats)
        self.assertIn("30d", stats)

        # 7d vitality avg
        self.assertGreater(stats["7d"]["vitality_avg"], 5.0)
        self.assertGreater(stats["7d"]["sleep_duration_avg"], 6.5)
        self.assertGreater(stats["7d"]["sleep_quality_avg"], 60.0)
        self.assertEqual(stats["7d"]["habits"]["oral_hygiene"], 1.0)

    def test_correlations(self):
        corrs = telemetry_sync.compute_correlations(self.db_path)
        self.assertTrue(len(corrs) >= 3)
        # Deep focus vs intellectual depth should be strongly positive
        depth_corr = next((c for c in corrs if c["pair"] == "deep_focus vs intellectual-depth"), None)
        self.assertIsNotNone(depth_corr)
        self.assertGreater(depth_corr["r"], 0.8)

    def test_compact_json_format(self):
        json_str = telemetry_sync.export_compact_json(self.db_path, days=7, ref_date="2026-09-14")
        data = json.loads(json_str)
        self.assertEqual(data["days"], 7)
        self.assertIn("vitality_avg", data)
        self.assertIn("habits", data)
        # Token economy check: string should be very concise
        self.assertLess(len(json_str), 300)


class TestDayBoundaryCadence(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_day_cadence_")
        self.vault = Path(self.tmp_dir)
        (self.vault / ".obsidian").mkdir()
        (self.vault / "40_Journal").mkdir()
        (self.vault / ".understory").mkdir()
        # The owner's effort heading is vault config; this file also runs in the vault, where
        # vault_config.migrate_owner_defaults has no owner_defaults.json, so write it directly.
        (self.vault / ".understory" / "vault_config.json").write_text(
            json.dumps({"cockpit": {"effort-heading": "Catholic Effort Telemetry"}}), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_three_phase_day_boundary_lifecycle(self):
        # 1. Morning intake
        intake_res = day_boundary.DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-09-30",
            wake_time="07:45",
            sleep_duration_hours=8.0,
            sleep_quality=85,
            nutrition_plan="Clean eggs, sourdough, and espresso",
            transit_whereabouts="Campus library at 10:00",
            midday_target="Finish Section 3 derivations",
        )
        self.assertEqual(intake_res["status"], "active")
        cockpit_path = Path(intake_res["path"])
        content = cockpit_path.read_text(encoding="utf-8")

        # Verify zones
        self.assertIn("## 1. Morning Intake & Somatic Ground Truth", content)
        self.assertIn("## 2. Mid-Day Pulse Calibration", content)
        self.assertIn("## 3. Daily Narrative & Operational Recall", content)
        self.assertIn("## 4. Catholic Effort Telemetry", content)
        self.assertIn("oral-hygiene: null", content)
        self.assertIn("07:45", content)
        self.assertIn("Clean eggs, sourdough, and espresso", content)

        # 2. Mid-Day Pulse
        pulse_res = day_boundary.DayBoundaryEngine.midday_pulse(
            vault=self.vault,
            target_date="2026-09-30",
            deliverables_done="Section 3 derivations complete on paper",
            energy_check="High focus, posture good",
            afternoon_mode="Campus library solo desk",
        )
        self.assertEqual(pulse_res["status"], "updated")
        content_after_pulse = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("Section 3 derivations complete on paper", content_after_pulse)
        self.assertIn("Campus library solo desk", content_after_pulse)

        # 3. Evening Debrief
        recall_bullets = (
            "- Completed 20 GRE Quant problems independently.\n"
            "- 45m run around Valentino park; had clean dinner.\n"
            "- Attentive evening with partner without phone distractions.\n"
            "- Night dental care and skin routine completed."
        )
        debrief_res = day_boundary.DayBoundaryEngine.seal_debrief(
            vault=self.vault,
            target_date="2026-09-30",
            completed="All planned modules and sprint goals hit",
            learnings="Derivations take 20% longer than estimated",
            recall_text=recall_bullets,
            scores={
                "vitality": 8,
                "intellectual-depth": 8,
                "strategic-agency": 7,
                "character-integrity": 9,
                "relational-presence": 8,
                "attentional-slack": 7,
            },
            proofs={
                "vitality": "8h sleep, 45m run, clean whole foods, dental care done.",
                "intellectual-depth": "20 GRE quant problems solved unassisted.",
            },
            tomorrow_wake="07:30",
            tomorrow_goal="Launch Telemetry Projection Engine",
            auto_sync=True,
        )
        self.assertEqual(debrief_res["status"], "frozen")
        content_sealed = cockpit_path.read_text(encoding="utf-8")
        self.assertIn("status: frozen", content_sealed)
        self.assertIn("Completed 20 GRE Quant problems independently", content_sealed)
        self.assertIn("8h sleep, 45m run", content_sealed)

        # Verify automatic telemetry sync
        db_path = self.vault / ".understory" / "telemetry.sqlite"
        self.assertTrue(db_path.exists())
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT status, wake_time, sleep_duration_hours FROM daily_summary WHERE date = '2026-09-30'")
        row = cur.fetchone()
        self.assertEqual(row[0], "frozen")
        self.assertEqual(row[1], "07:45")
        self.assertEqual(row[2], 8.0)

        cur.execute("SELECT score, proof FROM effort_telemetry WHERE date = '2026-09-30' AND dimension = 'vitality'")
        eff_row = cur.fetchone()
        self.assertEqual(eff_row[0], 8)
        self.assertIn("45m run", eff_row[1])
        conn.close()

    def test_latex_and_escape_sequence_safety(self):
        """Verifies that mathematical LaTeX syntax and backslashes in proofs do not break re.sub."""
        # 1. Scaffold note
        day_boundary.DayBoundaryEngine.scaffold_today(
            vault=self.vault,
            target_date="2026-10-01",
            force=True,
        )
        cockpit_path = self.vault / "40_Journal" / "2026-10-01.md"

        # 2. Midday pulse with LaTeX math
        day_boundary.DayBoundaryEngine.midday_pulse(
            vault=self.vault,
            target_date="2026-10-01",
            deliverables_done=r"Derived \sum_{i=1}^n \theta_i x_i on scratch paper",
            energy_check=r"Focus steady at \alpha = 0.05",
            afternoon_mode=r"Path \Users\berk\test",
        )
        content_pulse = cockpit_path.read_text(encoding="utf-8")
        self.assertIn(r"\sum_{i=1}^n \theta_i x_i", content_pulse)
        self.assertIn(r"\alpha = 0.05", content_pulse)

        # 3. Seal debrief with LaTeX in proof and recall text
        day_boundary.DayBoundaryEngine.seal_debrief(
            vault=self.vault,
            target_date="2026-10-01",
            completed=r"Proved convergence \lim_{t \to \infty} \sigma(t) = 1",
            learnings=r"Avoid \bad\escape syntax traps",
            recall_text=r"- Proved \theta \sim \mathcal{N}(0, \sigma^2) bounds.",
            scores={"intellectual-depth": 9},
            proofs={"intellectual-depth": r"Derived \sum w_i x_i and \theta bounds unassisted."},
            auto_sync=True,
        )
        content_sealed = cockpit_path.read_text(encoding="utf-8")
        self.assertIn(r"\sum w_i x_i and \theta bounds unassisted.", content_sealed)
        self.assertIn(r"\theta \sim \mathcal{N}(0, \sigma^2)", content_sealed)


if __name__ == "__main__":
    unittest.main()

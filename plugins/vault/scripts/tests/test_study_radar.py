#!/usr/bin/env python3
"""
test_study_radar.py —— Unit tests for the study radar engine.
"""

import dataclasses
import datetime
import json
import sqlite3
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
for _p in (SCRIPTS_DIR, SCRIPTS_DIR / "srs"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from srs.db import SpacedRepetitionStore
from srs.fsrs import FSRS
from study.agenda import Agenda, Checkpoint, NoteIndex
from study.params import DEFAULT_PARAMS, StudyParams
from study.types import Item
import study.radar as radar


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


class TestStudyRadar(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.vault = Path(self.temp_dir.name)
        (self.vault / ".obsidian").mkdir()
        (self.vault / ".understory").mkdir()
        self.ref_date = datetime.date(2026, 11, 3)
        self.now_ts = int(
            datetime.datetime(2026, 11, 3, 12, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_syllabus(self):
        index = NoteIndex(
            file_paths={
                "20_Concepts/Machine Learning/PAC.md",
                "20_Concepts/Math/Random Projections.md",
            },
            dir_paths=set(),
        )
        fm = {
            "syllabus": [
                "[[PAC]]",                          # String resolving
                "[[Unknown Topic]]",                 # String unresolved (gap)
                {"topic": "Conjugate priors", "hours": 2.0},  # Dict gap with custom hours
                {"topic": "JL Lemma", "note": "[[Random Projections]]"},  # Dict covered
                {"topic": "Missing Note", "note": "[[Does Not Exist]]"},   # Dict gap
            ]
        }
        parsed = radar.parse_syllabus(fm, index)
        self.assertEqual(len(parsed), 5)

        # 1. String resolved
        self.assertEqual(parsed[0]["topic"], "PAC")
        self.assertEqual(parsed[0]["note"], "20_Concepts/Machine Learning/PAC.md")
        self.assertIsNone(parsed[0]["hours"])

        # 2. String unresolved gap
        self.assertEqual(parsed[1]["topic"], "Unknown Topic")
        self.assertIsNone(parsed[1]["note"])
        self.assertIsNone(parsed[1]["hours"])

        # 3. Dict gap
        self.assertEqual(parsed[2]["topic"], "Conjugate priors")
        self.assertIsNone(parsed[2]["note"])
        self.assertEqual(parsed[2]["hours"], 2.0)

        # 4. Dict covered
        self.assertEqual(parsed[3]["topic"], "JL Lemma")
        self.assertEqual(parsed[3]["note"], "20_Concepts/Math/Random Projections.md")
        self.assertIsNone(parsed[3]["hours"])

        # 5. Dict gap with bad note link
        self.assertEqual(parsed[4]["topic"], "Missing Note")
        self.assertIsNone(parsed[4]["note"])
        self.assertIsNone(parsed[4]["hours"])

        # Empty / missing syllabus
        self.assertEqual(radar.parse_syllabus({}, index), [])
        self.assertEqual(radar.parse_syllabus({"syllabus": None}, index), [])

    def test_simulation_determinism_and_monotonicity(self):
        item_new = Item(
            card_id="c_new",
            kind="card",
            doc_path="20_Concepts/MLE.md",
            deck="Theory",
            question="Q1",
            state=0,
            stability=0.0,
            difficulty=0.0,
            last_review_ts=None,
            due_ts=self.now_ts,
        )
        item_rev = Item(
            card_id="c_rev",
            kind="concept",
            doc_path="20_Concepts/MAP.md",
            deck="Concept",
            question="Q2",
            state=2,
            stability=3.0,
            difficulty=5.0,
            last_review_ts=self.now_ts - 2 * 86400,
            due_ts=self.now_ts + 86400,
        )
        horizon_ts = self.now_ts + 30 * 86400

        # Determinism
        res1 = radar.simulate_review_load([item_new, item_rev], horizon_ts, self.now_ts, DEFAULT_PARAMS, None)
        res2 = radar.simulate_review_load([item_new, item_rev], horizon_ts, self.now_ts, DEFAULT_PARAMS, None)
        self.assertEqual(res1, res2)
        self.assertIn("minutes_per_day", res1)
        self.assertIn("busiest_day", res1)
        self.assertIn("busiest_minutes", res1)
        self.assertIn("reviews", res1)

        # Monotonicity: higher target_recall => more review minutes
        params_low = StudyParams(target_recall=0.80)
        params_high = StudyParams(target_recall=0.95)
        res_low = radar.simulate_review_load([item_new, item_rev], horizon_ts, self.now_ts, params_low, None)
        res_high = radar.simulate_review_load([item_new, item_rev], horizon_ts, self.now_ts, params_high, None)
        self.assertGreaterEqual(res_high["minutes_per_day"], res_low["minutes_per_day"])
        self.assertGreater(res_high["reviews"], res_low["reviews"])

    def test_available_budget_with_gaps(self):
        _write(self.vault, "40_Journal/2026-11-03.md", "---\nstudy-budget: 60\n---\n")
        _write(self.vault, "40_Journal/2026-11-02.md", "---\nstudy-budget: 30\n---\n")
        _write(self.vault, "40_Journal/2026-11-01.md", "---\nstudy-budget: -5\n---\n")

        budget = radar.available_budget(self.vault, self.ref_date, DEFAULT_PARAMS)
        expected = (60.0 + 30.0 + 12 * 45.0) / 14.0
        self.assertAlmostEqual(budget, expected)

    def test_checkpoint_with_nothing_to_study_has_no_row(self):
        index = NoteIndex(file_paths=set(), dir_paths=set())
        cp = Checkpoint("EMPTY", "30_Academic/EMPTY/PURSUIT.md", "Empty target",
                        self.ref_date + datetime.timedelta(days=10), None, ("50_Personal/X",))
        _write(self.vault, "30_Academic/EMPTY/PURSUIT.md", "---\ntype: pursuit\npursuit-id: EMPTY\n---\n")
        res = radar.feasibility(Agenda(ref_date=self.ref_date, checkpoints=(cp,)), [], self.vault,
                                self.now_ts, DEFAULT_PARAMS, index=index)
        self.assertEqual(res["checkpoints"], [])

    def test_feasibility_status_thresholds(self):
        index = NoteIndex(file_paths=set(), dir_paths=set())
        cp = Checkpoint(
            pursuit_id="TEST",
            pursuit_path="30_Academic/TEST/PURSUIT.md",
            event="Test Target",
            start=self.ref_date + datetime.timedelta(days=10),
            end=None,
            covers=("20_Concepts/MLE.md",),
            weight=1.0,
            implicit=True,
            sector="need",
        )
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(cp,))

        # New material is compared with Deep capacity (ADR-0028): 50 min/day here.
        P = dataclasses.replace(
            DEFAULT_PARAMS,
            day_profiles={"study": {"shares": {"deep": 0.5, "retrieval": 0.5, "build": 0.0, "maintenance": 0.0},
                                    "no_new_items": False, "mode_target": None}},
            day_loads={"cruise": 100.0},
        )

        _write(self.vault, "30_Academic/TEST/PURSUIT.md",
               "---\ntype: pursuit\npursuit-id: TEST\nsyllabus:\n  - topic: Small gap\n    hours: 0.1\n---\n")
        res_green = radar.feasibility(agenda, [], self.vault, self.now_ts, P, index=index)
        self.assertEqual(res_green["checkpoints"][0]["status"], "green")
        self.assertEqual(res_green["total"]["status"], "green")

        _write(self.vault, "30_Academic/TEST/PURSUIT.md", """
---
type: pursuit
pursuit-id: TEST
syllabus:
  - topic: Gap1
    hours: 7.0
---
""")
        res_yellow = radar.feasibility(agenda, [], self.vault, self.now_ts, P, index=index)
        self.assertEqual(res_yellow["checkpoints"][0]["status"], "yellow")
        self.assertEqual(res_yellow["total"]["status"], "yellow")

        _write(self.vault, "30_Academic/TEST/PURSUIT.md", """
---
type: pursuit
pursuit-id: TEST
syllabus:
  - topic: Gap1
    hours: 10.0
---
""")
        res_red = radar.feasibility(agenda, [], self.vault, self.now_ts, P, index=index)
        self.assertEqual(res_red["checkpoints"][0]["status"], "red")
        self.assertEqual(res_red["total"]["status"], "red")

    def test_feasibility_excludes_love_checkpoints(self):
        cp_love = Checkpoint(
            pursuit_id="HOBBY",
            pursuit_path="50_Personal/HOBBY/PURSUIT.md",
            event="Hobby Target",
            start=self.ref_date + datetime.timedelta(days=10),
            end=None,
            covers=(),
            weight=1.0,
            implicit=True,
            sector="love",
        )
        agenda = Agenda(ref_date=self.ref_date, checkpoints=(cp_love,))
        res = radar.feasibility(agenda, [], self.vault, self.now_ts, DEFAULT_PARAMS)
        self.assertEqual(len(res["checkpoints"]), 0)
        self.assertEqual(res["total"]["required_min_per_day"], 0.0)

    def test_weak_points_and_suspects_ranking(self):
        store = SpacedRepetitionStore(vault_root=self.vault)
        store.init_db()

        _write(self.vault, "20_Concepts/Statistics/MLE.md", "# Maximum Likelihood\nRoot concept.\n")
        _write(self.vault, "20_Concepts/Statistics/MAP.md", "# MAP\nDepends on [[MLE|Maximum Likelihood Estimation]] and [[Bayes Law]].\n")
        _write(self.vault, "20_Concepts/Statistics/Bayes Law.md", "# Bayes\nFormula.\n")

        item_map1 = Item(
            card_id="c_map1",
            kind="card",
            doc_path="20_Concepts/Statistics/MAP.md",
            deck="Theory",
            question="What is MAP?",
            state=2,
            stability=1.0,
            difficulty=5.0,
            last_review_ts=self.now_ts,
            due_ts=self.now_ts,
            lapses=3,
            concepts=("20_Concepts/Statistics/MAP.md",),
        )
        item_map2 = Item(
            card_id="c_map2",
            kind="card",
            doc_path="20_Concepts/Statistics/MAP.md",
            deck="Theory",
            question="MAP vs MLE?",
            state=2,
            stability=1.0,
            difficulty=5.0,
            last_review_ts=self.now_ts,
            due_ts=self.now_ts,
            lapses=1,
            concepts=("20_Concepts/Statistics/MAP.md",),
        )

        with store.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS study_grades (
                    grade_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    card_id TEXT NOT NULL,
                    grader TEXT NOT NULL,
                    rating INTEGER NOT NULL,
                    verdict_json TEXT,
                    rationale TEXT NOT NULL DEFAULT '',
                    rubric TEXT NOT NULL DEFAULT '',
                    confidence REAL,
                    latency_ms INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL,
                    review_id INTEGER,
                    created_ts INTEGER NOT NULL
                );
            """)
            conn.execute(
                """INSERT INTO study_grades
                   (session_id, card_id, grader, rating, verdict_json, status, created_ts)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                ("s1", "c_map1", "agent", 1, json.dumps({"result": "wrong", "error_class": "concept", "bug_type": 2}), "committed", self.now_ts)
            )
            conn.execute(
                """INSERT INTO study_grades
                   (session_id, card_id, grader, rating, verdict_json, status, created_ts)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                ("s2", "c_map2", "agent", 2, json.dumps({"result": "partial", "error_class": "calculation"}), "committed", self.now_ts)
            )
            conn.commit()

        weak = radar.weak_points(store, [item_map1, item_map2], self.vault, self.now_ts, DEFAULT_PARAMS)
        self.assertTrue(len(weak["concepts"]) >= 1)
        top_concept = weak["concepts"][0]
        self.assertEqual(top_concept["concept"], "20_Concepts/Statistics/MAP.md")
        self.assertEqual(top_concept["lapses"], 4)
        self.assertAlmostEqual(top_concept["again_rate"], 0.5)
        self.assertEqual(top_concept["error_classes"], {"concept": 1, "calculation": 1})
        self.assertEqual(top_concept["bug_types"], {"2": 1})

        self.assertTrue(len(weak["domains"]) >= 1)
        self.assertEqual(weak["domains"][0]["domain"], "Statistics")

        suspect_map = {s["concept"]: s["count"] for s in weak["suspects"]}
        self.assertIn("20_Concepts/Statistics/MLE.md", suspect_map)
        self.assertIn("20_Concepts/Statistics/Bayes Law.md", suspect_map)
        self.assertEqual(suspect_map["20_Concepts/Statistics/MLE.md"], 2)
        self.assertEqual(suspect_map["20_Concepts/Statistics/Bayes Law.md"], 2)

    def test_log_radar_idempotence(self):
        store = SpacedRepetitionStore(vault_root=self.vault)
        store.init_db()

        rows = [
            {"pursuit_id": "GRE", "event": "GRE target", "status": "red"},
            {"pursuit_id": "ML", "event": "Exam 1", "status": "green"},
        ]
        radar.log_radar(store, self.ref_date, rows)
        with store.get_connection() as conn:
            logged = conn.execute("SELECT * FROM study_radar_log ORDER BY pursuit_id").fetchall()
        self.assertEqual(len(logged), 2)
        self.assertEqual(logged[0]["status"], "red")
        self.assertEqual(logged[1]["status"], "green")

        rows_updated = [
            {"pursuit_id": "GRE", "event": "GRE target", "status": "yellow"},
            {"pursuit_id": "ML", "event": "Exam 1", "status": "green"},
        ]
        radar.log_radar(store, self.ref_date, rows_updated)
        with store.get_connection() as conn:
            logged2 = conn.execute("SELECT * FROM study_radar_log ORDER BY pursuit_id").fetchall()
        self.assertEqual(len(logged2), 2)
        self.assertEqual(logged2[0]["status"], "yellow")
        self.assertEqual(logged2[1]["status"], "green")


if __name__ == "__main__":
    unittest.main()

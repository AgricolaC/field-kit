#!/usr/bin/env python3
"""
test_life_hq.py —— Unit tests for life_hq Local-First Life OS & Task Query Engine.
"""

import datetime
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Set up imports from parent directory
SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import life_hq


class TestLifeHQ(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="test_life_hq_")
        self.vault_path = Path(self.tmp_dir)
        self.ref_date = datetime.date(2026, 9, 28)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_cli_flags_and_time_filters(self):
        parser = life_hq.build_parser()

        # Default days is None
        args_default = parser.parse_args([])
        self.assertIsNone(args_default.days)
        self.assertEqual(life_hq.determine_time_filter(args_default), "days:14")

        # --today
        args_today = parser.parse_args(["--today"])
        self.assertEqual(life_hq.determine_time_filter(args_today), "today")

        # --tomorrow
        args_tomorrow = parser.parse_args(["--tomorrow"])
        self.assertEqual(life_hq.determine_time_filter(args_tomorrow), "tomorrow")

        # --week
        args_week = parser.parse_args(["--week"])
        self.assertEqual(life_hq.determine_time_filter(args_week), "week")

        # --days N
        args_days = parser.parse_args(["--days", "10"])
        self.assertEqual(life_hq.determine_time_filter(args_days), "days:10")

        # --days 0 (properly handled)
        args_days0 = parser.parse_args(["--days", "0"])
        self.assertEqual(args_days0.days, 0)
        self.assertEqual(life_hq.determine_time_filter(args_days0), "days:0")

        # --subject without time flag -> defaults to "all"
        args_subj = parser.parse_args(["--subject", "PoliTO"])
        self.assertEqual(life_hq.determine_time_filter(args_subj), "all")

        # --all without time flag -> defaults to "all"
        args_all = parser.parse_args(["--all"])
        self.assertEqual(life_hq.determine_time_filter(args_all), "all")

        # --subject with explicit --days 7
        args_subj_days = parser.parse_args(["--subject", "PoliTO", "--days", "7"])
        self.assertEqual(life_hq.determine_time_filter(args_subj_days), "days:7")

    def test_parse_helpers(self):
        # Dates
        self.assertEqual(life_hq.parse_date("2026-09-28"), datetime.date(2026, 9, 28))
        self.assertEqual(life_hq.parse_date(datetime.date(2026, 9, 28)), datetime.date(2026, 9, 28))
        self.assertEqual(life_hq.parse_date("2026-09-28T12:00:00"), datetime.date(2026, 9, 28))
        self.assertIsNone(life_hq.parse_date("invalid-date"))
        self.assertIsNone(life_hq.parse_date(None))

        # Birthdays
        self.assertEqual(life_hq.parse_birthday("10-02"), (10, 2))
        self.assertEqual(life_hq.parse_birthday("1995-10-02"), (10, 2))
        self.assertEqual(life_hq.parse_birthday("1995/10/02"), (10, 2))
        self.assertIsNone(life_hq.parse_birthday("not-a-bday"))

        # Next birthday calculation
        # Upcoming in current year
        self.assertEqual(
            life_hq.get_next_birthday(10, 2, datetime.date(2026, 9, 28)),
            datetime.date(2026, 10, 2),
        )
        # Same day
        self.assertEqual(
            life_hq.get_next_birthday(9, 28, datetime.date(2026, 9, 28)),
            datetime.date(2026, 9, 28),
        )
        # Already passed in current year -> next year
        self.assertEqual(
            life_hq.get_next_birthday(9, 27, datetime.date(2026, 9, 28)),
            datetime.date(2027, 9, 27),
        )
        # Feb 29 on non-leap year
        self.assertEqual(
            life_hq.get_next_birthday(2, 29, datetime.date(2026, 1, 1)),
            datetime.date(2026, 2, 28),
        )

        # Cadence parsing
        self.assertEqual(life_hq.parse_cadence_days(14), 14)
        self.assertEqual(life_hq.parse_cadence_days("14d"), 14)
        self.assertEqual(life_hq.parse_cadence_days("30"), 30)
        self.assertIsNone(life_hq.parse_cadence_days("none"))

        # Clean task text
        raw = "- [ ] Finish problem set [due:: 2026-10-01] [priority:: high] #exam"
        self.assertEqual(life_hq.clean_task_text(raw), "- [ ] Finish problem set")

    def test_resolve_note_title(self):
        # 1. Frontmatter title takes precedence
        fp = Path("/vault/60_Projects/sleep/PURSUIT.md")
        fm = {"title": "Sleep Optimization Protocol"}
        content = "# Other Title\nBody"
        self.assertEqual(life_hq.resolve_note_title(content, fm, fp), "Sleep Optimization Protocol")

        # 2. Generic frontmatter title falls back to H1
        fm_generic = {"title": "PURSUIT"}
        content_h1 = "# Sleep Architecture Stabilization\nBody"
        self.assertEqual(life_hq.resolve_note_title(content_h1, fm_generic, fp), "Sleep Architecture Stabilization")

        # 3. Generic title and generic H1 on PURSUIT.md falls back to parent dir
        content_generic_h1 = "# Status\nBody"
        self.assertEqual(life_hq.resolve_note_title(content_generic_h1, fm_generic, fp), "sleep")

        # 4. Non-PURSUIT note falls back to stem
        fp_note = Path("/vault/50_Personal/RandomNote.md")
        self.assertEqual(life_hq.resolve_note_title("Body without H1", {}, fp_note), "RandomNote")

    def test_filter_items(self):
        items = [
            {"title": "Overdue Task", "days_remaining": -3, "completed": False, "priority": "normal", "subject": "PoliTO"},
            {"title": "Today Task", "days_remaining": 0, "completed": False, "priority": "high", "subject": "PoliTO"},
            {"title": "Tomorrow Task", "days_remaining": 1, "completed": False, "priority": "normal", "subject": "Health"},
            {"title": "Week Task", "days_remaining": 5, "completed": False, "priority": "normal", "subject": "PoliTO"},
            {"title": "Future Task", "days_remaining": 12, "completed": False, "priority": "normal", "subject": "Research"},
            {"title": "Done Task", "days_remaining": 2, "completed": True, "priority": "normal", "subject": "PoliTO"},
        ]

        # time_filter = "today" (days <= 0)
        res_today = life_hq.filter_items(items, time_filter="today")
        titles_today = [i["title"] for i in res_today]
        self.assertIn("Overdue Task", titles_today)
        self.assertIn("Today Task", titles_today)
        self.assertNotIn("Tomorrow Task", titles_today)
        self.assertNotIn("Week Task", titles_today)

        # time_filter = "tomorrow" (days == 1)
        res_tomorrow = life_hq.filter_items(items, time_filter="tomorrow")
        titles_tomorrow = [i["title"] for i in res_tomorrow]
        self.assertEqual(titles_tomorrow, ["Tomorrow Task"])

        # time_filter = "week" (0 <= days <= 7)
        res_week = life_hq.filter_items(items, time_filter="week")
        titles_week = [i["title"] for i in res_week]
        self.assertNotIn("Overdue Task", titles_week)
        self.assertIn("Today Task", titles_week)
        self.assertIn("Tomorrow Task", titles_week)
        self.assertIn("Week Task", titles_week)
        self.assertNotIn("Future Task", titles_week)

        # time_filter = "days:0" (days <= 0)
        res_days0 = life_hq.filter_items(items, time_filter="days:0")
        titles_days0 = [i["title"] for i in res_days0]
        self.assertIn("Overdue Task", titles_days0)
        self.assertIn("Today Task", titles_days0)
        self.assertNotIn("Tomorrow Task", titles_days0)

        # time_filter = "days:7" (days <= 7)
        res_days7 = life_hq.filter_items(items, time_filter="days:7")
        titles_days7 = [i["title"] for i in res_days7]
        self.assertIn("Overdue Task", titles_days7)
        self.assertIn("Today Task", titles_days7)
        self.assertIn("Week Task", titles_days7)
        self.assertNotIn("Future Task", titles_days7)

        # Subject filter
        res_subj = life_hq.filter_items(items, time_filter="all", subject_filter="health")
        self.assertEqual(len(res_subj), 1)
        self.assertEqual(res_subj[0]["title"], "Tomorrow Task")

        # include_completed = True
        res_all = life_hq.filter_items(items, time_filter="all", include_completed=True)
        titles_all = [i["title"] for i in res_all]
        self.assertIn("Done Task", titles_all)

        # include_completed = False (default)
        res_no_done = life_hq.filter_items(items, time_filter="all", include_completed=False)
        titles_no_done = [i["title"] for i in res_no_done]
        self.assertNotIn("Done Task", titles_no_done)

    def test_render_markdown(self):
        items = [
            {
                "type": "task",
                "subject": "PoliTO",
                "title": "Study MapReduce",
                "days_remaining": -2,
                "completed": False,
                "file": "30_Academic Operations/PoliTO/Task.md",
                "priority": "high",
            },
            {
                "type": "task",
                "subject": "PoliTO",
                "title": "Lecture Attendance",
                "days_remaining": 0,
                "completed": False,
                "file": "30_Academic Operations/PoliTO/Lecture.md",
                "priority": "normal",
            },
            {
                "type": "deadline",
                "subject": "Health",
                "title": "Medical Visit",
                "days_remaining": 1,
                "completed": False,
                "file": "50_Personal/Health.md",
                "priority": "high",
            },
            {
                "type": "milestone",
                "subject": "Research",
                "title": "Deliverable 1",
                "date": "2026-10-05",
                "days_remaining": 7,
                "completed": False,
                "file": "60_Projects/Research/PURSUIT.md",
                "priority": "high",
            },
            {
                "type": "task",
                "subject": "PoliTO",
                "title": "Lab Exercise 1",
                "days_remaining": -5,
                "completed": True,
                "file": "30_Academic Operations/PoliTO/Lab.md",
                "priority": "normal",
            },
        ]

        md = life_hq.render_markdown(items, "2026-09-28")

        # 1. No backticks on wikilinks
        self.assertNotIn("`[[", md)
        self.assertNotIn("]]`", md)
        self.assertIn("[[30_Academic Operations/PoliTO/Task.md]]", md)

        # 2. Upcoming tasks include [[file]]
        self.assertIn("Deliverable 1 [[60_Projects/Research/PURSUIT.md]]", md)

        # 3. Completed items section present
        self.assertIn("#### ✅ Completed Items", md)
        self.assertIn("- [x] **[PoliTO]** Lab Exercise 1 [[30_Academic Operations/PoliTO/Lab.md]]", md)

        # 4. Overdue badge formatting
        self.assertIn("(2d overdue)", md)

    def test_mock_vault_scan_and_social_tether(self):
        # Create folder structure
        acad_dir = self.vault_path / "30_Academic Operations" / "PoliTO"
        pers_dir = self.vault_path / "50_Personal" / "People"
        proj_dir = self.vault_path / "60_Projects" / "sleep"
        acad_dir.mkdir(parents=True)
        pers_dir.mkdir(parents=True)
        proj_dir.mkdir(parents=True)

        # 1. Academic pursuit with benchmark and milestones
        (acad_dir / "PURSUIT.md").write_text("""---
type: pursuit
pursuit-id: PoliTO-ECAI
target-date: 2026-10-10
target-benchmark: "Grade >= 29-30L"
milestones:
  - date: 2026-10-05
    event: "HW1 Submission"
    done: false
---
# PoliTO ECAI Hub
- [ ] Task with due date [due:: 2026-09-28]
- [x] Completed task [due:: 2026-09-25]
""", encoding="utf-8")

        # 2. Sleep pursuit without target-benchmark (should not emit 'Target Benchmark: PURSUIT')
        (proj_dir / "PURSUIT.md").write_text("""---
type: pursuit
domain: biogenic
target-date: 2026-09-30
status: active
---
# Pursuit: Sleep Architecture Stabilization
Body
""", encoding="utf-8")

        # 3. Person with birthday and cadence
        (pers_dir / "Alice.md").write_text("""---
type: person
name: Alice Smith
birthday: 10-02
cadence: 14d
last-contact: 2026-09-10
---
# Alice Smith
Friend note
""", encoding="utf-8")

        # 4. Person with overdue cadence
        (pers_dir / "Bob.md").write_text("""---
type: person
name: Bob Jones
cadence: 7d
last-contact: 2026-09-15
---
# Bob Jones
Friend note
""", encoding="utf-8")

        # Scan
        data = life_hq.scan_life_hq(self.vault_path, ref_date=self.ref_date)
        items = data["items"]

        # Check title resolution & generic title prevention
        sleep_items = [i for i in items if "sleep" in i["file"].lower() and i["type"] == "deadline"]
        self.assertEqual(len(sleep_items), 1)
        self.assertEqual(sleep_items[0]["title"], "Pursuit: Sleep Architecture Stabilization")
        self.assertNotIn("Target Benchmark: PURSUIT", sleep_items[0]["title"])

        # Check benchmark resolution on ECAI
        ecai_deadlines = [i for i in items if "ecai" in i["subject"].lower() and i["type"] == "deadline"]
        self.assertEqual(len(ecai_deadlines), 1)
        self.assertEqual(ecai_deadlines[0]["title"], "Target Benchmark: Grade >= 29-30L")

        # Check social tether: Alice birthday (10-02 is in 4 days from 09-28)
        alice_bdays = [i for i in items if i["type"] == "birthday"]
        self.assertEqual(len(alice_bdays), 1)
        self.assertEqual(alice_bdays[0]["title"], "🎂 Alice Smith's Birthday")
        self.assertEqual(alice_bdays[0]["days_remaining"], 4)

        # Check social tether: Alice cadence (last-contact 09-10 + 14d = 09-24 -> 4d overdue)
        alice_social = [i for i in items if i["type"] == "social" and "Alice" in i["title"]]
        self.assertEqual(len(alice_social), 1)
        self.assertEqual(alice_social[0]["title"], "Catch up with Alice Smith")
        self.assertEqual(alice_social[0]["days_remaining"], -4)

        # Check social tether: Bob cadence (09-15 + 7d = 09-22 -> 6d overdue)
        bob_social = [i for i in items if i["type"] == "social" and "Bob" in i["title"]]
        self.assertEqual(len(bob_social), 1)
        self.assertEqual(bob_social[0]["title"], "Catch up with Bob Jones")
        self.assertEqual(bob_social[0]["days_remaining"], -6)

        # Test filtering on the scanned items
        # Today
        today_filtered = life_hq.filter_items(items, time_filter="today")
        today_titles = [i["title"] for i in today_filtered]
        self.assertIn("Task with due date", today_titles)
        self.assertIn("Catch up with Alice Smith", today_titles)  # overdue passes today

        # Tomorrow
        tomorrow_filtered = life_hq.filter_items(items, time_filter="tomorrow")
        self.assertEqual(len(tomorrow_filtered), 0)

        # Week
        week_filtered = life_hq.filter_items(items, time_filter="week")
        week_titles = [i["title"] for i in week_filtered]
        self.assertIn("Task with due date", week_titles)
        self.assertIn("Pursuit: Sleep Architecture Stabilization", week_titles)
        self.assertIn("🎂 Alice Smith's Birthday", week_titles)
        self.assertIn("HW1 Submission", week_titles)

    def test_json_output_structure(self):
        items = [
            {"title": "Sample Task", "days_remaining": 0, "completed": False, "priority": "normal", "subject": "Test", "file": "Test.md"}
        ]
        out = {
            "reference_date": "2026-09-28",
            "elapsed_ms": 1.25,
            "count": len(items),
            "items": items,
        }
        raw_json = json.dumps(out)
        parsed = json.loads(raw_json)
        self.assertEqual(parsed["reference_date"], "2026-09-28")
        self.assertEqual(parsed["count"], 1)
        self.assertEqual(parsed["items"][0]["title"], "Sample Task")

    def test_render_generative_ui_html(self):
        items = [
            {"title": "Sample Task", "days_remaining": 0, "completed": False, "priority": "normal", "subject": "Test", "file": "Test.md"},
            {"title": "Overdue Item", "days_remaining": -2, "completed": False, "priority": "high", "subject": "PoliTO", "file": "PoliTO.md"},
            {"title": "Attack </script><script>alert(1)</script>", "days_remaining": 1, "completed": False, "priority": "normal", "subject": "Security", "file": "sec.md"}
        ]
        html = life_hq.render_generative_ui_html({"items": items, "elapsed_ms": 2.14})
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js", html)
        self.assertIn("2.14ms", html)
        self.assertIn("Sample Task", html)
        self.assertIn("Overdue Item", html)
        self.assertIn("setTab('today')", html)
        self.assertIn("setTab('horizon')", html)
        self.assertIn("setTab('social')", html)
        # Verify script tag breakout prevention
        self.assertNotIn("Attack </script>", html)
        self.assertIn(r"\u003c/script>", html)
        self.assertIn("function escapeHtml(str)", html)

    def test_parser_sync_atlas_and_html(self):
        parser = life_hq.build_parser()
        args = parser.parse_args(["--sync-atlas"])
        self.assertTrue(args.sync_atlas)

        args_html = parser.parse_args(["--html"])
        self.assertTrue(args_html.html)


if __name__ == "__main__":
    unittest.main()


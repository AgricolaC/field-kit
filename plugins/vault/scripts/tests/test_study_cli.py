#!/usr/bin/env python3
"""
test_study_cli.py —— End-to-end contract for the study engine CLI.
Drives study_cli.main() against a temporary vault: sync, plan, nested request,
agent and self grading, override, commit, why, readiness, exam, sort, cockpit.
"""

import contextlib
import datetime
import io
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

import study_cli  # noqa: E402
import vault_config  # noqa: E402

NOW = 1_800_000_000  # 2027-01-15T08:00:00Z


def _iso(days: int) -> str:
    return (datetime.datetime.fromtimestamp(NOW).date() + datetime.timedelta(days=days)).isoformat()


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def build_vault(root: Path) -> None:
    (root / ".obsidian").mkdir()
    (root / ".understory").mkdir()
    # The GRE slots, sort deck and meaning-groups note are the owner's vault config.
    vault_config.migrate_owner_defaults(root, dry_run=False)
    _write(root, "20_Concepts/Statistics/MLE.md", """
        ---
        title: Maximum Likelihood Estimation
        ---
        # Maximum Likelihood Estimation
        Choose the parameter that maximises the likelihood.
        """)
    _write(root, "20_Concepts/Statistics/MAP.md", """
        # Maximum A Posteriori
        MLE with a prior.
        """)
    _write(root, "20_Concepts/00_Concepts Atlas.md", "# Atlas\n")
    _write(root, "30_Academic Operations/GRE/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: GRE-Test
        status: active
        aliases: [GRE]
        target-date: {_iso(20)}
        milestones:
          - date: {_iso(10)}
            until: {_iso(19)}
            event: GRE sitting window
            covers: ["[[Vocab]]"]
            weight: 3
        ---
        # GRE
        """)
    _write(root, "30_Academic Operations/GRE/Vocab.md", """
        # Vocab
        <!-- srs-begin: Theory::GRE-Vocab::Tier1 -->
        **Q:** Define GRE vocabulary word: **laud**
        **A:** praise highly
        **Q:** Define GRE vocabulary word: **extol**
        **A:** praise enthusiastically
        **Q:** Define GRE vocabulary word: **abound**
        **A:** exist in large numbers
        <!-- srs-end -->
        <!-- srs-begin: Theory::GRE-Quant::Invariants -->
        **Q:** If x^2 = 9, what are the possible values of x?
        **A:** 3 and -3
        <!-- srs-end -->
        """)
    _write(root, "30_Academic Operations/GRE/GRE_Meaning_Groups.md", """
        ## praise
        laud, extol
        """)
    _write(root, "30_Academic Operations/MSM/PURSUIT.md", f"""
        ---
        type: pursuit
        pursuit-id: MSM-Test
        status: active
        aliases: [MSM]
        target-date: {_iso(60)}
        covers: ["[[MLE]]"]
        ---
        # MSM
        """)
    _write(root, "30_Academic Operations/MSM/Past Exams.md", """
        # Past exams
        <!-- srs-problem-begin: MSM::Ex1 -->
        **Q:** Derive the MLE of a Bernoulli parameter from n samples. See [[MLE]].
        **A:** p-hat = (sum of x_i) / n
        <!-- srs-problem-end -->
        """)


class StudyCliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self._tmp.name)
        build_vault(self.vault)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *argv, stdin=None):
        args = [*argv, "--vault", str(self.vault), "--now", str(NOW), "--json"]
        out = io.StringIO()
        old_stdin = sys.stdin
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = study_cli.main(args)
        finally:
            sys.stdin = old_stdin
        return code, json.loads(out.getvalue())

    def db(self):
        conn = sqlite3.connect(self.vault / ".understory" / "srs.sqlite")
        conn.row_factory = sqlite3.Row
        return conn

    def test_sync_counts_each_kind(self):
        code, out = self.run_cli("sync")
        self.assertEqual(code, 0, out)
        with self.db() as conn:
            kinds = dict(conn.execute("SELECT kind, COUNT(*) FROM srs_cards GROUP BY kind").fetchall())
        self.assertEqual(kinds, {"card": 4, "concept": 2, "problem": 1})
        code, again = self.run_cli("sync")
        self.assertEqual(again["concepts"]["inserted"], 0)
        self.assertEqual(again["concepts"]["unchanged"], 2)

    def test_plan_respects_budget_and_reports_checkpoints(self):
        self.run_cli("sync")
        code, out = self.run_cli("plan", "--minutes", "5")
        self.assertEqual(code, 0, out)
        self.assertLessEqual(out["est_minutes"], 5)
        self.assertTrue(out["bundles"])
        events = {c["event"] for c in out["checkpoints"]}
        self.assertIn("GRE sitting window", events)

    def test_request_grade_override_commit_why(self):
        self.run_cli("sync")
        code, plan = self.run_cli("compose", "--mode", "request", "--anchor", "MLE",
                                  "--slots", "gre-quant,gre-verbal", "--per-slot", "1")
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["mode"], "request")
        bundle = plan["bundles"][0]
        self.assertEqual(bundle["kind"], "nested")
        roles = [s["role"] for s in bundle["slots"]]
        self.assertEqual(roles[0], "anchor")
        self.assertIn("gre-quant", roles)
        self.assertIn("gre-verbal", roles)
        anchor = bundle["slots"][0]["card_id"]
        quant = next(s["card_id"] for s in bundle["slots"] if s["role"] == "gre-quant")
        session = plan["session_id"]

        verdict = json.dumps({"result": "correct", "hints_used": 0, "latency_s": 100})
        code, g1 = self.run_cli("grade", "--session", session, "--item", anchor,
                                "--verdict", verdict, "--rationale", "clean derivation",
                                "--rubric", "concept")
        self.assertEqual(code, 0, g1)
        self.assertEqual(g1["rating"], 3)  # concept: 60 < 100 <= 180 -> Good
        self.assertEqual(g1["status"], "committed")  # each answer commits as it is graded

        code, g2 = self.run_cli("grade", "--session", session, "--item", quant, "--rating", "4")
        self.assertEqual((code, g2["grader"]), (0, "self"))

        code, ov = self.run_cli("override", "--grade", str(g1["grade_id"]), "--rating", "2",
                                "--note", "I hesitated")
        self.assertEqual(code, 0, ov)
        self.assertEqual(ov["status"], "committed")  # replayed in place, not a second review

        code, done = self.run_cli("commit", "--session", session)  # only closes the session
        self.assertEqual(code, 0, done)
        self.assertEqual(done["committed"], [])
        with self.db() as conn:
            ratings = dict(conn.execute("SELECT card_id, rating FROM srs_reviews").fetchall())
            stamps = {r[0] for r in conn.execute("SELECT review_timestamp FROM srs_reviews")}
        self.assertEqual(ratings, {anchor: 2, quant: 4})
        self.assertEqual(stamps, {NOW})

        code, why_g = self.run_cli("why", "--grade", str(ov["grade_id"]))
        self.assertIn("override of", why_g["rationale"])
        code, why_i = self.run_cli("why", "--item", anchor)
        self.assertEqual(code, 0, why_i)
        self.assertIn("evergreen", {t["label"] for t in why_i["terms"]})

        code, again = self.run_cli("override", "--grade", str(g1["grade_id"]), "--rating", "4")
        self.assertEqual((code, again["ok"]), (1, False))  # g1 is superseded by the override

    def test_agent_grade_requires_exactly_one_of_verdict_or_rating(self):
        self.run_cli("sync")
        _, plan = self.run_cli("compose", "--mode", "auto", "--minutes", "10")
        cid = plan["bundles"][0]["slots"][0]["card_id"]
        code, out = self.run_cli("grade", "--session", plan["session_id"], "--item", cid,
                                 "--rating", "3", "--verdict", '{"result": "correct"}')
        self.assertEqual((code, out["ok"]), (1, False))

    def test_exam_sets_deadline_and_stays_in_scope(self):
        self.run_cli("sync")
        code, plan = self.run_cli("compose", "--mode", "exam", "--pursuit", "MSM", "--minutes", "20")
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["deadline_ts"], NOW + 1200)
        docs = {s["doc_path"] for b in plan["bundles"] for s in b["slots"]}
        self.assertTrue(docs)
        self.assertTrue(all(d.startswith("30_Academic Operations/MSM/") or d.startswith("20_Concepts/")
                            for d in docs), docs)

    def test_readiness_and_cockpit(self):
        self.run_cli("sync")
        code, ready = self.run_cli("readiness", "--pursuit", "GRE")
        self.assertEqual(code, 0, ready)
        self.assertTrue(ready["checkpoints"])
        self.assertTrue(ready["checkpoints"][0]["readiness"])
        code, cock = self.run_cli("cockpit")
        self.assertEqual(code, 0, cock)
        self.assertTrue(cock["line"].startswith("**Study**"))
        self.assertIn("**Study**", cock["line"])

    def test_sort_pass_self_grades_and_commits(self):
        self.run_cli("sync")
        code, out = self.run_cli("sort", "--deck", "Theory::GRE-Vocab", stdin="k\nj\nq\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["tally"], {"known": 1, "unknown": 1, "skipped": 0})
        self.assertEqual(out["committed"], 2)
        with self.db() as conn:
            ratings = sorted(r[0] for r in conn.execute("SELECT rating FROM srs_reviews"))
        self.assertEqual(ratings, [1, 4])

    def test_review_grades_cards_then_leaves_concepts_for_the_agent(self):
        self.run_cli("sync")
        code, first = self.run_cli("review", stdin="\n3\n\n1\nq\n")
        self.assertEqual(code, 0, first)
        self.assertEqual((first["reviewed"]["Good"], first["reviewed"]["Again"]), (1, 1))
        self.assertEqual((first["cards_left"], first["ended"]), (2, False))

        code, sess = self.run_cli("session")
        self.assertEqual(code, 0, sess)
        self.assertEqual(sess["session_id"], first["session_id"])
        self.assertEqual((sess["open_cards"], sess["open_for_agent"]), (2, 3))

        code, second = self.run_cli("review", stdin="\n4\n\n4\n")
        self.assertEqual(second["session_id"], first["session_id"])  # same plan, not a new one
        self.assertEqual((second["cards_left"], second["ended"]), (0, False))
        with self.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM srs_reviews").fetchone()[0], 4)

    def test_daily_note_budget_output_and_weight_confirmation_reach_the_cockpit(self):
        self.run_cli("sync")
        code, cock = self.run_cli("cockpit")
        self.assertIn("default budget", cock["line"])
        self.assertIn("weights never confirmed", cock["line"])
        day = datetime.datetime.fromtimestamp(NOW).date().isoformat()
        _write(self.vault, f"40_Journal/{day}.md", """
            ---
            study-budget: 10
            study-output: "MLE derivation from memory"
            ---
            """)
        code, w = self.run_cli("weights", "--confirm")
        self.assertEqual((code, w["stale"]), (0, False))
        code, cock = self.run_cli("cockpit")
        self.assertEqual(cock["budget_source"], "daily-note")
        self.assertIn("of 10 retrieval min", cock["line"])
        self.assertIn("output: MLE derivation from memory", cock["line"])
        self.assertNotIn("weights", cock["line"])

    def test_interest_hub_appears_as_a_love_checkpoint(self):
        _write(self.vault, "50_Personal/Interests/Statistics for fun.md", """
            ---
            type: interest
            status: active
            covers: ["20_Concepts/Statistics"]
            ---
            """)
        self.run_cli("sync")
        code, plan = self.run_cli("plan")
        self.assertEqual(code, 0, plan)
        self.assertIn("love", {c["sector"] for c in plan["checkpoints"]})
        code, w = self.run_cli("weights")
        self.assertIn(("Statistics for fun", "love"), {(r["id"], r["sector"]) for r in w["weights"]})


    def test_radar_cli_and_cockpit_red_flag(self):
        self.run_cli("sync")
        code, out = self.run_cli("radar")
        self.assertEqual(code, 0, out)
        self.assertTrue(out["ok"])
        self.assertIn("checkpoints", out)
        self.assertIn("total", out)
        self.assertIn("suspects", out)

        # Verify radar log table was populated
        with self.db() as conn:
            logs = conn.execute("SELECT * FROM study_radar_log").fetchall()
        self.assertGreaterEqual(len(logs), 1)

        # With default budget (45 min), normal checkpoints are green
        code, cock = self.run_cli("cockpit")
        self.assertNotIn("radar:", cock["line"])

        # Now configure heavy syllabus gap on GRE pursuit so status turns red
        _write(self.vault, "30_Academic Operations/GRE/PURSUIT.md", """
            ---
            type: pursuit
            pursuit-id: GRE-Test
            status: active
            aliases: [GRE]
            target-date: 2027-02-04
            syllabus:
              - topic: HeavyTopic
                hours: 100.0
            ---
            """)
        code, out = self.run_cli("radar")
        self.assertEqual(code, 0, out)
        red_cps = [c for c in out["checkpoints"] if c["status"] == "red"]
        self.assertGreaterEqual(len(red_cps), 1)

        # Cockpit should now append red flag
        code, cock = self.run_cli("cockpit")
        self.assertEqual(code, 0, cock)
        self.assertIn(" · radar: GRE-Test red", cock["line"])

    def test_radar_text_table_render(self):
        self.run_cli("sync")
        out_buf = io.StringIO()
        with contextlib.redirect_stdout(out_buf):
            code = study_cli.main(["radar", "--vault", str(self.vault), "--now", str(NOW)])
        self.assertEqual(code, 0)
        output = out_buf.getvalue()
        self.assertIn("Checkpoint", output)
        self.assertIn("Readiness", output)
        self.assertIn("Status", output)
        self.assertIn("Total", output)

    def test_ledger_capacity_counts_commitments_and_daily_overrides(self):
        day = datetime.datetime.fromtimestamp(NOW).date()
        wd = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[day.weekday()]
        _write(self.vault, "00_Life_Atlas.md", f"""
            ---
            type: atlas
            commitments:
              - {{days: [{wd}], at: "12:00", minutes: 120, what: "ECAI with lab partner", counts: {{deep: ECAI}}}}
              - {{days: [{wd}], at: "18:00", minutes: 240, what: "Partner", counts: {{presence: null}}, soft: true}}
            ---
            """)
        _write(self.vault, f"40_Journal/{day.isoformat()}.md", """
            ---
            day-kind: campus
            skip: [Partner]
            capacity: {build: 30}
            ---
            """)
        code, led = self.run_cli("ledger")
        self.assertEqual(code, 0, led)
        self.assertEqual(led["day_kind"], "campus")
        self.assertEqual(led["containers"]["deep"], 150 + 120)   # campus default + counted commitment
        self.assertEqual(led["containers"]["build"], 30)         # daily override
        self.assertEqual(led["fixed_minutes"], 120)              # skipped soft partner block adds nothing
        self.assertTrue(any("ECAI with lab partner" in s for s in led["sources"]))

    def test_actuals_reports_retrieval_with_sources(self):
        self.run_cli("sync")
        self.run_cli("sort", "--deck", "Theory::GRE-Vocab", stdin="k\nj\nq\n")
        code, act = self.run_cli("actuals")
        self.assertEqual(code, 0, act)
        self.assertEqual(act["retrieval"]["reviews"], 2)
        self.assertTrue(act["retrieval"]["sessions"])
        self.assertIn("review_latency_ms", act["retrieval"]["basis"])
        self.assertEqual(act["to_draft"], ["deep", "build", "maintenance"])

    def test_review_relearns_missed_cards_without_a_second_fsrs_review(self):
        self.run_cli("sync")
        # card 1 missed, card 2 good, cards 3-4 good; then relearn card 1: wrong once (n), then got it (y)
        stdin = "\n1\n\n3\n\n3\n\n3\n\nn\n\ny\n"
        code, out = self.run_cli("review", stdin=stdin)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["relearned"], 1)
        with self.db() as conn:
            ratings = sorted(r[0] for r in conn.execute("SELECT rating FROM srs_reviews"))
        self.assertEqual(ratings, [1, 3, 3, 3])  # the miss is committed once; relearning adds nothing

    def test_review_minutes_count_reading_the_answer_and_relearn_passes(self):
        from unittest.mock import patch
        self.run_cli("sync")
        # Each card reads the clock at prompt, reveal and rating; a relearn pass at prompt and y/n.
        clock = [0, 10, 40,  40, 45, 70,  70, 75, 100,  100, 105, 130,   # four cards, the first missed
                 130, 160,  160, 190]                                    # relearn: n, then y
        with patch("time.monotonic", side_effect=clock):
            code, out = self.run_cli("review", stdin="\n1\n\n3\n\n3\n\n3\n\nn\n\ny\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["relearned"], 1)
        self.assertEqual(out["effective_minutes"], 3.2)  # 190 s of practice, not 25 s of recall latency
        with contextlib.closing(self.db()) as db:
            latencies = sorted(r[0] for r in db.execute("SELECT review_latency_ms FROM srs_reviews"))
            ratings = sorted(r[0] for r in db.execute("SELECT rating FROM srs_reviews"))
            windows = [tuple(r) for r in db.execute(
                "SELECT kind, duration_ms, outcome, review_id IS NOT NULL FROM study_activity ORDER BY activity_id")]
        self.assertEqual(latencies, [5000, 5000, 5000, 10000])  # recall latency still ends at reveal
        self.assertEqual(ratings, [1, 3, 3, 3])                  # relearning adds no FSRS review
        self.assertEqual(windows, [("review", 40000, None, 1), ("review", 30000, None, 1),
                                   ("review", 30000, None, 1), ("review", 30000, None, 1),
                                   ("relearn", 30000, "again", 0), ("relearn", 30000, "got", 0)])

    def test_abandoned_terminal_card_reports_capped_minutes_preserving_raw_review(self):
        from unittest.mock import patch
        self.run_cli("sync")
        with patch("time.monotonic",side_effect=[0,5040,5041,5042]):
            code,out=self.run_cli("review",stdin="\n3\nq\n")
        self.assertEqual(code,0,out)
        self.assertEqual(out["effective_minutes"],5.0)
        self.assertEqual(out["capped_reviews_count"],1)
        with contextlib.closing(self.db()) as db:
            self.assertEqual(db.execute("SELECT review_latency_ms FROM srs_reviews").fetchone()[0],5040000)

    def test_wake_cockpit_uses_retrieval_intent_without_morning_container_forecast(self):
        self.run_cli("sync")
        _write(self.vault, f"40_Journal/{_iso(0)}.md", "---\ncapacity: {retrieval: 9999, deep: 9999}\nstudy-budget: 10\nstudy-output: Prove theorem\n---\n")
        code,out=self.run_cli("cockpit")
        self.assertEqual(code,0,out)
        self.assertIn("of 10 retrieval min",out["line"])
        self.assertNotIn("**Today**",out["line"])
        self.assertNotIn("overloaded",out["line"])
        self.assertNotIn("9999",out["line"])

    def test_zero_retrieval_intent_does_not_fall_back_to_a_forecast(self):
        self.run_cli("sync")
        _write(self.vault,f"40_Journal/{_iso(0)}.md","---\nstudy-budget: 0\n---\n")
        code,out=self.run_cli("cockpit")
        self.assertEqual(code,0,out)
        self.assertIn("of 0 retrieval min",out["line"])
        self.assertEqual(out["budget_source"],"daily-note")

    def _log_study_minutes(self, minutes: float, sessions: int = 0, session_minutes: float = 30.0) -> None:
        with self.db() as conn:
            card_id = conn.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            if minutes > 0:
                conn.execute(
                    "INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,"
                    "old_stability,new_stability,old_difficulty,new_difficulty) VALUES(?,3,?,0,1,?,1,1,5,5)",
                    (card_id, NOW - 600, int(round(minutes * 60_000))),
                )
            for s_idx in range(sessions):
                sid = f"hist_s_{s_idx}"
                conn.execute("INSERT INTO study_sessions(session_id,mode,seed,plan_json,created_ts) VALUES(?,?,?,?,?)",
                             (sid, "auto", 0, "{}", NOW - 86400 * (s_idx + 2)))
                n_cards = int(round(session_minutes / 0.75))
                for _ in range(n_cards):
                    cur = conn.execute(
                        "INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,"
                        "old_stability,new_stability,old_difficulty,new_difficulty) VALUES(?,3,?,0,1,1000,1,1,5,5)",
                        (card_id, NOW - 86400 * (s_idx + 2)),
                    )
                    conn.execute(
                        "INSERT INTO study_grades(session_id,card_id,grader,rating,rationale,status,review_id,created_ts) "
                        "VALUES(?,?,'self',3,'r','committed',?,?)",
                        (sid, card_id, cur.lastrowid, NOW - 86400 * (s_idx + 2)),
                    )
            conn.commit()

    def test_derived_budget_uses_uncalibrated_planned_retrieval_from_atlas(self):
        from study import ledger
        self.run_cli("sync")
        _write(self.vault, "00_Life_Atlas.md", """
            ---
            type: atlas
            day-loads:
              cruise: 300
            ---
            """)
        today = datetime.datetime.fromtimestamp(NOW).date()
        # Write 3 past days with 30% retrieval actuals so calibration ratio is 0.3
        for d_off in (1, 2, 3):
            past = today - datetime.timedelta(days=d_off)
            planned_ret = ledger.planned_capacity(self.vault, past)["containers"]["retrieval"]
            _write(self.vault, f"40_Journal/{past.isoformat()}.md",
                   f"---\nactuals: {{retrieval: {planned_ret * 0.3}}}\n---\n")
        cal = ledger.calibration(self.vault, today)
        self.assertEqual(cal["retrieval"]["ratio"], 0.3)

        expected_ret = ledger.planned_capacity(self.vault, today)["containers"]["retrieval"]
        code, out = self.run_cli("compose", "--mode", "auto")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["budget_source"], "capacity")
        self.assertEqual(out["sizing"]["day_budget"], expected_ret)
        self.assertEqual(out["sizing"]["floor_items"], 20)

    def test_day_budget_subtracts_waking_day_done_minutes(self):
        self.run_cli("sync")
        _write(self.vault, "00_Life_Atlas.md", "---\ntype: atlas\nday-loads:\n  cruise: 300\n---\n")
        # 20 clock min = 4 reviews capped at 5 min each, or pass 4 reviews of 5 min each
        with self.db() as conn:
            card_id = conn.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            for i in range(4):
                conn.execute(
                    "INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,"
                    "old_stability,new_stability,old_difficulty,new_difficulty) VALUES(?,3,?,0,1,300000,1,1,5,5)",
                    (card_id, NOW - 600 - i * 10),
                )
            conn.commit()
        self._log_study_minutes(0, sessions=3, session_minutes=30.0)
        code, out = self.run_cli("compose", "--mode", "auto")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["sizing"]["day_budget"], 60.0)
        self.assertEqual(out["sizing"]["done_minutes"], 20.0)
        self.assertEqual(out["sizing"]["remaining"], 40.0)
        self.assertEqual(out["sizing"]["minutes"], 30.0)
        self.assertEqual(out["sizing"]["budget_unit"], "clock")

    def test_exhausted_day_budget_blocks_normal_compose_but_allows_force_and_cockpit(self):
        self.run_cli("sync")
        _write(self.vault, "00_Life_Atlas.md", "---\ntype: atlas\nday-loads:\n  cruise: 300\n---\n")
        # 12 reviews * 5 min (300000 ms each) = 60.0 clock min done vs 60.0 budget
        with self.db() as conn:
            card_id = conn.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            for i in range(12):
                conn.execute(
                    "INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,"
                    "old_stability,new_stability,old_difficulty,new_difficulty) VALUES(?,3,?,0,1,300000,1,1,5,5)",
                    (card_id, NOW - 600 - i * 10),
                )
            conn.commit()

        code, out = self.run_cli("compose", "--mode", "auto")
        self.assertEqual((code, out["ok"]), (1, False))
        self.assertIn("daily budget exhausted", out["error"])

        code, forced = self.run_cli("compose", "--mode", "auto", "--force")
        self.assertEqual(code, 0, forced)
        self.assertEqual(forced["sizing"]["minutes"], 30.0)

        code, cock = self.run_cli("cockpit")
        self.assertEqual(code, 0, cock)
        self.assertIn("of 0 retrieval min", cock["line"])

    def test_daily_note_study_budget_overrides_capacity_with_zero_floor(self):
        self.run_cli("sync")
        _write(self.vault, "00_Life_Atlas.md", "---\ntype: atlas\nday-loads:\n  cruise: 300\n---\n")
        _write(self.vault, f"40_Journal/{_iso(0)}.md", "---\nstudy-budget: 90\n---\n")
        code, out = self.run_cli("compose", "--mode", "auto")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["budget_source"], "daily-note")
        self.assertEqual(out["sizing"]["day_budget"], 90.0)
        self.assertEqual(out["sizing"]["floor_items"], 0)

    def test_cockpit_and_plan_propagate_capacity_day_budget_and_floor(self):
        self.run_cli("sync")
        _write(self.vault, "00_Life_Atlas.md", "---\ntype: atlas\nday-loads:\n  cruise: 300\n---\n")
        code, plan = self.run_cli("plan")
        self.assertEqual(code, 0, plan)
        self.assertEqual(plan["budget_source"], "capacity")
        self.assertEqual(plan["sizing"]["day_budget"], 60.0)
        self.assertEqual(plan["sizing"]["floor_items"], 20)

        code, cock = self.run_cli("cockpit")
        self.assertEqual(code, 0, cock)
        self.assertEqual(cock["budget_source"], "capacity")
        self.assertEqual(cock["sizing"]["day_budget"], 60.0)
        self.assertEqual(cock["sizing"]["floor_items"], 20)

    def test_ship_and_ember_days_plan_no_new_items_and_report_profile_load(self):
        from study.params import DEFAULT_PARAMS
        self.run_cli("sync")
        # Mark one card as due (reps=1, state=2, due_timestamp < NOW), leaving other cards/concepts/problems new
        with self.db() as conn:
            due_cid = conn.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            conn.execute(
                "UPDATE srs_cards SET state=2, reps=1, stability=2.0, difficulty=5.0, "
                "last_review_timestamp=?, due_timestamp=? WHERE card_id=?",
                (NOW - 86400 * 5, NOW - 60, due_cid),
            )
            conn.commit()

        before_caps = dict(DEFAULT_PARAMS.max_new_per_day)
        _write(self.vault, f"40_Journal/{_iso(0)}.md", "---\nday-profile: ship\n---\n")
        code, ship_plan = self.run_cli("compose", "--mode", "auto")
        self.assertEqual(code, 0, ship_plan)
        self.assertEqual(ship_plan["profile"], "ship")
        self.assertEqual(ship_plan["load"], "cruise")
        slots = [s for b in ship_plan["bundles"] for s in b["slots"]]
        self.assertTrue(slots)
        self.assertTrue(all(not s["new"] for s in slots), slots)
        self.assertEqual(DEFAULT_PARAMS.max_new_per_day, before_caps)

        _write(self.vault, f"40_Journal/{_iso(0)}.md", "---\nday-profile: study\n---\n")
        code, study_plan = self.run_cli("compose", "--mode", "auto")
        self.assertEqual(code, 0, study_plan)
        self.assertEqual(study_plan["profile"], "study")
        study_slots = [s for b in study_plan["bundles"] for s in b["slots"]]
        self.assertTrue(any(s["new"] for s in study_slots), study_slots)

        _write(self.vault, f"40_Journal/{_iso(0)}.md", "---\nday-kind: campus\n---\n")
        code, legacy_plan = self.run_cli("plan")
        self.assertEqual(code, 0, legacy_plan)
        self.assertIsNone(legacy_plan["profile"])
        self.assertIsNone(legacy_plan["load"])

    def test_after_midnight_waking_day_preserves_shape_and_exhausted_budget(self):
        import pulse_store
        self.run_cli("sync")
        pulse_store.initialize(self.vault)
        d0 = datetime.datetime.fromtimestamp(NOW).date()
        d1 = d0 + datetime.timedelta(days=1)
        awake_ts = int(datetime.datetime.combine(d0, datetime.time(9, 0)).timestamp())
        review_ts = int(datetime.datetime.combine(d1, datetime.time(0, 40)).timestamp())
        after_midnight_now = int(datetime.datetime.combine(d1, datetime.time(1, 0)).timestamp())

        pulse_store.point(self.vault, awake_ts, "awake")
        _write(self.vault, "00_Life_Atlas.md", "---\ntype: atlas\nday-loads:\n  cruise: 300\n---")
        _write(self.vault, f"40_Journal/{d0.isoformat()}.md", "---\nday-profile: study\nday-load: cruise\n---")
        _write(self.vault, f"40_Journal/{d1.isoformat()}.md", "---\nday-profile: forge\nday-load: floor\n---")

        with self.db() as conn:
            card_id = conn.execute("SELECT card_id FROM srs_cards WHERE kind='card' LIMIT 1").fetchone()[0]
            for i in range(12):
                conn.execute(
                    "INSERT INTO srs_reviews(card_id,rating,review_timestamp,elapsed_days,scheduled_days,review_latency_ms,"
                    "old_stability,new_stability,old_difficulty,new_difficulty) VALUES(?,3,?,0,1,300000,1,1,5,5)",
                    (card_id, review_ts - i * 10),
                )
            conn.commit()

        def run_at(ts_val, *args):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = study_cli.main([*args, "--vault", str(self.vault), "--now", str(ts_val), "--json"])
            return rc, json.loads(buf.getvalue())

        code, plan = run_at(after_midnight_now, "plan")
        self.assertEqual(code, 0, plan)
        self.assertEqual((plan["profile"], plan["load"]), ("study", "cruise"))
        self.assertEqual(plan["sizing"]["day_budget"], 60.0)
        self.assertEqual(plan["sizing"]["done_minutes"], 60.0)
        self.assertEqual(plan["sizing"]["remaining"], 0.0)

        code, out = run_at(after_midnight_now, "compose", "--mode", "auto")
        self.assertEqual((code, out["ok"]), (1, False))
        self.assertIn("daily budget exhausted", out["error"])


if __name__ == "__main__":
    unittest.main()

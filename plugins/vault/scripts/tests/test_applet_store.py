"""Tests for study/applet_store.py, applet_cli.py and the /api/applets/attempts routes (ADR-0047)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from study import applet_store  # noqa: E402

ESSAY = {
    "sessionId": "awa_20261123140000", "promptId": 12, "mode": "essay", "durationMinutes": 30,
    "promptTopic": "Topic twelve.", "promptInstructions": "Discuss.", "timeSpentSeconds": 1795,
    "wordCount": 4, "essayText": "One two three four", "timestamp": "2026-11-23T13:30:00.000Z",
}
BODY = {**ESSAY, "sessionId": "awa_20261123150000", "mode": "body", "durationMinutes": 20,
        "introduction": "Given intro."}
THESIS_V1 = {  # first-generation export: cause / case / anchor, overflow as bool
    "kind": "thesis_drill", "sessionId": "awa_drill_20261123020448", "limitSeconds": 120,
    "timestamp": "2026-11-23T01:04:48.000Z",
    "items": [
        {"promptId": 5, "topic": "T5", "stance": "disagree", "cause": "a b c", "case": "d e", "anchor": "",
         "conf": 3, "t_stance_ms": 9000, "t_cause_first_ms": 13000, "t_cause_last_ms": 40000,
         "t_case_first_ms": 66200, "t_case_last_ms": 100000, "t_anchor_first_ms": None, "t_anchor_last_ms": None,
         "seconds_used": 119.2, "timed_out": False, "words": {"cause": 3, "case": 2, "anchor": 0}, "overflow": False},
        {"promptId": 1, "topic": "T1", "stance": "disagree", "cause": "x", "case": "y", "anchor": "",
         "conf": 2, "seconds_used": 120, "timed_out": True, "overflow": False},
    ],
}
INTRO = {
    "kind": "intro_drill", "sessionId": "awa_intro_20261123160000", "limitSeconds": 420,
    "slots": [{"key": "hook", "maxWords": 40}, {"key": "thesis", "maxWords": 35}, {"key": "roadmap", "maxWords": 40}],
    "timestamp": "2026-11-23T15:00:00.000Z",
    "items": [{"promptId": 7, "topic": "T7", "stance": None, "hook": "h one", "thesis": "t one two", "roadmap": "r",
               "conf": 4, "t_hook_first_ms": 200000, "seconds_used": 400, "timed_out": False,
               "overflow": [], "savedForBody": True}],
}
BANK = {"kind": "example_bank", "sessionId": "awa_bank_20261123170000", "secondsSinceFirstKey": 600,
        "timestamp": "2026-11-23T16:00:00.000Z",
        "rows": [{"tag": "retiring director", "fact": "A hospital founder retires.", "themes": "leadership"},
                 {"tag": "", "fact": "", "themes": ""}]}


def _vault(root: Path) -> Path:
    (root / ".understory").mkdir(parents=True)
    (root / ".understory" / "vault_config.json").write_text(json.dumps({
        "dashboard": {"port": 47321, "applets": [
            {"id": "gre-awa", "title": "GRE AWA Studio", "path": "awa.html", "mode": "iframe"}]},
    }), encoding="utf-8")
    (root / "awa.html").write_text("<html></html>", encoding="utf-8")
    return root


class AppletStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = _vault(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_essay_row_fields(self):
        res = applet_store.ingest(self.vault, ESSAY)
        self.assertEqual(res["stored"], 1)
        row = applet_store.get_attempt(self.vault, "awa_20261123140000:p12")
        self.assertEqual(row["kind"], "essay")
        self.assertEqual(row["prompt_id"], 12)
        self.assertEqual(row["prompt_topic"], "Topic twelve.")
        self.assertEqual(row["answer"], {"text": "One two three four"})
        self.assertEqual(row["limit_seconds"], 1800)
        self.assertEqual(row["seconds_used"], 1795)
        self.assertEqual(row["status"], "ungraded")
        self.assertIsNone(row["score"])

    def test_essay_telemetry_lands_in_timing(self):
        tel = {"first_key_s": 95, "paragraphs": [{"n": 1, "start_s": 95, "words_before": 0}],
               "pauses": [{"start_s": 400, "seconds": 45, "words_before": 120}], "words_by_minute": [0, 0, 12],
               "pause_threshold_s": 30, "paused_seconds_total": 45, "paragraph_words": [264]}
        applet_store.ingest(self.vault, {**ESSAY, "sessionId": "awa_tel", "telemetry": tel})
        row = applet_store.get_attempt(self.vault, "awa_tel:p12")
        self.assertEqual(row["timing"]["first_key_s"], 95)
        self.assertEqual(row["timing"]["pauses"][0]["seconds"], 45)
        applet_store.ingest(self.vault, ESSAY)
        self.assertIsNone(applet_store.get_attempt(self.vault, "awa_20261123140000:p12")["timing"])

    def test_body_keeps_given_introduction(self):
        applet_store.ingest(self.vault, BODY)
        row = applet_store.get_attempt(self.vault, "awa_20261123150000:p12")
        self.assertEqual(row["answer"]["introduction"], "Given intro.")

    def test_first_generation_thesis_drill_one_row_per_item(self):
        res = applet_store.ingest(self.vault, THESIS_V1, source="import:x.json")
        self.assertEqual(res["stored"], 2)
        rows = applet_store.list_attempts(self.vault, kind="thesis_drill", full=True)
        self.assertEqual([r["prompt_id"] for r in rows], [5, 1])
        first = rows[0]
        self.assertEqual(first["answer"], {"stance": "disagree", "cause": "a b c", "case": "d e", "anchor": ""})
        self.assertEqual(first["timing"]["t_case_first_ms"], 66200)
        self.assertEqual(first["confidence"], 3)
        self.assertEqual(first["word_count"], 5)
        self.assertTrue(rows[1]["timing"]["timed_out"])
        self.assertEqual(first["source"], "import:x.json")

    def test_intro_drill_uses_declared_slots(self):
        applet_store.ingest(self.vault, INTRO)
        row = applet_store.list_attempts(self.vault, kind="intro_drill", full=True)[0]
        self.assertEqual(set(row["answer"]), {"stance", "hook", "thesis", "roadmap"})
        self.assertEqual(row["limit_seconds"], 420)
        self.assertTrue(row["timing"]["savedForBody"])

    def test_bank_drops_empty_rows(self):
        applet_store.ingest(self.vault, BANK)
        row = applet_store.get_attempt(self.vault, "awa_bank_20261123170000")
        self.assertEqual(len(row["answer"]["rows"]), 1)
        self.assertEqual(row["seconds_used"], 600)

    def test_reingest_is_idempotent_and_keeps_grade(self):
        applet_store.ingest(self.vault, ESSAY)
        applet_store.grade(self.vault, "awa_20261123140000:p12", score=3.5, notes="thin development")
        res = applet_store.ingest(self.vault, ESSAY)
        self.assertEqual((res["stored"], res["already_present"]), (0, 1))
        row = applet_store.get_attempt(self.vault, "awa_20261123140000:p12")
        self.assertEqual((row["status"], row["score"]), ("graded", 3.5))
        self.assertEqual(len(applet_store.list_attempts(self.vault)), 1)

    def test_grade_rules(self):
        applet_store.ingest(self.vault, ESSAY)
        aid = "awa_20261123140000:p12"
        for kwargs in ({"score": 6.5, "notes": "n"}, {"score": 3.25, "notes": "n"}, {"verdict": "ok", "notes": "n"},
                       {"notes": "n"}, {"score": 3.0, "notes": "  "}):
            with self.assertRaises(applet_store.AttemptError):
                applet_store.grade(self.vault, aid, **kwargs)
        applet_store.grade(self.vault, aid, score=3.0, notes="first")
        with self.assertRaises(applet_store.AttemptError):
            applet_store.grade(self.vault, aid, score=4.0, notes="second")
        row = applet_store.grade(self.vault, aid, score=4.0, notes="second", force=True)
        self.assertEqual((row["score"], row["notes"]), (4.0, "second"))
        self.assertEqual(applet_store.list_attempts(self.vault, status="ungraded"), [])

    def test_rejects_bad_payloads(self):
        for bad in ({}, {"sessionId": "s", "kind": "nope", "timestamp": "t"},
                    {"sessionId": "s", "kind": "thesis_drill", "timestamp": "t", "items": []},
                    {"kind": "essay", "timestamp": "t"}):
            with self.assertRaises(applet_store.AttemptError):
                applet_store.ingest(self.vault, bad)

    def test_list_without_store_is_empty_and_creates_nothing(self):
        self.assertEqual(applet_store.list_attempts(self.vault), [])
        self.assertFalse(applet_store.db_path(self.vault).exists())

    def test_cli_import_list_grade(self):
        import applet_cli

        f = Path(self._tmp.name) / "awa_drill.json"
        f.write_text(json.dumps(THESIS_V1), encoding="utf-8")
        bad = Path(self._tmp.name) / "bad.json"
        bad.write_text("{not json", encoding="utf-8")

        def run(*argv):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = applet_cli.main([*argv, "--vault", str(self.vault)])
            return rc, json.loads(buf.getvalue())

        rc, out = run("import", str(f), str(bad))
        self.assertEqual(rc, 1)
        self.assertEqual(out["results"][0]["stored"], 2)
        self.assertIn("error", out["results"][1])
        rc, out = run("import", str(f))
        self.assertEqual((rc, out["results"][0]["already_present"]), (0, 2))
        rc, out = run("list", "--status", "ungraded")
        self.assertEqual(len(out["attempts"]), 2)
        aid = out["attempts"][0]["id"]
        rc, out = run("grade", aid, "--verdict", "partial", "--notes", "case is a concession")
        self.assertEqual((rc, out["attempt"]["verdict"]), (0, "partial"))
        rc, out = run("grade", aid, "--verdict", "wrong", "--notes", "again")
        self.assertEqual(rc, 1)


class AppletAttemptsHttpTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.vault = _vault(Path(self._tmp.name))
        import study_server

        self.server, self.token = study_server.create_server(self.vault, host="127.0.0.1", port=0)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self._thread.join(timeout=3)
        self._tmp.cleanup()

    def _req(self, path, *, body=None, token=True):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method="POST" if data else "GET")
        if data:
            req.add_header("Content-Type", "application/json")
            req.add_header("Origin", self.base)
            if token:
                req.add_header("X-Dashboard-Token", self.token)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_post_requires_token(self):
        status, _ = self._req("/api/applets/attempts", body={"applet": "gre-awa", "payload": ESSAY}, token=False)
        self.assertEqual(status, 403)
        self.assertFalse(applet_store.db_path(self.vault).exists())

    def test_post_rejects_unknown_applet_and_bad_payload(self):
        status, out = self._req("/api/applets/attempts", body={"applet": "other", "payload": ESSAY})
        self.assertEqual(status, 400)
        status, out = self._req("/api/applets/attempts", body={"applet": "gre-awa", "payload": {"kind": "x"}})
        self.assertEqual(status, 400)
        status, out = self._req("/api/applets/attempts", body={"applet": "gre-awa"})
        self.assertEqual(status, 400)

    def test_post_then_list(self):
        status, out = self._req("/api/applets/attempts", body={"applet": "gre-awa", "payload": THESIS_V1})
        self.assertEqual((status, out["ok"], out["stored"]), (200, True, 2))
        status, out = self._req("/api/applets/attempts", body={"applet": "gre-awa", "payload": THESIS_V1})
        self.assertEqual(out["already_present"], 2)
        status, out = self._req("/api/applets/attempts?status=ungraded")
        self.assertEqual((status, len(out["attempts"])), (200, 2))


if __name__ == "__main__":
    unittest.main()

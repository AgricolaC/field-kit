#!/usr/bin/env python3
"""Tests for routing_miner -- transcript mining and draft generation for routing evals."""
import importlib.util
from importlib.machinery import SourceFileLoader
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from routing_miner import (
    DraftCase,
    Turn,
    UserEvent,
    extract_named_skill,
    get_routable_skills,
    mine_drafts,
    mine_turns,
    parse_transcript_turns,
    redact_secrets,
    token_similarity,
    truncate_prompt,
)

ROOT = Path(__file__).resolve().parents[4]


class TestRoutingMiner(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        self.routable_skills = {
            "core:flow": True,
            "craft:bug-fix": True,
            "craft:how": True,
            "craft:code-review": True,
            "core:action-first": False,  # deferred
        }

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def _write_synthetic_transcript(self, events: list, filename: str = "session.jsonl") -> Path:
        path = self.tmp_dir / filename
        with path.open("w", encoding="utf-8") as f:
            for ev in events:
                f.write(json.dumps(ev) + "\n")
        return path

    def test_redaction(self):
        # Email redaction
        text = "Contact support at user@example.com or admin.team+ops@company.org."
        redacted = redact_secrets(text)
        self.assertNotIn("user@example.com", redacted)
        self.assertNotIn("admin.team+ops@company.org", redacted)
        self.assertIn("[REDACTED_EMAIL]", redacted)

        # API keys and tokens
        text_anthropic = "Here is my key: sk-ant-api03-abcdef1234567890."
        self.assertIn("[REDACTED_TOKEN]", redact_secrets(text_anthropic))
        self.assertNotIn("sk-ant-api03-abcdef1234567890", redact_secrets(text_anthropic))

        text_openai = "OpenAI key: sk-abcdefghijklmnopqrstuvwxyz123456"
        self.assertIn("[REDACTED_TOKEN]", redact_secrets(text_openai))
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz123456", redact_secrets(text_openai))

        text_github = "Token: ghp_12345678901234567890"
        self.assertIn("[REDACTED_TOKEN]", redact_secrets(text_github))
        self.assertNotIn("ghp_12345678901234567890", redact_secrets(text_github))

        text_aws = "AWS Key: AKIAIOSFODNN7EXAMPLE"
        self.assertIn("[REDACTED_KEY]", redact_secrets(text_aws))
        self.assertNotIn("AKIAIOSFODNN7EXAMPLE", redact_secrets(text_aws))

        text_bearer = "Authorization: Bearer abcdef1234567890abcdef"
        self.assertIn("bearer [REDACTED_TOKEN]", redact_secrets(text_bearer))

        text_generic = 'api_key: "secret12345678" and password = mysecretpass123'
        self.assertIn("[REDACTED_SECRET]", redact_secrets(text_generic))

        # Private keys
        text_pk = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA...\n-----END RSA PRIVATE KEY-----"
        self.assertIn("[REDACTED_PRIVATE_KEY]", redact_secrets(text_pk))

    def test_truncation(self):
        short_prompt = "What is the capital of France?"
        self.assertEqual(truncate_prompt(short_prompt, max_chars=300), short_prompt)

        long_prompt = "A" * 400
        truncated = truncate_prompt(long_prompt, max_chars=300)
        self.assertTrue(len(truncated) <= 303)
        self.assertTrue(truncated.endswith("..."))
        self.assertEqual(truncated[:300], "A" * 300)

    def test_deterministic_naming(self):
        draft1 = DraftCase(
            transcript_file="session-1.jsonl",
            line_number=42,
            heuristic="user-named-skill",
            trigger_prompt="Fix CI",
            skill_chosen="none",
            skill_wanted="craft:bug-fix",
            expect="craft:bug-fix",
        )
        draft2 = DraftCase(
            transcript_file="session-1.jsonl",
            line_number=42,
            heuristic="user-named-skill",
            trigger_prompt="Different prompt text but same transcript and line",
            skill_chosen="none",
            skill_wanted="craft:bug-fix",
            expect="craft:bug-fix",
        )
        draft3 = DraftCase(
            transcript_file="session-1.jsonl",
            line_number=43,
            heuristic="user-named-skill",
            trigger_prompt="Fix CI",
            skill_chosen="none",
            skill_wanted="craft:bug-fix",
            expect="craft:bug-fix",
        )
        self.assertEqual(draft1.deterministic_filename, draft2.deterministic_filename)
        self.assertNotEqual(draft1.deterministic_filename, draft3.deterministic_filename)

    def test_heuristic_user_named_skill(self):
        events = [
            {"type": "user", "message": {"role": "user", "content": "The CI tests are failing on master after merge"}, "timestamp": "2026-11-01T10:00:00Z"},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "I can help check that."}]}},
            {"type": "user", "message": {"role": "user", "content": "Please use craft:bug-fix to investigate"}, "timestamp": "2026-11-01T10:01:00Z"},
        ]
        path = self._write_synthetic_transcript(events)
        turns = parse_transcript_turns(path)
        drafts = mine_turns(turns, path.name, self.routable_skills)

        self.assertEqual(len(drafts), 1)
        draft = drafts[0]
        self.assertEqual(draft.heuristic, "user-named-skill")
        self.assertEqual(draft.skill_chosen, "none")
        self.assertEqual(draft.skill_wanted, "craft:bug-fix")
        self.assertEqual(draft.expect, "craft:bug-fix")
        self.assertEqual(draft.trigger_prompt, "The CI tests are failing on master after merge")

    def test_heuristic_user_correction_unspecified(self):
        events = [
            {"type": "user", "message": {"role": "user", "content": "How does the cache invalidation mechanism work in this repo?"}, "timestamp": "2026-11-01T10:00:00Z"},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "core:flow"}}]}},
            {"type": "user", "message": {"role": "user", "content": "No, wrong skill. Stop using that."}, "timestamp": "2026-11-01T10:01:00Z"},
        ]
        path = self._write_synthetic_transcript(events)
        turns = parse_transcript_turns(path)
        drafts = mine_turns(turns, path.name, self.routable_skills)

        self.assertEqual(len(drafts), 1)
        draft = drafts[0]
        self.assertEqual(draft.heuristic, "user-correction")
        self.assertEqual(draft.skill_chosen, "core:flow")
        self.assertEqual(draft.skill_wanted, "none")
        self.assertEqual(draft.expect, "none")
        self.assertIn("cache invalidation", draft.trigger_prompt)

    def test_heuristic_user_correction_with_alternative(self):
        events = [
            {"type": "user", "message": {"role": "user", "content": "How does the cache invalidation mechanism work in this repo?"}, "timestamp": "2026-11-01T10:00:00Z"},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "core:flow"}}]}},
            {"type": "user", "message": {"role": "user", "content": "Wrong skill, use craft:how instead"}, "timestamp": "2026-11-01T10:01:00Z"},
        ]
        path = self._write_synthetic_transcript(events)
        turns = parse_transcript_turns(path)
        drafts = mine_turns(turns, path.name, self.routable_skills)

        self.assertEqual(len(drafts), 1)
        draft = drafts[0]
        self.assertEqual(draft.heuristic, "user-named-skill")  # user explicitly named alternative
        self.assertEqual(draft.skill_chosen, "core:flow")
        self.assertEqual(draft.skill_wanted, "craft:how")
        self.assertEqual(draft.expect, "craft:how")

    def test_heuristic_request_rephrase(self):
        events = [
            {"type": "user", "message": {"role": "user", "content": "Investigate why the database connection pool is leaking connections under high load"}, "timestamp": "2026-11-01T10:00:00Z"},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "core:flow"}}]}},
            {"type": "user", "message": {"role": "user", "content": "Again, investigate database connection pool leaks when load is high"}, "timestamp": "2026-11-01T10:01:00Z"},
        ]
        path = self._write_synthetic_transcript(events)
        turns = parse_transcript_turns(path)
        drafts = mine_turns(turns, path.name, self.routable_skills)

        self.assertEqual(len(drafts), 1)
        draft = drafts[0]
        self.assertEqual(draft.heuristic, "request-rephrase")
        self.assertEqual(draft.skill_chosen, "core:flow")
        self.assertEqual(draft.skill_wanted, "none")
        self.assertEqual(draft.expect, "none")

    def test_dedup_on_rerun(self):
        proj_dir = self.tmp_dir / "projects" / "test-project"
        proj_dir.mkdir(parents=True)
        events = [
            {"type": "user", "message": {"role": "user", "content": "Fix the flaky unit test in auth service"}, "timestamp": "2026-11-01T10:00:00Z"},
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Looking at it..."}]}},
            {"type": "user", "message": {"role": "user", "content": "/craft:bug-fix"}, "timestamp": "2026-11-01T10:01:00Z"},
        ]
        tpath = proj_dir / "session-1.jsonl"
        with tpath.open("w", encoding="utf-8") as f:
            for ev in events:
                f.write(json.dumps(ev) + "\n")

        drafts_dir = self.tmp_dir / "drafts"
        drafts_dir.mkdir(parents=True)

        # Run 1
        drafts1 = mine_drafts(self.tmp_dir / "projects", self.routable_skills)
        for d in drafts1:
            (drafts_dir / d.deterministic_filename).write_text(d.to_markdown(), encoding="utf-8")
        files_run1 = list(drafts_dir.glob("*.md"))
        self.assertEqual(len(files_run1), 1)

        # Run 2
        drafts2 = mine_drafts(self.tmp_dir / "projects", self.routable_skills)
        for d in drafts2:
            (drafts_dir / d.deterministic_filename).write_text(d.to_markdown(), encoding="utf-8")
        files_run2 = list(drafts_dir.glob("*.md"))
        self.assertEqual(len(files_run2), 1)
        self.assertEqual(files_run1[0].name, files_run2[0].name)

    def test_check_evals_lint_compatibility(self):
        # Verify that a produced draft conforms to the exact case format check-evals lints
        check_evals_path = ROOT / "bin" / "check-evals"
        loader = SourceFileLoader("check_evals", str(check_evals_path))
        spec = importlib.util.spec_from_loader("check_evals", loader)
        check_evals = importlib.util.module_from_spec(spec)
        loader.exec_module(check_evals)

        draft = DraftCase(
            transcript_file="session-test.jsonl",
            line_number=10,
            heuristic="user-named-skill",
            trigger_prompt="Find why the background worker stops processing jobs after two hours",
            skill_chosen="none",
            skill_wanted="craft:bug-fix",
            expect="craft:bug-fix",
        )
        md_content = draft.to_markdown()

        # Load cases using check_evals's own load_cases
        case_dir = self.tmp_dir / "cases"
        case_dir.mkdir(parents=True)
        case_file = case_dir / draft.deterministic_filename
        case_file.write_text(md_content, encoding="utf-8")

        cases = check_evals.load_cases(case_dir)
        self.assertEqual(len(cases), 1)
        loaded_file, meta, body = cases[0]

        # Validate required fields as in check_evals.lint
        skills = check_evals.routable_skills(ROOT)
        self.assertIn("expect", meta)
        expect = meta["expect"]
        self.assertTrue(expect == "none" or (expect in skills and skills[expect]))
        self.assertTrue(bool(body.strip()))
        self.assertIn("transcript", meta)
        self.assertIn("line", meta)
        self.assertIn("heuristic", meta)


if __name__ == "__main__":
    unittest.main()

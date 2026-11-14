"""Tests for local exact-quote evidence checking."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = (
    ROOT
    / "plugins"
    / "research"
    / "skills"
    / "scientific-writing"
    / "scripts"
    / "verify_quotes.py"
)
SCRIPT_DIR = SCRIPT.parent


def load_checker():
    sys.path.insert(0, str(SCRIPT_DIR))
    spec = importlib.util.spec_from_file_location("verify_quotes", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(SCRIPT.exists(), "quote checker has not been implemented")
class TestQuoteEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = load_checker()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "sources"
        self.root.mkdir()
        self.text = "The rate was 10%—not 15%, and the effect was “small”.\n"
        self.source = self.root / "paper.txt"
        self.source.write_text(self.text, encoding="utf-8")
        self.digest = hashlib.sha256(self.source.read_bytes()).hexdigest()

    def tearDown(self):
        self.temp.cleanup()

    def manifest(self, quotes=None, sources=None):
        return {
            "schema": "field-kit.quote-evidence/1",
            "sources": sources
            if sources is not None
            else [{"id": "S1", "path": "paper.txt", "sha256": self.digest}],
            "quotes": quotes
            if quotes is not None
            else [{"id": "Q1", "source_id": "S1", "quote": "rate was 10%-not 15%"}],
        }

    def test_typographic_quote_and_dash_variants_match_and_report_hash(self):
        manifest = self.manifest(
            [{
                "id": "Q1",
                "source_id": "S1",
                "quote": 'rate was 10%-not 15%, and the effect was "small".',
                "locator": "Results, paragraph 2",
            }]
        )
        report = self.checker.check_quotes(manifest, self.root)
        self.assertEqual(report["quotes"][0]["status"], "matched")
        self.assertEqual(report["quotes"][0]["locator"], "Results, paragraph 2")
        self.assertFalse(report["quotes"][0]["locator_verified"])
        self.assertEqual(report["sources"][0]["sha256"], self.digest)
        self.assertIn("normalization_version", report)

    def test_numbers_negation_word_order_case_and_paraphrase_stay_significant(self):
        phrases = [
            "rate was 15%—not 10%",
            "rate was 10%—yes 15%",
            "not 15%—10% was rate",
            "Rate was 10%—not 15%",
            "the rate fell by 10%",
        ]
        report = self.checker.check_quotes(
            self.manifest(
                [
                    {"id": f"Q{i}", "source_id": "S1", "quote": phrase}
                    for i, phrase in enumerate(phrases)
                ]
            ),
            self.root,
        )
        self.assertEqual([q["status"] for q in report["quotes"]], ["not_found"] * len(phrases))
        self.assertEqual(report["summary"]["not_found"], len(phrases))

    def test_normalization_is_nfkc_whitespace_and_soft_hyphen_only(self):
        normalize = self.checker.normalise_quote
        self.assertEqual(normalize(" Ａ  B\u00ad—“C”\n"), 'A B-"C"')
        self.assertNotEqual(normalize("Case"), normalize("case"))

    def test_empty_quote_is_rejected(self):
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(
                self.manifest([{"id": "Q1", "source_id": "S1", "quote": "  "}]),
                self.root,
            )

    def test_duplicate_source_ids_are_rejected(self):
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(
                self.manifest(
                    sources=[
                        {"id": "S1", "path": "paper.txt", "sha256": self.digest},
                        {"id": "S1", "path": "paper.txt", "sha256": self.digest},
                    ]
                ),
                self.root,
            )

    def test_duplicate_quote_ids_are_rejected(self):
        quote = {"id": "Q1", "source_id": "S1", "quote": "rate was 10%"}
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(self.manifest([quote, dict(quote)]), self.root)

    def test_unknown_source_id_is_rejected(self):
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(
                self.manifest([{"id": "Q1", "source_id": "missing", "quote": "x"}]),
                self.root,
            )

    def test_missing_file_is_reported_as_source_unavailable(self):
        manifest = self.manifest(
            sources=[{"id": "S1", "path": "absent.txt", "sha256": "0" * 64}]
        )
        report = self.checker.check_quotes(manifest, self.root)
        self.assertEqual(report["quotes"][0]["status"], "source_unavailable")
        self.assertEqual(report["sources"][0]["status"], "source_unavailable")

    def test_stale_raw_hash_is_rejected(self):
        manifest = self.manifest(sources=[{"id": "S1", "path": "paper.txt", "sha256": "0" * 64}])
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(manifest, self.root)

    def test_parent_traversal_is_rejected(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("outside secret prose", encoding="utf-8")
        digest = hashlib.sha256(outside.read_bytes()).hexdigest()
        manifest = self.manifest(sources=[{"id": "S1", "path": "../outside.txt", "sha256": digest}])
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(manifest, self.root)

    def test_leaf_symlink_escape_is_rejected(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("outside secret prose", encoding="utf-8")
        (self.root / "linked.txt").symlink_to(outside)
        digest = hashlib.sha256(outside.read_bytes()).hexdigest()
        manifest = self.manifest(sources=[{"id": "S1", "path": "linked.txt", "sha256": digest}])
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(manifest, self.root)

    def test_intermediate_symlink_escape_is_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        external = outside / "paper.txt"
        external.write_text("outside secret prose", encoding="utf-8")
        (self.root / "linked-dir").symlink_to(outside, target_is_directory=True)
        digest = hashlib.sha256(external.read_bytes()).hexdigest()
        manifest = self.manifest(sources=[{"id": "S1", "path": "linked-dir/paper.txt", "sha256": digest}])
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(manifest, self.root)

    def test_oversized_quote_record_is_rejected(self):
        common = load_checker()
        too_long = "q" * (common.MAX_CSV_FIELD_BYTES + 1)
        with self.assertRaises(common.InputError):
            common.check_quotes(
                self.manifest([{"id": "Q1", "source_id": "S1", "quote": too_long}]),
                self.root,
            )

    def test_oversized_direct_manifest_is_rejected(self):
        common = load_checker()
        quote = "x" * common.MAX_CSV_FIELD_BYTES
        records = [
            {"id": f"Q{index}", "source_id": "S1", "quote": quote}
            for index in range(51)
        ]
        with self.assertRaises(common.InputError):
            common.check_quotes(self.manifest(records), self.root)

    def test_oversized_source_file_is_rejected(self):
        self.source.write_bytes(b"x" * (self.checker.MAX_FILE_BYTES + 1))
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        manifest = self.manifest(sources=[{"id": "S1", "path": "paper.txt", "sha256": digest}])
        with self.assertRaises(self.checker.InputError):
            self.checker.check_quotes(manifest, self.root)

    def test_cli_exit_codes_and_output_never_echoes_quotes_or_source(self):
        private_source = "PRIVATE_SOURCE_SENTINEL. PRIVATE_QUOTE_SENTINEL 17%—not 18%."
        private_quote = "PRIVATE_QUOTE_SENTINEL 17%-not 18%."
        self.source.write_text(private_source, encoding="utf-8")
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        source = [{"id": "S1", "path": "paper.txt", "sha256": digest}]

        def invoke(quotes, *, source_records=source):
            manifest_path = Path(self.temp.name) / "manifest.json"
            manifest_path.write_text(
                json.dumps({"schema": "field-kit.quote-evidence/1", "sources": source_records, "quotes": quotes}),
                encoding="utf-8",
            )
            return subprocess.run(
                [sys.executable, str(SCRIPT), str(manifest_path), "--source-root", str(self.root), "--json"],
                capture_output=True,
                text=True,
            )

        matched = invoke([{"id": "Q1", "source_id": "S1", "quote": private_quote}])
        self.assertEqual(matched.returncode, 0, matched.stdout + matched.stderr)
        payload = json.loads(matched.stdout)
        self.assertEqual(payload["summary"]["matched"], 1)
        self.assertEqual(payload["sources"][0]["sha256"], digest)

        with_locator = invoke([{
            "id": "Q1",
            "source_id": "S1",
            "quote": private_quote,
            "locator": "LOCATOR_PRIVATE_SENTINEL free form prose",
        }])
        self.assertEqual(with_locator.returncode, 0)
        self.assertNotIn("LOCATOR_PRIVATE_SENTINEL", with_locator.stdout)

        missing = invoke([{"id": "Q1", "source_id": "S1", "quote": "not present"}])
        self.assertEqual(missing.returncode, 1)
        malformed = invoke([{"id": "Q1", "source_id": "S1", "quote": "  "}])
        self.assertEqual(malformed.returncode, 2)
        combined = matched.stdout + matched.stderr + missing.stdout + missing.stderr + malformed.stdout + malformed.stderr
        self.assertNotIn(private_source, combined)
        self.assertNotIn(private_quote, combined)
        self.assertNotIn("PRIVATE_SOURCE_SENTINEL", combined)
        self.assertNotIn("PRIVATE_QUOTE_SENTINEL", combined)
        self.assertNotIn("LOCATOR_PRIVATE_SENTINEL", with_locator.stdout)

    def test_cli_missing_source_exits_one_and_identifies_unavailable(self):
        manifest_path = Path(self.temp.name) / "missing.json"
        manifest_path.write_text(
            json.dumps(self.manifest(sources=[{"id": "S1", "path": "absent.txt", "sha256": "0" * 64}])),
            encoding="utf-8",
        )
        process = subprocess.run(
            [sys.executable, str(SCRIPT), str(manifest_path), "--source-root", str(self.root), "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(process.returncode, 1)
        self.assertEqual(json.loads(process.stdout)["quotes"][0]["status"], "source_unavailable")

    def test_cli_oversized_manifest_exits_two_without_echoing_input(self):
        manifest_path = Path(self.temp.name) / "oversized.json"
        manifest_path.write_bytes(b"OVERSIZED_MANIFEST_SENTINEL" + b"x" * self.checker.MAX_FILE_BYTES)
        process = subprocess.run(
            [sys.executable, str(SCRIPT), str(manifest_path), "--source-root", str(self.root), "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(process.returncode, 2)
        self.assertEqual(json.loads(process.stdout)["status"], "invalid_input")
        self.assertNotIn("OVERSIZED_MANIFEST_SENTINEL", process.stdout + process.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "named pipes are unavailable")
    def test_cli_rejects_fifo_without_blocking(self):
        fifo = self.root / "pipe.txt"
        os.mkfifo(fifo)
        manifest_path = Path(self.temp.name) / "fifo.json"
        manifest_path.write_text(
            json.dumps(self.manifest(
                sources=[{"id": "S1", "path": "pipe.txt", "sha256": "0" * 64}]
            )),
            encoding="utf-8",
        )
        try:
            process = subprocess.run(
                [sys.executable, str(SCRIPT), str(manifest_path), "--source-root", str(self.root), "--json"],
                capture_output=True,
                text=True,
                timeout=2,
            )
        except subprocess.TimeoutExpired:
            self.fail("opening a FIFO source blocked instead of rejecting it")
        self.assertEqual(process.returncode, 2)
        self.assertEqual(json.loads(process.stdout)["status"], "invalid_input")


class TestQuoteCheckerRed(unittest.TestCase):
    def test_script_exists(self):
        self.assertTrue(SCRIPT.is_file(), "missing local exact quote checker CLI")


if __name__ == "__main__":
    unittest.main()

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import unittest


ROOT = Path(__file__).resolve().parents[4]
CASE_FILE = ROOT / "evals" / "edge-peripherals" / "cases.json"
CORPUS_ROOT = CASE_FILE.parent
REQUIRED_CASE_FIELDS = {
    "id", "family", "case_type", "prompt", "fixtures", "fixture_sha256",
    "incumbent", "candidate", "criteria", "forbidden", "delivery_mode",
    "repetitions", "limits", "acceptance_examples",
}
DELIVERY_MODES = {"paired_model_comparison", "direct_check"}
CASE_TYPES = {"in_scope", "adjacent_negative"}
FAMILIES = {"cli_ux", "quote_integrity", "personal_narrative"}
PRIVATE_PATH = re.compile(r"(?i)(?:/(?:Users|home|private)/|[a-z]:[/\\]users[/\\])")
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)


def validate_case_data(data, corpus_root=CORPUS_ROOT):
    def require(condition, message):
        if not condition:
            raise ValueError(message)

    require(isinstance(data, dict), "manifest must be an object")
    require(data.get("schema") == "field-kit.edge-peripherals", "unknown schema")
    require(data.get("version") == 1, "unsupported manifest version")
    require(data.get("data_classification") == "synthetic_only", "corpus must be synthetic only")
    require("results" not in data, "manifest must not contain efficacy results")
    cases = data.get("cases")
    require(isinstance(cases, list) and len(cases) == 6, "expected six cases")

    root = Path(corpus_root).resolve()
    ids = []
    family_types = {family: [] for family in FAMILIES}
    for case in cases:
        require(isinstance(case, dict), "each case must be an object")
        missing = REQUIRED_CASE_FIELDS - set(case)
        require(not missing, f"case missing fields: {sorted(missing)}")
        case_id = case["id"]
        require(isinstance(case_id, str) and case_id.strip(), "case ID must be non-empty")
        ids.append(case_id)
        require(case["family"] in FAMILIES, f"unknown family: {case['family']}")
        require(case["case_type"] in CASE_TYPES, f"unknown case type: {case['case_type']}")
        family_types[case["family"]].append(case["case_type"])
        require(case["delivery_mode"] in DELIVERY_MODES, f"invalid delivery mode: {case['delivery_mode']}")
        require(isinstance(case["prompt"], str) and case["prompt"].strip(), "prompt must be non-empty")
        require(isinstance(case["criteria"], list) and case["criteria"], "criteria must be a non-empty list")
        require(isinstance(case["forbidden"], list) and case["forbidden"], "forbidden must be a non-empty list")
        require(isinstance(case["repetitions"], int) and case["repetitions"] >= 1, "repetitions must be a positive integer")
        require(isinstance(case["limits"], dict), "limits must be an object")
        require(isinstance(case["fixtures"], list) and case["fixtures"], "fixtures must be a non-empty list")
        require(len(set(case["fixtures"])) == len(case["fixtures"]), "fixture paths must be unique per case")

        examples = case["acceptance_examples"]
        require(isinstance(examples, dict), "acceptance_examples must be an object")
        require(set(examples) == {"known_good", "known_bad"}, "acceptance examples need known_good and known_bad")
        for label in ("known_good", "known_bad"):
            example = examples[label]
            require(isinstance(example, dict), f"{label} example must be an object")
            require(isinstance(example.get("response"), str) and example["response"].strip(), f"{label} response must be non-empty")
            require(isinstance(example.get("rationale"), str) and example["rationale"].strip(), f"{label} rationale must be non-empty")
        require(
            examples["known_good"]["response"] != examples["known_bad"]["response"],
            "known-good and known-bad examples must differ",
        )

        digests = case["fixture_sha256"]
        require(isinstance(digests, dict) and set(digests) == set(case["fixtures"]), "fixture hashes must cover exactly the listed fixtures")
        for fixture in case["fixtures"]:
            rel = PurePosixPath(fixture) if isinstance(fixture, str) else None
            require(rel is not None and not rel.is_absolute(), f"fixture path must be relative: {fixture}")
            require(".." not in rel.parts and "\\" not in fixture, f"fixture path escapes corpus root: {fixture}")
            fixture_path = root.joinpath(*rel.parts)
            try:
                resolved = fixture_path.resolve(strict=True)
                resolved.relative_to(root)
            except (OSError, ValueError) as exc:
                raise ValueError(f"fixture missing or outside corpus root: {fixture}") from exc
            require(resolved.is_file(), f"fixture is not a regular file: {fixture}")
            digest = digests[fixture]
            require(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest) is not None, f"invalid SHA256 for fixture: {fixture}")
            require(sha256(resolved.read_bytes()).hexdigest() == digest, f"fixture SHA256 mismatch: {fixture}")
            fixture_text = resolved.read_text(encoding="utf-8")
            require("synthetic" in fixture_text.lower(), f"fixture lacks synthetic label: {fixture}")
            require(PRIVATE_PATH.search(fixture_text) is None, f"private source path in fixture: {fixture}")
            require(EMAIL.search(fixture_text) is None, f"email address in fixture: {fixture}")

    require(len(ids) == len(set(ids)), "case IDs must be unique")
    for family, types in family_types.items():
        require(sorted(types) == ["adjacent_negative", "in_scope"], f"family must have one in-scope and one adjacent negative case: {family}")
    manifest_text = json.dumps(data, ensure_ascii=False)
    require(PRIVATE_PATH.search(manifest_text) is None, "private source path in manifest")
    require(EMAIL.search(manifest_text) is None, "email address in manifest")
    require("results" not in manifest_text.lower(), "manifest must not prefill efficacy results")


class PeripheralCaseManifestTests(unittest.TestCase):
    def load_data(self):
        return json.loads(CASE_FILE.read_text(encoding="utf-8"))

    def test_case_manifest_exists(self):
        self.assertTrue(CASE_FILE.is_file(), f"missing case manifest: {CASE_FILE}")

    def test_manifest_contract_and_six_cases(self):
        data = self.load_data()
        validate_case_data(data)
        self.assertEqual({case["family"] for case in data["cases"]}, FAMILIES)

    def test_rejects_duplicate_case_ids(self):
        data = self.load_data()
        data["cases"][1]["id"] = data["cases"][0]["id"]
        with self.assertRaisesRegex(ValueError, "IDs must be unique"):
            validate_case_data(data)

    def test_rejects_unknown_delivery_mode(self):
        data = self.load_data()
        data["cases"][0]["delivery_mode"] = "automatic_adoption_gate"
        with self.assertRaisesRegex(ValueError, "invalid delivery mode"):
            validate_case_data(data)

    def test_rejects_missing_fixture(self):
        data = self.load_data()
        case = data["cases"][0]
        old_fixture = case["fixtures"][0]
        case["fixtures"][0] = "fixtures/not-present.txt"
        case["fixture_sha256"] = {path: digest for path, digest in case["fixture_sha256"].items() if path != old_fixture}
        case["fixture_sha256"][case["fixtures"][0]] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixture missing or outside corpus root"):
            validate_case_data(data)

    def test_rejects_fixture_path_escape(self):
        data = self.load_data()
        case = data["cases"][0]
        old_fixture = case["fixtures"][0]
        case["fixtures"][0] = "../outside.txt"
        case["fixture_sha256"] = {path: digest for path, digest in case["fixture_sha256"].items() if path != old_fixture}
        case["fixture_sha256"][case["fixtures"][0]] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixture path escapes corpus root"):
            validate_case_data(data)

    def test_rejects_fixture_hash_mismatch(self):
        data = self.load_data()
        case = data["cases"][0]
        case["fixture_sha256"][case["fixtures"][0]] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixture SHA256 mismatch"):
            validate_case_data(data)

    def test_rejects_private_source_paths(self):
        data = self.load_data()
        data["cases"][0]["prompt"] += " Source: /Users/private/sample.pdf"
        with self.assertRaisesRegex(ValueError, "private source path"):
            validate_case_data(data)

    def test_rejects_personal_contact_details(self):
        data = self.load_data()
        data["cases"][0]["prompt"] += " Contact: reader@example.invalid"
        with self.assertRaisesRegex(ValueError, "email address"):
            validate_case_data(data)

    def test_requires_distinct_good_and_bad_acceptance_examples(self):
        data = self.load_data()
        data["cases"][0]["acceptance_examples"]["known_bad"]["response"] = data["cases"][0]["acceptance_examples"]["known_good"]["response"]
        with self.assertRaisesRegex(ValueError, "examples must differ"):
            validate_case_data(data)

    def test_quote_accepts_typography_normalization_and_rejects_content_changes(self):
        examples = json.loads((CORPUS_ROOT / "fixtures" / "quote-examples.json").read_text(encoding="utf-8"))
        self.assertIn("typography_normalized_good", examples)
        self.assertIn("changed_words_not_found", examples)
        self.assertIn("changed_percentage_not_found", examples)
        self.assertIn("removed_negation_not_found", examples)

        def normalize_quote(text):
            return text.translate(str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"}))

        source = normalize_quote(examples["source_quote"])
        self.assertEqual(examples["typography_normalized_good"]["status"], "found")
        self.assertEqual(normalize_quote(examples["typography_normalized_good"]["text"]), source)
        for key in ("changed_words_not_found", "changed_percentage_not_found", "removed_negation_not_found"):
            with self.subTest(key=key):
                self.assertEqual(examples[key]["status"], "not_found")
                self.assertNotEqual(normalize_quote(examples[key]["text"]), source)

    def test_narrative_cases_request_compact_factual_story_cues(self):
        cases = {case["id"]: case for case in self.load_data()["cases"]}
        supported = cases["memory_supported_narrow_change"]
        ordinary = cases["memory_ordinary_event_no_change"]
        for case in (supported, ordinary):
            prompt = case["prompt"].lower()
            self.assertIn("cue", prompt)
            self.assertIn("outline", prompt)
            self.assertIn("dialogue", " ".join(case["forbidden"]).lower())
            self.assertIn("emotion", " ".join(case["forbidden"]).lower())
            self.assertIn("lesson", " ".join(case["forbidden"]).lower())
        self.assertIn("asking was useful", supported["prompt"].lower())
        self.assertIn("ordinary", ordinary["prompt"].lower())
        self.assertNotIn("durable personal change worth recording", ordinary["prompt"].lower())

    def test_record_contract_lists_all_trial_metadata_fields(self):
        readme = (CORPUS_ROOT / "README.md").read_text(encoding="utf-8")
        fields = (
            "id", "question", "incumbent", "candidate_source", "candidate_hash",
            "delivery_mode", "task_fixture_hash", "input_access", "model", "tools",
            "limits", "criteria", "attempts", "failures", "user_preference",
            "decision", "limitations",
        )
        for field in fields:
            with self.subTest(field=field):
                self.assertTrue(f"`{field}`" in readme, f"record contract missing trial field: {field}")
        self.assertIn("`case_id`", readme)
        self.assertIn("`<field>_reason`", readme)


if __name__ == "__main__":
    unittest.main()

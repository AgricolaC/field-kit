#!/usr/bin/env python3
"""Unit tests for deterministic research and science verification mechanisms."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ARXIV_SCRIPT = ROOT / "plugins" / "research" / "skills" / "paper-lookup" / "scripts" / "arxiv_atom.py"
CAUSAL_LINT_SCRIPT = ROOT / "plugins" / "research" / "skills" / "hypothesis-generation" / "scripts" / "lint_causal_claims.py"
REF_CHECK_SCRIPT = ROOT / "plugins" / "research" / "skills" / "scientific-writing" / "scripts" / "check_references.py"
JATS_SCRIPT = ROOT / "plugins" / "research" / "skills" / "paper-lookup" / "scripts" / "jats_to_text.py"
OPENALEX_SCRIPT = ROOT / "plugins" / "research" / "skills" / "paper-lookup" / "scripts" / "openalex_abstract.py"


class TestArxivAtomParser(unittest.TestCase):
    def test_valid_atom_feed_parsing(self):
        sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <link href="http://arxiv.org/api/query" rel="self" type="application/atom+xml"/>
  <title type="html">ArXiv Query</title>
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/1706.03762v7</id>
    <updated>2023-08-02T01:00:00Z</updated>
    <published>2017-06-12T01:00:00Z</published>
    <title>Attention Is All You Need</title>
    <summary>The dominant sequence transduction models are based on complex recurrent or convolutional neural networks.</summary>
    <author><name>Ashish Vaswani</name></author>
    <arxiv:primary_category term="cs.CL"/>
  </entry>
</feed>"""
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input=sample_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stderr}")
        data = json.loads(p.stdout)
        self.assertEqual(data["total_results"], 1)
        self.assertEqual(len(data["entries"]), 1)
        entry = data["entries"][0]
        self.assertEqual(entry["arxiv_id"], "1706.03762")
        self.assertEqual(entry["version"], "7")
        self.assertEqual(entry["title"], "Attention Is All You Need")
        self.assertEqual(
            entry["abstract"],
            "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks.",
        )
        self.assertEqual(entry["authors"], ["Ashish Vaswani"])
        self.assertEqual(entry["primary_category"], "cs.CL")

    def test_arxiv_error_entry_exits_3(self):
        err_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <title>Error</title>
    <summary>invalid parameter value</summary>
  </entry>
</feed>"""
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input=err_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 3, "Expected exit 3 on arXiv silent-200 Error entry")
        self.assertIn("arXiv returned an error feed", p.stderr)

    def test_arxiv_rate_limiting_exits_5(self):
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input="Rate exceeded.",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 5, "Expected exit 5 on arXiv throttle plain text")
        self.assertIn("throttling", p.stderr)

    def test_arxiv_rate_limiting_with_whitespace(self):
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input="   Rate exceeded.  \n\n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 5, "Expected exit 5 on whitespace-padded throttle text")
        self.assertIn("throttling", p.stderr)

    def test_arxiv_malformed_xml_fails(self):
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input="<feed><entry>unclosed tag",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 1, "Expected exit 1 on malformed XML syntax")
        self.assertIn("not parseable as XML", p.stderr)

    def test_arxiv_empty_input_fails(self):
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input="   \n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 1, "Expected exit 1 on empty input")
        self.assertIn("input was empty", p.stderr)

    def test_arxiv_empty_feed_zero_results(self):
        empty_feed = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>0</opensearch:totalResults>
</feed>"""
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input=empty_feed,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, f"Expected 0 on empty feed, got {p.returncode}: {p.stderr}")
        data = json.loads(p.stdout)
        self.assertEqual(data["total_results"], 0)
        self.assertEqual(data["returned"], 0)
        self.assertEqual(data["entries"], [])
        self.assertIn("zero entries with HTTP 200 is arXiv's genuine no-match response", data.get("note", ""))

    def test_arxiv_ids_only_flag(self):
        multi_entry_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <opensearch:totalResults>2</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/1706.03762v7</id>
    <title>Paper One</title>
  </entry>
  <entry>
    <id>https://arxiv.org/abs/2101.00001v2</id>
    <title>Paper Two</title>
  </entry>
</feed>"""
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-", "--ids-only"],
            input=multi_entry_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        ids = p.stdout.strip().splitlines()
        self.assertEqual(ids, ["1706.03762", "2101.00001"])

    def test_arxiv_unversioned_id_and_namespace_elements(self):
        unversioned_xml = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <opensearch:totalResults>1</opensearch:totalResults>
  <entry>
    <id>https://arxiv.org/abs/2101.12345</id>
    <title>Unversioned Entry</title>
    <arxiv:doi>10.1234/test.arxiv</arxiv:doi>
    <arxiv:journal_ref>Nature 2021</arxiv:journal_ref>
    <arxiv:comment>12 pages, 4 figures</arxiv:comment>
    <link rel="alternate" type="text/html" href="https://arxiv.org/abs/2101.12345"/>
    <link rel="related" type="application/pdf" href="https://arxiv.org/pdf/2101.12345.pdf"/>
  </entry>
</feed>"""
        p = subprocess.run(
            ["python3", str(ARXIV_SCRIPT), "-"],
            input=unversioned_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        entry = data["entries"][0]
        self.assertEqual(entry["arxiv_id"], "2101.12345")
        self.assertIsNone(entry["version"])
        self.assertEqual(entry["doi"], "10.1234/test.arxiv")
        self.assertEqual(entry["journal_ref"], "Nature 2021")
        self.assertEqual(entry["comment"], "12 pages, 4 figures")
        self.assertEqual(entry["abstract_url"], "https://arxiv.org/abs/2101.12345")
        self.assertEqual(entry["pdf_url"], "https://arxiv.org/pdf/2101.12345.pdf")


class TestCausalClaimLinter(unittest.TestCase):
    def test_unmarked_causal_language_fails(self):
        content = "# Analysis\nThis intervention causes significant improvement in speed.\n"
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content)
            tmp = f.name
        try:
            p = subprocess.run(
                ["python3", str(CAUSAL_LINT_SCRIPT), tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            self.assertFalse(report["valid"])
            error_codes = [e["code"] for e in report["errors"]]
            self.assertIn("UNMARKED_CAUSAL_LANGUAGE", error_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_properly_annotated_causal_claim_passes(self):
        content = (
            "# Analysis\n"
            "[claim:causal] [estimand:ate] [identification:randomized] "
            "[confounding:assessed] [selection:assessed] [collider:assessed] [reverse-causation:assessed] "
            "The randomized drug causes symptom reduction.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content)
            tmp = f.name
        try:
            p = subprocess.run(
                ["python3", str(CAUSAL_LINT_SCRIPT), tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stdout}")
            report = json.loads(p.stdout)
            self.assertTrue(report["valid"])
            self.assertEqual(report["claim_type_counts"].get("causal"), 1)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_associational_claim_passes(self):
        content = (
            "# Analysis\n"
            "[claim:associational] High activity correlates with lower stress in our survey.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content)
            tmp = f.name
        try:
            p = subprocess.run(
                ["python3", str(CAUSAL_LINT_SCRIPT), tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stdout}")
            report = json.loads(p.stdout)
            self.assertTrue(report["valid"])
            self.assertEqual(report["claim_type_counts"].get("associational"), 1)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_causal_claim_missing_required_tags(self):
        required_tags = {
            "estimand": "CAUSAL_CLAIM_MISSING_ESTIMAND_TAG",
            "identification": "CAUSAL_CLAIM_MISSING_IDENTIFICATION_TAG",
            "confounding": "CAUSAL_CLAIM_MISSING_CONFOUNDING_TAG",
            "selection": "CAUSAL_CLAIM_MISSING_SELECTION_TAG",
            "collider": "CAUSAL_CLAIM_MISSING_COLLIDER_TAG",
            "reverse-causation": "CAUSAL_CLAIM_MISSING_REVERSE_CAUSATION_TAG",
        }
        all_tags = {
            "estimand": "[estimand:ate]",
            "identification": "[identification:randomized]",
            "confounding": "[confounding:assessed]",
            "selection": "[selection:assessed]",
            "collider": "[collider:assessed]",
            "reverse-causation": "[reverse-causation:assessed]",
        }

        for omitted_key, expected_error in required_tags.items():
            tags_to_use = [tag for k, tag in all_tags.items() if k != omitted_key]
            line = f"[claim:causal] {' '.join(tags_to_use)} Treatment causes outcome.\n"
            with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
                f.write(line)
                tmp = f.name
            try:
                p = subprocess.run(
                    ["python3", str(CAUSAL_LINT_SCRIPT), tmp],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, 1, f"Expected 1 when missing {omitted_key}")
                report = json.loads(p.stdout)
                error_codes = [e["code"] for e in report["errors"]]
                self.assertIn(expected_error, error_codes, f"Failed for omitted {omitted_key}")
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)

    def test_contradictory_estimand_and_claim_type_mismatches(self):
        # 1. Estimand tag on non-causal claim (warning)
        content_estimand_warning = (
            "[claim:associational] [estimand:ate] Survey data correlates with happiness.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content_estimand_warning)
            tmp1 = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp1], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0)
            report = json.loads(p.stdout)
            warning_codes = [w["code"] for w in report["warnings"]]
            self.assertIn("ESTIMAND_TAG_ON_NONCAUSAL_CLAIM", warning_codes)
        finally:
            if os.path.exists(tmp1):
                os.remove(tmp1)

        # 2. Causal language in non-causal claim (error)
        content_causal_in_assoc = (
            "[claim:associational] Regular exercise causes marked reduction in fatigue.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content_causal_in_assoc)
            tmp2 = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp2], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            error_codes = [e["code"] for e in report["errors"]]
            self.assertIn("CAUSAL_LANGUAGE_IN_NONCAUSAL_CLAIM", error_codes)
        finally:
            if os.path.exists(tmp2):
                os.remove(tmp2)

        # 3. Causal tag with association-only language (warning)
        content_causal_assoc_only = (
            "[claim:causal] [estimand:ate] [identification:randomized] "
            "[confounding:assessed] [selection:assessed] [collider:assessed] [reverse-causation:assessed] "
            "Treatment correlates with improvement.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content_causal_assoc_only)
            tmp3 = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp3], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0)
            report = json.loads(p.stdout)
            warning_codes = [w["code"] for w in report["warnings"]]
            self.assertIn("CAUSAL_TAG_WITH_ASSOCIATION_ONLY_LANGUAGE", warning_codes)
        finally:
            if os.path.exists(tmp3):
                os.remove(tmp3)

    def test_invalid_claim_identification_and_risk_tags(self):
        content = (
            "# Test Invalid Tags\n"
            "[claim:invalid_type] Invalid claim type line.\n"
            "[claim:causal] [identification:unsupported_method] "
            "[confounding:dubious] [selection:assessed] [collider:assessed] [reverse-causation:assessed] "
            "[claim:causal] Intervention causes change.\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(content)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            error_codes = [e["code"] for e in report["errors"]]
            self.assertIn("INVALID_CLAIM_TYPE", error_codes)
            self.assertIn("DUPLICATE_CLAIM_TAG", error_codes)
            self.assertIn("INVALID_IDENTIFICATION_TAG", error_codes)
            self.assertIn("INVALID_CONFOUNDING_STATE", error_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_multi_paragraph_markdown_and_code_blocks(self):
        doc = """# Research Findings

```python
# Code block: causes should be ignored in here
def causes_effect():
    return "leads to speed increases"
```

Here is a background paragraph explaining the motivation.

[claim:associational] Metric A correlates with metric B in observational samples.

~~~bash
# Another code fence
echo "results in failure"
~~~

The new protocol improves reliability dramatically across all tested benchmarks.
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(doc)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            self.assertFalse(report["valid"])
            errors = report["errors"]
            # Only the unannotated line outside code fence ("improves") should be flagged
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "UNMARKED_CAUSAL_LANGUAGE")
            # Line 18 in doc is the last sentence
            self.assertEqual(errors[0]["line"], 18)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_unclosed_markdown_fence_error(self):
        doc = """# Unclosed Fence Test
```python
x = 1
"""
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(doc)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            error_codes = [e["code"] for e in report["errors"]]
            self.assertIn("UNCLOSED_MARKDOWN_FENCE", error_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_comprehensive_causal_verbs_list(self):
        causal_phrases = [
            "causes failure",
            "caused degradation",
            "causal effect observed",
            "causal impact verified",
            "effect of treatment",
            "leads to success",
            "results in divergence",
            "increases latency",
            "reduces error rate",
            "prevents collisions",
            "improves precision",
            "worsens recall",
            "drives performance",
            "mediates interaction",
            "produces output",
        ]
        for phrase in causal_phrases:
            content = f"The experimental intervention {phrase} consistently.\n"
            with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
                f.write(content)
                tmp = f.name
            try:
                p = subprocess.run(["python3", str(CAUSAL_LINT_SCRIPT), tmp], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, f"Failed to flag causal phrase: {phrase}")
                report = json.loads(p.stdout)
                error_codes = [e["code"] for e in report["errors"]]
                self.assertIn("UNMARKED_CAUSAL_LANGUAGE", error_codes, f"Phrase {phrase!r} not detected")
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)


class TestReferenceValidator(unittest.TestCase):
    def test_valid_manifest_passes(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "journal_article",
                    "title": "Attention Is All You Need",
                    "authors": ["Vaswani, A."],
                    "year": 2017,
                    "locator": "pp. 1-11",
                    "confidentiality": "public",
                    "verification": {
                        "status": "verified",
                        "source_opened": True,
                        "verified_by": "Researcher",
                        "verified_on": "2026-10-16",
                    },
                    "identifiers": {
                        "doi": "10.48550/arXiv.1706.03762",
                        "isbn": "978-0-262-03384-8",
                    },
                }
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(
                ["python3", str(REF_CHECK_SCRIPT), tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stdout}")
            report = json.loads(p.stdout)
            self.assertEqual(report["status"], "pass")
            self.assertEqual(report["summary"]["sources_checked"], 1)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_duplicate_and_invalid_isbn_flags_errors(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "book",
                    "title": "Book One",
                    "authors": ["Author One"],
                    "year": 2020,
                    "locator": "p. 50",
                    "confidentiality": "public",
                    "verification": {
                        "status": "verified",
                        "source_opened": True,
                        "verified_by": "Researcher",
                        "verified_on": "2026-10-16",
                    },
                    "identifiers": {
                        "isbn": "978-0-000-00000-0",  # Invalid checksum
                    },
                },
                {
                    "evidence_id": "E002",
                    "source_type": "journal_article",
                    "title": "Book Two",
                    "authors": ["Author Two"],
                    "year": 2021,
                    "locator": "p. 20",
                    "confidentiality": "public",
                    "verification": {
                        "status": "verified",
                        "source_opened": True,
                        "verified_by": "Researcher",
                        "verified_on": "2026-10-16",
                    },
                    "identifiers": {
                        "doi": "10.1234/sample.doi",
                        "isbn": "978-0-262-03384-8",
                    },
                },
                {
                    "evidence_id": "E003",
                    "source_type": "journal_article",
                    "title": "Book Three",
                    "authors": ["Author Three"],
                    "year": 2022,
                    "locator": "p. 30",
                    "confidentiality": "public",
                    "verification": {
                        "status": "verified",
                        "source_opened": True,
                        "verified_by": "Researcher",
                        "verified_on": "2026-10-16",
                    },
                    "identifiers": {
                        "doi": "10.1234/sample.doi",  # Duplicate DOI
                        "isbn": "9780262033848",      # Duplicate ISBN (hyphen-insensitive)
                    },
                },
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(
                ["python3", str(REF_CHECK_SCRIPT), tmp],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            self.assertEqual(report["status"], "fail")
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("MALFORMED_ISBN", issue_codes)
            self.assertIn("DUPLICATE_ISBN", issue_codes)
            self.assertIn("DUPLICATE_DOI", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_invalid_doi_formats_and_prefix_normalization(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "journal_article",
                    "title": "Paper One",
                    "authors": ["Author One"],
                    "year": 2020,
                    "locator": "p. 1",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "not-a-valid-doi"},
                },
                {
                    "evidence_id": "E002",
                    "source_type": "journal_article",
                    "title": "Paper Two",
                    "authors": ["Author Two"],
                    "year": 2021,
                    "locator": "p. 2",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "https://doi.org/10.1000/182"},
                },
                {
                    "evidence_id": "E003",
                    "source_type": "journal_article",
                    "title": "Paper Three",
                    "authors": ["Author Three"],
                    "year": 2022,
                    "locator": "p. 3",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "doi:10.1000/182."},  # Normalizes to identical 10.1000/182
                },
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("MALFORMED_DOI", issue_codes)
            self.assertIn("DUPLICATE_DOI", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_invalid_and_duplicate_pmid_pmcid(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "journal_article",
                    "title": "Bio Paper 1",
                    "authors": ["Author A"],
                    "year": 2021,
                    "locator": "p. 10",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"pmid": "invalid_pmid", "pmcid": "123456"},  # Missing PMC prefix
                },
                {
                    "evidence_id": "E002",
                    "source_type": "journal_article",
                    "title": "Bio Paper 2",
                    "authors": ["Author B"],
                    "year": 2022,
                    "locator": "p. 20",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"pmid": "12345678", "pmcid": "PMC9876543"},
                },
                {
                    "evidence_id": "E003",
                    "source_type": "journal_article",
                    "title": "Bio Paper 3",
                    "authors": ["Author C"],
                    "year": 2023,
                    "locator": "p. 30",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"pmid": "12345678", "pmcid": "PMC9876543"},  # Duplicate pmid & pmcid
                },
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("MALFORMED_PMID", issue_codes)
            self.assertIn("MALFORMED_PMCID", issue_codes)
            self.assertIn("DUPLICATE_PMID", issue_codes)
            self.assertIn("DUPLICATE_PMCID", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_missing_and_placeholder_author_and_title(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "journal_article",
                    "title": "TODO",  # Placeholder title
                    "authors": ["TBD"],  # Placeholder author
                    "year": 2020,
                    "locator": "TK",  # Placeholder locator
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "10.1234/example"},
                }
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("MISSING_VERIFIED_VALUE", issue_codes)
            self.assertIn("INVALID_SOURCE_AUTHOR", issue_codes)
            self.assertIn("MISSING_SOURCE_LOCATOR", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_invalid_year_validation(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "journal_article",
                    "title": "Old Paper",
                    "authors": ["Old Author"],
                    "year": 850,  # year < 1000
                    "locator": "p. 1",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "10.1234/old"},
                },
                {
                    "evidence_id": "E002",
                    "source_type": "journal_article",
                    "title": "Future Paper",
                    "authors": ["Future Author"],
                    "year": 2200,  # year > 2100
                    "locator": "p. 2",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "10.1234/future"},
                },
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("INVALID_SOURCE_YEAR", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_schema_validations_and_unknown_fields(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "INVALID_ID_FORMAT",  # Not E[0-9]{3,8}
                    "source_type": "unregistered_type",
                    "title": "Valid Title",
                    "authors": ["Valid Author"],
                    "year": 2021,
                    "locator": "p. 1",
                    "confidentiality": "top_secret",  # Invalid confidentiality
                    "verification": {"status": "unverified"},
                    "identifiers": {"doi": "10.1234/example"},
                    "extra_unexpected_field": "disallowed",
                }
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            report = json.loads(p.stdout)
            issue_codes = [issue["code"] for issue in report["issues"]]
            self.assertIn("INVALID_EVIDENCE_ID", issue_codes)
            self.assertIn("INVALID_SOURCE_TYPE", issue_codes)
            self.assertIn("INVALID_CONFIDENTIALITY_CLASS", issue_codes)
            self.assertIn("UNKNOWN_SCHEMA_FIELD", issue_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_missing_identifiers_warning(self):
        manifest = {
            "schema_version": "1.0",
            "sources": [
                {
                    "evidence_id": "E001",
                    "source_type": "report",
                    "title": "Internal Technical Report",
                    "authors": ["Engineer One"],
                    "year": 2023,
                    "locator": "pp. 1-10",
                    "confidentiality": "public",
                    "verification": {"status": "unverified"},
                    "identifiers": {},  # Empty identifiers
                }
            ],
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(manifest, f)
            tmp = f.name
        try:
            p = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, "Warnings alone should not cause exit code 1")
            report = json.loads(p.stdout)
            self.assertEqual(report["status"], "pass")
            warning_codes = [i["code"] for i in report["issues"] if i["severity"] == "warning"]
            self.assertIn("NO_IDENTIFIER_TO_CHECK", warning_codes)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def test_exit_code_semantics(self):
        # 1. Non-existent file
        p1 = subprocess.run(["python3", str(REF_CHECK_SCRIPT), "non_existent_file.json"], capture_output=True, text=True)
        self.assertEqual(p1.returncode, 1)
        r1 = json.loads(p1.stdout)
        self.assertEqual(r1["status"], "fail")
        self.assertEqual(r1["issues"][0]["code"], "INVALID_INPUT")

        # 2. Unsupported schema version
        bad_version = {"schema_version": "2.0", "sources": []}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(bad_version, f)
            tmp = f.name
        try:
            p2 = subprocess.run(["python3", str(REF_CHECK_SCRIPT), tmp], capture_output=True, text=True)
            self.assertEqual(p2.returncode, 1)
            r2 = json.loads(p2.stdout)
            self.assertEqual(r2["status"], "fail")
            self.assertEqual(r2["issues"][0]["code"], "INVALID_INPUT")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


class TestJatsToText(unittest.TestCase):
    def test_valid_jats_full_text_conversion(self):
        sample_jats = """<?xml version="1.0" encoding="UTF-8"?>
<pmc-articleset>
  <article xmlns:xlink="http://www.w3.org/1999/xlink">
    <front>
      <article-meta>
        <title-group>
          <article-title>Mechanisms of Cellular Respiration</article-title>
        </title-group>
        <contrib-group>
          <contrib contrib-type="author">
            <name><surname>Curie</surname><given-names>Marie</given-names></name>
          </contrib>
        </contrib-group>
        <article-id pub-id-type="pmcid">PMC7000001</article-id>
        <article-id pub-id-type="doi">10.1038/sample.doi</article-id>
        <abstract><p>This study investigates cellular respiration dynamics.</p></abstract>
      </article-meta>
    </front>
    <body>
      <sec sec-type="intro">
        <title>Introduction</title>
        <p>Cellular respiration is fundamental to all aerobic life.</p>
      </sec>
      <sec sec-type="methods">
        <title>Methods</title>
        <p>We measured oxygen consumption under controlled temperatures.</p>
      </sec>
    </body>
  </article>
</pmc-articleset>"""
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-"],
            input=sample_jats,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stderr}")
        data = json.loads(p.stdout)
        self.assertTrue(data["full_text_available"])
        self.assertEqual(data["metadata"]["title"], "Mechanisms of Cellular Respiration")
        self.assertEqual(data["metadata"]["pmcid"], "PMC7000001")
        self.assertEqual(data["metadata"]["doi"], "10.1038/sample.doi")
        self.assertEqual(data["metadata"]["authors"], ["Marie Curie"])
        self.assertEqual(data["section_count"], 2)
        self.assertEqual(data["sections"][0]["title"], "Introduction")
        self.assertEqual(
            data["sections"][0]["text"],
            "Introduction Cellular respiration is fundamental to all aerobic life.",
        )
        self.assertEqual(data["sections"][1]["title"], "Methods")
        self.assertEqual(data["sections"][1]["sec_type"], "methods")

    def test_metadata_only_without_body_exits_2(self):
        metadata_only_xml = """<?xml version="1.0" encoding="UTF-8"?>
<!-- The publisher of this article does not allow downloading full text -->
<pmc-articleset>
  <article>
    <front>
      <article-meta>
        <title-group><article-title>Closed Access Article</article-title></title-group>
        <article-id pub-id-type="pmcid">PMC9999999</article-id>
      </article-meta>
    </front>
  </article>
</pmc-articleset>"""
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-"],
            input=metadata_only_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 2, "Expected exit 2 on bodyless metadata-only JATS")
        self.assertIn("no <body> element", p.stderr)
        data = json.loads(p.stdout)
        self.assertFalse(data["full_text_available"])
        self.assertIn("does not allow downloading", data["reason"])
        self.assertEqual(data["metadata"]["pmcid"], "PMC9999999")

    def test_metadata_only_with_allow_flag_exits_0(self):
        metadata_only_xml = """<?xml version="1.0" encoding="UTF-8"?>
<article>
  <front>
    <article-meta>
      <title-group><article-title>Permitted Metadata Only</article-title></title-group>
    </article-meta>
  </front>
</article>"""
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-", "--allow-metadata-only"],
            input=metadata_only_xml,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, f"Expected 0 with --allow-metadata-only, got {p.returncode}")
        data = json.loads(p.stdout)
        self.assertFalse(data["full_text_available"])
        self.assertEqual(data["metadata"]["title"], "Permitted Metadata Only")

    def test_section_filtering(self):
        sample_jats = """<?xml version="1.0" encoding="UTF-8"?>
<article>
  <body>
    <sec><title>Background</title><p>Initial context.</p></sec>
    <sec sec-type="materials|methods"><title>Experimental Setup</title><p>Lab details.</p></sec>
    <sec><title>Conclusion</title><p>Final thoughts.</p></sec>
  </body>
</article>"""
        # Filter matching sec-type
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-", "--sections", "methods"],
            input=sample_jats,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        self.assertEqual(data["section_count"], 1)
        self.assertEqual(data["sections"][0]["title"], "Experimental Setup")

        # Filter with no match exits 1
        p_fail = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-", "--sections", "nonexistent"],
            input=sample_jats,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_fail.returncode, 1)
        self.assertIn("no section matched", p_fail.stderr)

    def test_text_only_mode(self):
        sample_jats = """<?xml version="1.0" encoding="UTF-8"?>
<article>
  <front>
    <article-meta>
      <title-group><article-title>Article Header Title</article-title></title-group>
    </article-meta>
  </front>
  <body>
    <sec><title>Section Heading</title><p>Section paragraph content.</p></sec>
  </body>
</article>"""
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-", "--text-only"],
            input=sample_jats,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        self.assertIn("Article Header Title", p.stdout)
        self.assertIn("Section Heading", p.stdout)
        self.assertIn("Section paragraph content.", p.stdout)

    def test_malformed_xml_and_missing_article_fails(self):
        # Malformed XML
        p1 = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-"],
            input="<incomplete xml",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p1.returncode, 1)
        self.assertIn("not parseable as XML", p1.stderr)

        # XML with no <article> element
        p2 = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-"],
            input="<wrongroot><title>No Article Here</title></wrongroot>",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p2.returncode, 1)
        self.assertIn("no <article> element", p2.stderr)

    def test_skip_tags_inline_formatting(self):
        sample_jats = """<?xml version="1.0" encoding="UTF-8"?>
<article>
  <body>
    <sec>
      <title>Observations</title>
      <p>A significant effect was observed <xref ref-type="bibr" rid="B1">[1]</xref> during the trial. <label>Table 1</label> Data follows.</p>
    </sec>
  </body>
</article>"""
        p = subprocess.run(
            ["python3", str(JATS_SCRIPT), "-"],
            input=sample_jats,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        sec_text = data["sections"][0]["text"]
        # [1] and Table 1 should be stripped, but tail text "during the trial. Data follows." preserved
        self.assertNotIn("[1]", sec_text)
        self.assertNotIn("Table 1", sec_text)
        self.assertIn("observed during the trial. Data follows.", sec_text)


class TestOpenAlexAbstract(unittest.TestCase):
    def test_normal_abstract_reconstruction(self):
        payload = {
            "id": "https://openalex.org/W12345",
            "doi": "https://doi.org/10.1234/test",
            "title": "Deep Learning Architectures",
            "publication_year": 2024,
            "abstract_inverted_index": {
                "Deep": [0],
                "learning": [1],
                "models": [2],
                "perform": [3],
                "remarkably": [4],
                "well.": [5],
            },
        }
        p = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0, f"Expected 0, got {p.returncode}: {p.stderr}")
        data = json.loads(p.stdout)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["with_abstract"], 1)
        work = data["works"][0]
        self.assertEqual(work["id"], "https://openalex.org/W12345")
        self.assertEqual(work["doi"], "https://doi.org/10.1234/test")
        self.assertEqual(work["title"], "Deep Learning Architectures")
        self.assertEqual(work["abstract"], "Deep learning models perform remarkably well.")
        self.assertEqual(work["abstract_word_count"], 6)
        self.assertNotIn("abstract_warnings", work)

    def test_token_collision_at_same_position(self):
        payload = {
            "id": "https://openalex.org/W1",
            "title": "Colliding Tokens Work",
            "abstract_inverted_index": {
                "Neural": [0],
                "Deep": [0],  # Collision at position 0
                "Networks": [1],
            },
        }
        p = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        work = data["works"][0]
        # Both words at position 0 are kept in index order
        self.assertIn("Neural", work["abstract"])
        self.assertIn("Deep", work["abstract"])
        self.assertIn("Networks", work["abstract"])
        warnings = work.get("abstract_warnings", [])
        self.assertTrue(any("claimed by more than one token" in w for w in warnings))

    def test_gaps_and_non_zero_start_warnings(self):
        payload = {
            "id": "https://openalex.org/W2",
            "title": "Gapped Abstract Work",
            "abstract_inverted_index": {
                "Middle": [2],  # Starts at 2
                "End": [4],     # Gap at position 3
            },
        }
        p = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        work = data["works"][0]
        self.assertEqual(work["abstract"], "Middle End")
        warnings = work.get("abstract_warnings", [])
        self.assertTrue(any("starts at position 2" in w for w in warnings))
        self.assertTrue(any("absent from the index" in w for w in warnings))

    def test_various_input_shapes(self):
        w1 = {"id": "https://openalex.org/W1", "title": "Paper 1", "abstract_inverted_index": {"One": [0]}}
        w2 = {"id": "https://openalex.org/W2", "title": "Paper 2", "abstract_inverted_index": {"Two": [0]}}

        # Bare list of works
        p_list = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps([w1, w2]),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_list.returncode, 0)
        data_list = json.loads(p_list.stdout)
        self.assertEqual(data_list["count"], 2)

        # /works API envelope
        envelope = {"meta": {"count": 2, "page": 1}, "results": [w1, w2]}
        p_env = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps(envelope),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_env.returncode, 0)
        data_env = json.loads(p_env.stdout)
        self.assertEqual(data_env["count"], 2)

    def test_missing_abstract_handling(self):
        payload = {
            "id": "https://openalex.org/W3",
            "title": "Paper Without Abstract",
            "abstract_inverted_index": None,
        }
        p = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        data = json.loads(p.stdout)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["with_abstract"], 0)
        work = data["works"][0]
        self.assertIsNone(work["abstract"])
        self.assertTrue(any("no abstract_inverted_index" in w for w in work["abstract_warnings"]))

    def test_text_only_mode(self):
        payload = [
            {"id": "W1", "abstract_inverted_index": {"First": [0], "abstract.": [1]}},
            {"id": "W2", "abstract_inverted_index": {"Second": [0], "abstract.": [1]}},
        ]
        p = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-", "--text-only"],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 0)
        expected = "First abstract.\n\nSecond abstract.\n"
        self.assertEqual(p.stdout, expected)

    def test_invalid_json_and_empty_payload_fails(self):
        # Invalid JSON
        p_bad_json = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input="{not valid json",
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_bad_json.returncode, 1)
        self.assertIn("not valid JSON", p_bad_json.stderr)

        # Empty payload
        p_empty = subprocess.run(
            ["python3", str(OPENALEX_SCRIPT), "-"],
            input=json.dumps([]),
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_empty.returncode, 1)
        self.assertIn("payload contained no work objects", p_empty.stderr)


if __name__ == "__main__":
    unittest.main()

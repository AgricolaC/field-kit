#!/usr/bin/env python3
"""
test_ingest_principles.py —— Unit tests for offline rule-based principle extraction.
Verifies YAML frontmatter stripping, structural anchor extraction, math false-positive
rejection, and method labeling.
"""

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from ingest_principles import _rule_based_extract, extract_principles


class TestIngestPrinciples(unittest.TestCase):
    def test_no_frontmatter_leakage_as_claims(self):
        content = """---
type: principle
date-created: 2026-09-03
date-updated: 2026-09-10
---

# Vault Principles
Some general introduction without temporal markers.
"""
        extracted = _rule_based_extract("Vault Principles", content)
        contents = [p["content"] for p in extracted]
        for c in contents:
            self.assertNotIn("date-created", c)
            self.assertNotIn("date-updated", c)

    def test_extract_substantive_anchored_principles(self):
        content = """---
type: principle
---
# 🏛️ Core Vault Principles

### Principle 1: Separate Mechanical Friction from Germane Cognition
- Core Invariant: The machine absorbs 100% of formatting friction; human bandwidth is reserved strictly for high-order comprehension.
- Machine never delegates formatting or regex cleanup back to the human.
- Human bandwidth must focus on deriving proofs from first principles.
"""
        extracted = _rule_based_extract("Vault Principles", content)
        self.assertGreater(len(extracted), 0, "Should extract substantive principles")
        types = [p["type"] for p in extracted]
        self.assertIn("principle", types)

        texts = " ".join([p["content"] for p in extracted])
        self.assertTrue(
            "machine absorbs" in texts.lower() or "friction from germane" in texts.lower(),
            f"Expected key invariant extracted, got: {texts}"
        )

    def test_reject_math_definitions_and_course_admin(self):
        math_content = """# Linear Algebra & Metric Spaces
A basis is like the $x, y, z$ axes in standard Euclidean space.
The standard deviation of the dot product is therefore:
$$\\sigma = \\sqrt{\\frac{1}{N} \\sum (x_i - \\mu)^2}$$
● Each group must provide a permanent link to the group presentation slides.
"""
        extracted = _rule_based_extract("Math Note", math_content)
        self.assertEqual(len(extracted), 0, f"Expected 0 extractions from math note, got: {extracted}")

    def test_extract_principles_returns_rule_method(self):
        content = """# Architecture Guide
## Core Invariants
1. **Single Vault Canon**: This repository is the sole canonical source of truth.
"""
        principles, method = extract_principles("Architecture Guide", content)
        self.assertEqual(method, "rule")
        self.assertEqual(len(principles), 1)
        self.assertIn("Single Vault Canon", principles[0]["content"])


if __name__ == "__main__":
    unittest.main()

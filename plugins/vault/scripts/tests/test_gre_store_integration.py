#!/usr/bin/env python3
"""End-to-end integration tests for GRE Telemetry Store, Smart Sprints, and Projection Parity."""

import datetime
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gre import (
    GRETelemetryStore,
    AttemptRecord,
    seed_taxonomy,
    score_section,
)
from gre.seed import (
    ALL_ARCHETYPES,
    EXTENDED_ARCHETYPES,
    FOUNDATIONAL_ARCHETYPES,
)
from projection import EXPECTED_SYNC_FILES


class TestGREStoreIntegration(unittest.TestCase):

    def setUp(self):
        self.store = GRETelemetryStore(":memory:")
        self.store.init_db()

    def tearDown(self):
        self.store.close()

    def test_taxonomy_seeding(self):
        count = seed_taxonomy(self.store)
        self.assertEqual(count, len(ALL_ARCHETYPES))
        self.assertEqual(count, 83)

        quant_archs = self.store.list_archetypes(domain="quant")
        verbal_archs = self.store.list_archetypes(domain="verbal")
        self.assertEqual(len(quant_archs), 60)
        self.assertEqual(len(verbal_archs), 23)

    def test_foundational_archetypes_preserved_unchanged(self):
        expected_foundational = [
            (
                "quant:qc:algebra",
                "quant",
                "QC",
                "Quantitative Comparison: Algebraic expressions, quadratics, equations, inequalities",
            ),
            (
                "quant:qc:geometry",
                "quant",
                "QC",
                "Quantitative Comparison: Coordinate geometry, polygons, circles, 3D solids",
            ),
            (
                "quant:qc:arithmetic",
                "quant",
                "QC",
                "Quantitative Comparison: Number properties, divisibility, percentages, ratios",
            ),
            (
                "quant:mc:word_problems",
                "quant",
                "MC",
                "Multiple Choice: Rates, work, mixtures, sets, Venn diagrams",
            ),
            (
                "quant:mc:data_interpretation",
                "quant",
                "MC",
                "Multiple Choice: Graphical interpretation, tables, charts, statistics",
            ),
            (
                "quant:numeric:algebra",
                "quant",
                "Numeric",
                "Numeric Entry: Pure algebraic calculation, equation solving",
            ),
            (
                "quant:numeric:counting_probability",
                "quant",
                "Numeric",
                "Numeric Entry: Combinatorics, permutations, combinations, and probability",
            ),
            (
                "verbal:tc:single_blank",
                "verbal",
                "TC",
                "Text Completion: Single blank context clues and vocabulary",
            ),
            (
                "verbal:tc:double_blank",
                "verbal",
                "TC",
                "Text Completion: Double blank structure, transition markers, and contrast",
            ),
            (
                "verbal:tc:triple_blank",
                "verbal",
                "TC",
                "Text Completion: Triple blank multi-clause logic and tone consistency",
            ),
            (
                "verbal:se:synonym_pairs",
                "verbal",
                "SE",
                "Sentence Equivalence: Dual blank parallel reasoning and synonym pairs",
            ),
            (
                "verbal:rc:primary_purpose",
                "verbal",
                "RC",
                "Reading Comprehension: Main idea, primary purpose, passage structure",
            ),
            (
                "verbal:rc:detail_inference",
                "verbal",
                "RC",
                "Reading Comprehension: Specific detail retrieval and logical inference",
            ),
            (
                "verbal:rc:critical_reasoning",
                "verbal",
                "RC",
                "Reading Comprehension: Argument analysis, strengthen/weaken claims",
            ),
        ]
        actual = [
            (a["id"], a["domain"], a["measure"], a["description"])
            for a in FOUNDATIONAL_ARCHETYPES
        ]
        self.assertEqual(actual, expected_foundational)

    def test_extended_and_all_archetypes_taxonomy(self):
        self.assertEqual(ALL_ARCHETYPES, FOUNDATIONAL_ARCHETYPES + EXTENDED_ARCHETYPES)
        self.assertEqual(len(EXTENDED_ARCHETYPES), 69)
        self.assertEqual(len(ALL_ARCHETYPES), 83)

        ids = [a["id"] for a in ALL_ARCHETYPES]
        self.assertEqual(len(ids), len(set(ids)))

        multi_measure_clusters = [
            "number_properties",
            "remainders",
            "fractions_decimals",
            "number_lines",
            "percents_ratios_rates",
            "inequalities_abs",
            "quadratics_roots",
            "exponents_radicals",
            "equations_expressions",
            "sequences_functions",
            "coordinate_geometry",
            "lines_angles_triangles",
            "circles_polygons_solids",
            "statistics_sd",
            "overlapping_sets",
            "logical_reasoning",
        ]
        quant_measures = ("QC", "MC", "Numeric")

        expected_extended = {}
        for cluster in multi_measure_clusters:
            for measure in quant_measures:
                arch_id = f"quant:{measure.lower()}:{cluster}"
                expected_extended[arch_id] = ("quant", measure)

        expected_extended["quant:qc:counting_probability"] = ("quant", "QC")
        expected_extended["quant:mc:counting_probability"] = ("quant", "MC")
        expected_extended["quant:qc:data_interpretation"] = ("quant", "QC")
        expected_extended["quant:numeric:data_interpretation"] = ("quant", "Numeric")
        expected_extended["quant:mc:multi_bound_range"] = ("quant", "MC")

        expected_extended.update({
            "verbal:tc:contrast_polarity": ("verbal", "TC"),
            "verbal:tc:cause_effect": ("verbal", "TC"),
            "verbal:tc:definition_similarity": ("verbal", "TC"),
            "verbal:se:contrast_polarity": ("verbal", "SE"),
            "verbal:se:cause_effect": ("verbal", "SE"),
            "verbal:se:definition_similarity": ("verbal", "SE"),
            "verbal:rc:vocab_in_context": ("verbal", "RC"),
            "verbal:rc:purpose_structure": ("verbal", "RC"),
            "verbal:rc:weaken_argument": ("verbal", "RC"),
            "verbal:rc:strengthen_argument": ("verbal", "RC"),
            "verbal:rc:assumption": ("verbal", "RC"),
            "verbal:rc:resolve_paradox": ("verbal", "RC"),
            "verbal:rc:method_of_reasoning": ("verbal", "RC"),
            "verbal:rc:comparison_contrast": ("verbal", "RC"),
            "verbal:rc:reasons_results": ("verbal", "RC"),
            "verbal:rc:parallel_reasoning": ("verbal", "RC"),
        })

        actual_extended = {a["id"]: (a["domain"], a["measure"]) for a in EXTENDED_ARCHETYPES}
        self.assertEqual(actual_extended, expected_extended)

        # Merged RC archetypes from prior draft must not exist
        self.assertNotIn("verbal:rc:paradox_method", actual_extended)
        self.assertNotIn("verbal:rc:strengthen_assumption", actual_extended)

        # Every entry must have a non-empty description and pass real SQLite CHECK constraints
        for arch in ALL_ARCHETYPES:
            self.assertTrue(arch["description"].strip())
            expected_prefix = f"{arch['domain']}:{arch['measure'].lower()}:"
            self.assertTrue(
                arch["id"].startswith(expected_prefix),
                f"{arch['id']} does not start with {expected_prefix}",
            )

        seed_taxonomy(self.store)
        self.assertEqual(len(self.store.list_archetypes()), len(ALL_ARCHETYPES))

    def test_seed_taxonomy_foundational_only_and_idempotency(self):
        first_count = seed_taxonomy(self.store, include_extended=False)
        self.assertEqual(first_count, 14)
        self.assertEqual(len(self.store.list_archetypes()), 14)

        second_count = seed_taxonomy(self.store, include_extended=False)
        self.assertEqual(second_count, 14)
        self.assertEqual(len(self.store.list_archetypes()), 14)

        # Upgrading an existing foundational store to full taxonomy stays idempotent
        full_count = seed_taxonomy(self.store, include_extended=True)
        self.assertEqual(full_count, 83)
        self.assertEqual(len(self.store.list_archetypes()), 83)

        repeat_full = seed_taxonomy(self.store)
        self.assertEqual(repeat_full, 83)
        self.assertEqual(len(self.store.list_archetypes()), 83)

    def test_smart_sprint_targets_lapsed_archetypes_and_quarantines_excluded(self):
        seed_taxonomy(self.store)

        # Create 2 items under quant:qc:algebra
        self.store.create_item(
            id="item_alg_1",
            archetype_id="quant:qc:algebra",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Stem", "answer": "A"},
            b_difficulty=150.0,
            due_timestamp=1000
        )
        self.store.create_item(
            id="item_alg_2",
            archetype_id="quant:qc:algebra",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Stem 2", "answer": "B"},
            b_difficulty=152.0,
            due_timestamp=1000
        )

        # Create 1 item under quant:qc:geometry
        self.store.create_item(
            id="item_geom_1",
            archetype_id="quant:qc:geometry",
            provenance="ets_published",
            source="gre-math-review.pdf",
            question_type="QC",
            question_data={"stem": "Geom", "answer": "C"},
            b_difficulty=150.0,
            due_timestamp=1000
        )

        # Create 1 EXCLUDED item under quant:qc:algebra (should be quarantined!)
        self.store.create_item(
            id="item_alg_excluded",
            archetype_id="quant:qc:algebra",
            provenance="excluded",
            source="Authentic_2025_Sitting.md",
            question_type="QC",
            question_data={"stem": "Recall", "answer": "D"},
            b_difficulty=155.0,
            due_timestamp=500
        )

        # Simulate 2 lapses on item_alg_1 (quant:qc:algebra)
        self.store.record_attempt("item_alg_1", latency_seconds=60.0, result=0, scaffold_tier=0, timestamp=1000)
        self.store.record_attempt("item_alg_1", latency_seconds=60.0, result=0, scaffold_tier=0, timestamp=2000)

        # Request a smart sprint of 2 items
        sprint_items = self.store.get_smart_sprint_items(count=2, domain="quant", now_timestamp=5000)
        self.assertEqual(len(sprint_items), 2)

        sprint_ids = [it["id"] for it in sprint_items]
        # Most lapsed archetype is quant:qc:algebra
        self.assertIn("item_alg_1", sprint_ids)
        # Excluded recall must NEVER be served
        self.assertNotIn("item_alg_excluded", sprint_ids)

    def test_full_cycle_engine_and_store(self):
        seed_taxonomy(self.store)

        # 1. Score mock section with pure facade
        sec_result = score_section(10, 14)
        self.assertEqual(sec_result.route, "hard")
        self.assertEqual(sec_result.total_raw, 24)

        # 2. Record section run in store
        self.store.record_section_run(
            id="mock_run_1",
            timestamp=1700000000,
            domain="quant",
            s1_raw=10,
            s2_routed_pool=sec_result.route,
            s2_raw=14,
            estimated_theta=sec_result.theta,
            scaled_score=sec_result.scaled_score,
            response_vector=[]
        )

        # 3. Record ability estimate
        self.store.record_ability(
            domain="quant",
            theta=sec_result.theta,
            standard_error=sec_result.standard_error,
            source_event="mock_exam",
            section_run_id="mock_run_1",
            timestamp=1700000000
        )

        # 4. Verify telemetry
        run = self.store.get_section_run("mock_run_1")
        self.assertEqual(run["scaled_score"], sec_result.scaled_score)

        ability = self.store.get_latest_ability("quant")
        self.assertAlmostEqual(ability["theta"], sec_result.theta)
        self.assertAlmostEqual(ability["standard_error"], sec_result.standard_error)


    def test_official_guide_matrix_topics_covered_in_every_observed_measure(self):
        vault_root = Path(
            os.environ.get("VAULT_ROOT", str(Path.home() / "Vaults" / "Obsidian Vault"))
        )
        matrix_path = (
            vault_root
            / "30_Academic Operations"
            / "GRE"
            / "resources"
            / "gre-official-guide-matrix.json"
        )
        if not matrix_path.exists():
            self.skipTest(f"Official Guide matrix JSON not available at {matrix_path}")

        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        seeded_ids = {a["id"] for a in ALL_ARCHETYPES}

        quant_topic_to_cluster = {
            "Data Analysis": "data_interpretation",
            "Fractions": "fractions_decimals",
            "Decimals": "fractions_decimals",
            "Number Lines": "number_lines",
            "Logical Reasoning": "logical_reasoning",
            "Number Properties": "number_properties",
            "Remainders": "remainders",
            "Percents": "percents_ratios_rates",
            "Percent Change": "percents_ratios_rates",
            "Ratios": "percents_ratios_rates",
            "Proportions": "percents_ratios_rates",
            "Rates": "percents_ratios_rates",
            "Inequalities": "inequalities_abs",
            "Absolute Value": "inequalities_abs",
            "Quadratic Equations": "quadratics_roots",
            "Roots and Radicals": "quadratics_roots",
            "Exponents": "exponents_radicals",
            "Scientific Notation": "exponents_radicals",
            "Equations": "equations_expressions",
            "Expressions": "equations_expressions",
            "Systems of Equations": "equations_expressions",
            "Symbolic Functions": "equations_expressions",
            "Sequences": "sequences_functions",
            "Functions (Algebra II)": "sequences_functions",
            "Lines": "coordinate_geometry",
            "Functions (Coordinate Geometry)": "coordinate_geometry",
            "Lines and Angles": "lines_angles_triangles",
            "Triangles": "lines_angles_triangles",
            "Quadrilaterals": "circles_polygons_solids",
            "Circles": "circles_polygons_solids",
            "Polygons": "circles_polygons_solids",
            "Geometric Solids": "circles_polygons_solids",
            "Figures": "circles_polygons_solids",
            "Average": "statistics_sd",
            "Median": "statistics_sd",
            "Mode": "statistics_sd",
            "Range": "statistics_sd",
            "Standard Deviation": "statistics_sd",
            "Overlapping Groups": "overlapping_sets",
            "Counting Problems": "counting_probability",
            "Probability": "counting_probability",
        }
        quant_fmt_to_measure = {
            "QUANT COMP": "QC",
            "SELECT ONE": "MC",
            "SELECT ONE OR MORE": "MC",
            "NUMERIC ENTRY": "Numeric",
        }

        for item in matrix["quant"]:
            measures = [
                quant_fmt_to_measure[fmt]
                for fmt in item["formats"]
                if fmt in quant_fmt_to_measure
            ]
            for topic in item["topics"]:
                self.assertIn(topic, quant_topic_to_cluster, f"Unmapped Quant topic: {topic}")
                cluster = quant_topic_to_cluster[topic]
                for measure in measures:
                    arch_id = f"quant:{measure.lower()}:{cluster}"
                    self.assertIn(
                        arch_id,
                        seeded_ids,
                        f"Missing Quant archetype {arch_id} for topic {topic} ({item})",
                    )

        fib_topic_to_slug = {
            "Contrast": "contrast_polarity",
            "Cause and Effect": "cause_effect",
            "Definition": "definition_similarity",
            "Similarity": "definition_similarity",
        }
        for item in matrix["verbal_fib"]:
            measure = "se" if "SENTENCE EQUIVALENCE" in item["formats"] else "tc"
            for topic in item["topics"]:
                self.assertIn(topic, fib_topic_to_slug, f"Unmapped FIB topic: {topic}")
                arch_id = f"verbal:{measure}:{fib_topic_to_slug[topic]}"
                self.assertIn(arch_id, seeded_ids, f"Missing FIB archetype {arch_id}")

        rc_topic_to_id = {
            "Main Idea (Lit Comp)": "verbal:rc:primary_purpose",
            "Inference (Ext Reas)": "verbal:rc:detail_inference",
            "Facts and Details (Lit Comp)": "verbal:rc:detail_inference",
            "Vocabulary-In-Context": "verbal:rc:vocab_in_context",
            "Purpose (Ext Reas)": "verbal:rc:purpose_structure",
            "Weaken (Argue)": "verbal:rc:weaken_argument",
            "Strengthen (Argue)": "verbal:rc:strengthen_argument",
            "Assumption (Argue)": "verbal:rc:assumption",
            "Resolve the Paradox (Argue)": "verbal:rc:resolve_paradox",
            "Method of Reasoning (Argue)": "verbal:rc:method_of_reasoning",
            "Comparison and Contrast (Lit Comp)": "verbal:rc:comparison_contrast",
            "Reasons and Results (Lit Comp)": "verbal:rc:reasons_results",
            "Parallel Reasoning (Ext Reas)": "verbal:rc:parallel_reasoning",
        }
        for item in matrix["verbal_rc"]:
            for topic in item["topics"]:
                self.assertIn(topic, rc_topic_to_id, f"Unmapped RC topic: {topic}")
                self.assertIn(rc_topic_to_id[topic], seeded_ids)

    def test_projection_manifest_registers_gre_package(self):
        expected_gre_files = {
            "gre/__init__.py",
            "gre/rasch.py",
            "gre/equating.py",
            "gre/rating.py",
            "gre/scheduling.py",
            "gre/store.py",
            "gre/seed.py",
            "gre_engine.py",
        }
        self.assertTrue(expected_gre_files.issubset(EXPECTED_SYNC_FILES))


if __name__ == "__main__":
    unittest.main()

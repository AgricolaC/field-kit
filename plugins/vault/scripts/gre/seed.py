#!/usr/bin/env python3
"""
gre/seed.py — Official GRE Question Taxonomy Seeder.
Populates foundational and ETS Official Guide Matrix archetypes for
quantitative and verbal domains into the GRE telemetry database.

Tagging invariant:
    Cataloged items MUST be assigned to the finest matching
    ``(domain, measure, topic)`` archetype in ``ALL_ARCHETYPES``.
    Use ``FOUNDATIONAL_ARCHETYPES`` only as a coarse fallback when no
    granular extended archetype fits, so ``archetype_id`` lapse
    aggregation and ``N_items`` weighting remain unambiguous.
"""

from typing import Dict, List, Tuple
from gre.store import GRETelemetryStore

FOUNDATIONAL_ARCHETYPES: List[Dict[str, str]] = [
    # Quantitative Reasoning Archetypes (>= 5)
    {
        "id": "quant:qc:algebra",
        "domain": "quant",
        "measure": "QC",
        "description": "Quantitative Comparison: Algebraic expressions, quadratics, equations, inequalities",
    },
    {
        "id": "quant:qc:geometry",
        "domain": "quant",
        "measure": "QC",
        "description": "Quantitative Comparison: Coordinate geometry, polygons, circles, 3D solids",
    },
    {
        "id": "quant:qc:arithmetic",
        "domain": "quant",
        "measure": "QC",
        "description": "Quantitative Comparison: Number properties, divisibility, percentages, ratios",
    },
    {
        "id": "quant:mc:word_problems",
        "domain": "quant",
        "measure": "MC",
        "description": "Multiple Choice: Rates, work, mixtures, sets, Venn diagrams",
    },
    {
        "id": "quant:mc:data_interpretation",
        "domain": "quant",
        "measure": "MC",
        "description": "Multiple Choice: Graphical interpretation, tables, charts, statistics",
    },
    {
        "id": "quant:numeric:algebra",
        "domain": "quant",
        "measure": "Numeric",
        "description": "Numeric Entry: Pure algebraic calculation, equation solving",
    },
    {
        "id": "quant:numeric:counting_probability",
        "domain": "quant",
        "measure": "Numeric",
        "description": "Numeric Entry: Combinatorics, permutations, combinations, and probability",
    },
    # Verbal Reasoning Archetypes (>= 5)
    {
        "id": "verbal:tc:single_blank",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Single blank context clues and vocabulary",
    },
    {
        "id": "verbal:tc:double_blank",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Double blank structure, transition markers, and contrast",
    },
    {
        "id": "verbal:tc:triple_blank",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Triple blank multi-clause logic and tone consistency",
    },
    {
        "id": "verbal:se:synonym_pairs",
        "domain": "verbal",
        "measure": "SE",
        "description": "Sentence Equivalence: Dual blank parallel reasoning and synonym pairs",
    },
    {
        "id": "verbal:rc:primary_purpose",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Main idea, primary purpose, passage structure",
    },
    {
        "id": "verbal:rc:detail_inference",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Specific detail retrieval and logical inference",
    },
    {
        "id": "verbal:rc:critical_reasoning",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Argument analysis, strengthen/weaken claims",
    },
]

_QUANT_MEASURES: Tuple[Tuple[str, str], ...] = (
    ("QC", "Quantitative Comparison"),
    ("MC", "Multiple Choice"),
    ("Numeric", "Numeric Entry"),
)

_QUANT_MULTI_MEASURE_TOPICS: Tuple[Tuple[str, str], ...] = (
    ("number_properties", "Number properties, primes, parity, factors, and multiples"),
    ("remainders", "Remainders, modular arithmetic, and divisibility"),
    ("fractions_decimals", "Fractions, decimals, terminating decimal criteria, and place value"),
    ("number_lines", "Number line intervals, signed distances, and midpoint ordering"),
    ("percents_ratios_rates", "Percentages, percent change, ratios, proportions, rates, and work"),
    ("inequalities_abs", "Linear/non-linear inequalities and absolute value bounds"),
    ("quadratics_roots", "Quadratic equations, factoring, discriminants, and roots"),
    ("exponents_radicals", "Exponents, scientific notation, roots, and radical simplification"),
    ("equations_expressions", "Linear equations, algebraic manipulation, and symbolic expressions"),
    ("sequences_functions", "Arithmetic/geometric sequences, recursive definitions, and functions"),
    ("coordinate_geometry", "Coordinate plane, slopes, intercepts, distance, and graphs"),
    ("lines_angles_triangles", "Parallel lines, angle chasing, triangles, and Pythagorean triples"),
    ("circles_polygons_solids", "Circles, arcs, polygons, area, perimeter, and 3D solids"),
    ("statistics_sd", "Mean, median, range, quartiles, standard deviation, and distributions"),
    ("overlapping_sets", "Overlapping sets, two-way tables, and inclusion-exclusion bounds"),
    ("logical_reasoning", "Quantitative logical deduction, parity/case elimination, and constraint puzzles"),
)

EXTENDED_ARCHETYPES: List[Dict[str, str]] = [
    *[
        {
            "id": f"quant:{measure.lower()}:{topic}",
            "domain": "quant",
            "measure": measure,
            "description": f"{measure_label}: {topic_desc}",
        }
        for topic, topic_desc in _QUANT_MULTI_MEASURE_TOPICS
        for measure, measure_label in _QUANT_MEASURES
    ],
    # Counting & Probability across QC and MC (Numeric is in FOUNDATIONAL_ARCHETYPES)
    {
        "id": "quant:qc:counting_probability",
        "domain": "quant",
        "measure": "QC",
        "description": "Quantitative Comparison: Combinatorics, permutations, combinations, and probability",
    },
    {
        "id": "quant:mc:counting_probability",
        "domain": "quant",
        "measure": "MC",
        "description": "Multiple Choice: Combinatorics, permutations, combinations, and probability",
    },
    # Data Interpretation / Data Analysis across QC and Numeric (MC is in FOUNDATIONAL_ARCHETYPES)
    {
        "id": "quant:qc:data_interpretation",
        "domain": "quant",
        "measure": "QC",
        "description": "Quantitative Comparison: Data analysis, charts, tables, and numerical summaries",
    },
    {
        "id": "quant:numeric:data_interpretation",
        "domain": "quant",
        "measure": "Numeric",
        "description": "Numeric Entry: Data analysis, charts, tables, and calculated summary quantities",
    },
    # Select One or More range / truth-condition checks
    {
        "id": "quant:mc:multi_bound_range",
        "domain": "quant",
        "measure": "MC",
        "description": "Multiple Choice (Select One or More): Must-be / could-be truth conditions and interval range checks",
    },
    # Verbal Reasoning — Text Completion (TC)
    {
        "id": "verbal:tc:contrast_polarity",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Contrast pivots, concession markers, and semantic polarity shifts",
    },
    {
        "id": "verbal:tc:cause_effect",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Causal connectors, conditional logic, and consequential reasoning",
    },
    {
        "id": "verbal:tc:definition_similarity",
        "domain": "verbal",
        "measure": "TC",
        "description": "Text Completion: Appositives, restatement clues, and parallel elaboration",
    },
    # Verbal Reasoning — Sentence Equivalence (SE)
    {
        "id": "verbal:se:contrast_polarity",
        "domain": "verbal",
        "measure": "SE",
        "description": "Sentence Equivalence: Contrastive sentence structures requiring paired synonymous completions",
    },
    {
        "id": "verbal:se:cause_effect",
        "domain": "verbal",
        "measure": "SE",
        "description": "Sentence Equivalence: Causal connectors and consequential reasoning requiring paired synonyms",
    },
    {
        "id": "verbal:se:definition_similarity",
        "domain": "verbal",
        "measure": "SE",
        "description": "Sentence Equivalence: Appositives, definitions, and parallel restatement requiring paired synonyms",
    },
    # Verbal Reasoning — Reading Comprehension (RC)
    {
        "id": "verbal:rc:vocab_in_context",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Contextual word/phrase meaning and rhetorical nuance",
    },
    {
        "id": "verbal:rc:purpose_structure",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Paragraph function, organizational structure, and authorial purpose",
    },
    {
        "id": "verbal:rc:weaken_argument",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Identifying flaws, alternative explanations, and argument-weakening evidence",
    },
    {
        "id": "verbal:rc:strengthen_argument",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Supporting evidence and premise-to-conclusion reinforcement",
    },
    {
        "id": "verbal:rc:assumption",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Necessary/unstated assumptions and bridging premises",
    },
    {
        "id": "verbal:rc:resolve_paradox",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Resolving apparent discrepancies and paradoxical evidence",
    },
    {
        "id": "verbal:rc:method_of_reasoning",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Evaluating argumentative strategy and method of reasoning",
    },
    {
        "id": "verbal:rc:comparison_contrast",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Explicit comparison and contrast across claims, theories, or passage entities",
    },
    {
        "id": "verbal:rc:reasons_results",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Explicit causal relationships, reasons, and empirical consequences in prose",
    },
    {
        "id": "verbal:rc:parallel_reasoning",
        "domain": "verbal",
        "measure": "RC",
        "description": "Reading Comprehension: Recognizing structurally analogous reasoning patterns outside the passage",
    },
]

ALL_ARCHETYPES: List[Dict[str, str]] = FOUNDATIONAL_ARCHETYPES + EXTENDED_ARCHETYPES


def seed_taxonomy(store: GRETelemetryStore, include_extended: bool = True) -> int:
    """
    Seed official GRE archetypes into telemetry store idempotently.

    When include_extended is True (default), seeds ALL_ARCHETYPES and returns
    len(ALL_ARCHETYPES). When include_extended is False, seeds
    FOUNDATIONAL_ARCHETYPES only and returns len(FOUNDATIONAL_ARCHETYPES).
    """
    archetypes = ALL_ARCHETYPES if include_extended else FOUNDATIONAL_ARCHETYPES
    for arch in archetypes:
        if store.get_archetype(arch["id"]) is None:
            store.create_archetype(
                id=arch["id"],
                domain=arch["domain"],
                measure=arch["measure"],
                description=arch["description"],
            )
    return len(archetypes)

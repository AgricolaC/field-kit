#!/usr/bin/env python3
"""
gre/seed.py — Official GRE Question Taxonomy Seeder.
Populates foundational archetypes for quantitative and verbal domains into
the GRE telemetry database.
"""

from typing import Any, Dict, List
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


def seed_taxonomy(store: GRETelemetryStore) -> int:
    """
    Seed foundational official archetypes into telemetry store.
    Returns the total count of foundational archetypes ensured.
    """
    count = 0
    for arch in FOUNDATIONAL_ARCHETYPES:
        if store.get_archetype(arch["id"]) is None:
            store.create_archetype(
                id=arch["id"],
                domain=arch["domain"],
                measure=arch["measure"],
                description=arch["description"],
            )
        count += 1
    return count

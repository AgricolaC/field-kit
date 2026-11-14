"""GRE dual-resolution adaptive engine (ADR 0016). Standard library only."""

from .equating import (
    ANCHOR_BASE,
    FORMS,
    ITEMS,
    PUBLISHED_RANGE,
    REACHABLE,
    ROUTING_BAND,
    SECTION_1,
    SECTION_1_LENGTH,
    SECTION_2,
    SECTION_2_LENGTH,
    build_equating,
    eap_for_raw,
    route_for_section_1,
    scaled_score,
    score_tables,
)
from .rasch import (
    PRIOR_MEAN,
    PRIOR_SD,
    QUADRATURE_POINTS,
    SCALE,
    THETA_MAX,
    THETA_MIN,
    eap_estimate,
    eap_theta,
    posterior_sd,
    rasch_probability,
)
from .rating import (
    AGAIN,
    EASY,
    GOOD,
    HARD,
    MAX_SCAFFOLD_TIER,
    QUANT_THRESHOLDS,
    SOCRATIC,
    THRESHOLDS,
    UNASSISTED,
    VERBAL_THRESHOLDS,
    PacingThresholds,
    derive_rating,
    pacing_flag,
)
from .scheduling import (
    EXAM_DATE,
    HORIZON_FRACTION,
    MIN_INTERVAL_DAYS,
    clamp_interval,
    days_to_exam,
    next_review_date,
)
from .seed import FOUNDATIONAL_ARCHETYPES, seed_taxonomy
from .store import AttemptRecord, GRETelemetryStore, SCHEMA_SQL

__all__ = [
    "SCALE", "PRIOR_MEAN", "PRIOR_SD", "THETA_MIN", "THETA_MAX", "QUADRATURE_POINTS",
    "rasch_probability", "eap_estimate", "eap_theta", "posterior_sd",
    "ITEMS", "SECTION_1_LENGTH", "SECTION_2_LENGTH", "ANCHOR_BASE",
    "SECTION_1", "SECTION_2", "FORMS", "ROUTING_BAND", "REACHABLE", "PUBLISHED_RANGE",
    "route_for_section_1", "eap_for_raw", "build_equating", "score_tables", "scaled_score",
    "PacingThresholds", "QUANT_THRESHOLDS", "VERBAL_THRESHOLDS", "THRESHOLDS",
    "AGAIN", "HARD", "GOOD", "EASY", "MAX_SCAFFOLD_TIER", "UNASSISTED", "SOCRATIC",
    "derive_rating", "pacing_flag",
    "EXAM_DATE", "MIN_INTERVAL_DAYS", "HORIZON_FRACTION",
    "days_to_exam", "clamp_interval", "next_review_date",
    "GRETelemetryStore", "AttemptRecord", "SCHEMA_SQL",
    "seed_taxonomy", "FOUNDATIONAL_ARCHETYPES",
    "score_section", "SectionResult",
]


def __getattr__(name: str):
    if name in ("score_section", "SectionResult"):
        import gre_engine
        return getattr(gre_engine, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


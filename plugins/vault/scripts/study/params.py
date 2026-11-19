"""study/params.py —— Free parameters for the study engine.

Every number here is a provisional default, not a decision. Each one is to be
recalibrated from srs_reviews and study_grades once there is data (spec §4).
Keep all tunables in this one object so a calibration pass touches one place.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Tuple


@dataclass(frozen=True)
class LatencyThresholds:
    fast: float        # at or below: an unassisted correct answer is Easy
    benchmark: float   # at or below: Good; above: Hard


def _cost() -> Dict[str, float]:
    return {"card": 0.75, "concept": 3.0, "problem": 10.0}


def _new_caps() -> Dict[str, int]:
    return {"card": 40, "concept": 5, "problem": 2}


def _latency() -> Dict[str, LatencyThresholds]:
    return {
        "card": LatencyThresholds(fast=4.0, benchmark=10.0),
        "concept": LatencyThresholds(fast=60.0, benchmark=180.0),
        "problem": LatencyThresholds(fast=300.0, benchmark=900.0),
    }


def _sector_share() -> Dict[str, float]:
    # Interests have no deadlines, so dated pursuits would always outscore them.
    return {"love": 0.15}


def _day_kinds() -> Dict[str, Dict[str, float]]:
    # Minutes per container on each kind of day (ADR-0028), before fixed
    # commitments that also count toward a container are added.
    return {
        "campus": {"deep": 150.0, "build": 90.0, "retrieval": 45.0, "maintenance": 20.0},
        "home": {"deep": 210.0, "build": 150.0, "retrieval": 60.0, "maintenance": 20.0},
        "partner": {"deep": 60.0, "build": 30.0, "retrieval": 30.0, "maintenance": 20.0},
    }


def _weekday_kind() -> Dict[str, str]:
    return {"mon": "campus", "tue": "campus", "wed": "home", "thu": "campus",
            "fri": "home", "sat": "home", "sun": "home"}


def _day_profiles() -> Dict[str, Dict[str, Any]]:
    return {
        "study": {
            "shares": {"deep": 0.70, "retrieval": 0.20, "build": 0.05, "maintenance": 0.05},
            "no_new_items": False,
            "mode_target": {"modes": ("generate", "solve"), "min_share": 0.40},
        },
        "ship": {
            "shares": {"deep": 0.85, "retrieval": 0.05, "build": 0.05, "maintenance": 0.05},
            "no_new_items": True,
            "mode_target": {"modes": ("generate",), "min_share": 0.70},
        },
        "drill": {
            "shares": {"deep": 0.50, "retrieval": 0.45, "build": 0.0, "maintenance": 0.05},
            "no_new_items": False,
            "mode_target": {"modes": ("solve",), "min_share": 0.50},
        },
        "ember": {
            "shares": {"deep": 0.30, "retrieval": 0.60, "build": 0.0, "maintenance": 0.10},
            "no_new_items": True,
            "mode_target": None,
        },
        "forge": {
            "shares": {"deep": 0.25, "retrieval": 0.10, "build": 0.55, "maintenance": 0.10},
            "no_new_items": False,
            "mode_target": None,
        },
        "pitstop": {
            "shares": {"deep": 0.25, "retrieval": 0.10, "build": 0.10, "maintenance": 0.55},
            "no_new_items": False,
            "mode_target": None,
        },
    }


def _day_loads() -> Dict[str, float]:
    return {"floor": 180.0, "cruise": 300.0, "surge": 420.0, "siege": 540.0}


def _slot_filters() -> Dict[str, Tuple[str, ...]]:
    # Alternatives are OR-ed. "deck:<prefix>" matches Item.deck by prefix,
    # "kind:<kind>" matches Item.kind. "pursuit:<id>" slots are resolved by the
    # caller through a scopes map, not here.
    return {
        "gre-vocab": ("deck:Theory::GRE-Vocab",),
        "gre-verbal": ("deck:Theory::GRE-Vocab", "deck:Theory::GRE-Verbal"),
        "gre-quant": ("deck:Theory::GRE-Quant",),
        "concept": ("kind:concept",),
        "problem": ("kind:problem",),
    }


@dataclass(frozen=True)
class StudyParams:
    evergreen_horizon_days: float = 30.0
    evergreen_weight: float = 0.5
    cost_minutes: Dict[str, float] = field(default_factory=_cost)
    max_new_per_day: Dict[str, int] = field(default_factory=_new_caps)
    sector_share: Dict[str, float] = field(default_factory=_sector_share)  # budget reserved per sector
    near_checkpoint_days: int = 21          # concepts/problems under a checkpoint this close are planned early
    block_items: int = 20                   # a plan is delivered in blocks of about this many items
    sizing_sessions: int = 5                # plan minutes come from the median of this many recent sessions
    sizing_min_sessions: int = 3            # with fewer sessions than this ...
    sizing_default_minutes: float = 30.0    # ... the evidence is this many minutes
    weights_reconfirm_days: int = 14
    success_split: Tuple[float, float, float] = (0.15, 0.70, 0.15)  # Hard, Good, Easy given success
    p_new_fail: float = 0.4
    latency: Dict[str, LatencyThresholds] = field(default_factory=_latency)
    tilt_factor: float = 2.0
    auto_commit_after_hours: float = 12.0
    default_budget_minutes: float = 45.0
    force_budget: bool = False   # True makes every plan ignore the recent-session cap; use --force per session instead
    group_max_size: int = 6
    horizon_hour_utc: int = 12      # a checkpoint date D means D at this UTC hour
    slot_filters: Dict[str, Tuple[str, ...]] = field(default_factory=_slot_filters)
    target_recall: float = 0.9
    hours_per_gap_topic: float = 3.0
    budget_window_days: int = 14
    green_ratio: float = 0.8
    red_ratio: float = 1.0
    weak_window_days: int = 28
    radar_sim_max_days: int = 400
    day_kind_defaults: Dict[str, Dict[str, float]] = field(default_factory=_day_kinds)
    weekday_kind: Dict[str, str] = field(default_factory=_weekday_kind)
    day_profiles: Dict[str, Dict[str, Any]] = field(default_factory=_day_profiles)
    day_loads: Dict[str, float] = field(default_factory=_day_loads)
    default_profile: str = "study"
    default_load: str = "cruise"
    study_floor_minutes: float = 120.0
    deep_modes: Tuple[str, ...] = ("absorb", "generate", "solve")
    calibration_window_days: int = 14
    calibration_min_days: int = 3
    calibration_clamp: Tuple[float, float] = (0.3, 1.5)
    radar_capacity_days: int = 14

    def time_discount(self, days_to_horizon: float) -> float:
        """u(d) in the score. Constant 1: the horizon gain carries the timing."""
        return 1.0

    def cost(self, kind: str) -> float:
        return self.cost_minutes.get(kind, self.cost_minutes["card"])


DEFAULT_PARAMS = StudyParams()

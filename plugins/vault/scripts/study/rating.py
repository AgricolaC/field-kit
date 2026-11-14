"""study/rating.py —— Map structured verdicts to FSRS ratings."""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence, Tuple

from study.params import DEFAULT_PARAMS, StudyParams
from study.types import ERROR_CLASSES, RESULTS, Verdict

__all__ = [
    "validate_verdict",
    "derive_rating",
    "split_latency",
    "verdict_from_dict",
]


def validate_verdict(v: Verdict) -> None:
    """Validate verdict fields, raising ValueError on any violation."""
    if v.result not in RESULTS:
        raise ValueError(f"result {v.result!r} must be one of {RESULTS}")

    if type(v.hints_used) is not int or not (0 <= v.hints_used <= 3):
        raise ValueError(f"hints_used {v.hints_used!r} must be an int in 0..3")

    if (
        not isinstance(v.latency_s, (int, float))
        or isinstance(v.latency_s, bool)
        or not math.isfinite(v.latency_s)
        or v.latency_s < 0.0
    ):
        raise ValueError(f"latency_s {v.latency_s!r} must be a non-negative finite number")

    if v.error_class is not None and v.error_class not in ERROR_CLASSES:
        raise ValueError(f"error_class {v.error_class!r} must be None or in {ERROR_CLASSES}")

    if v.bug_type is not None:
        if v.error_class != "execution":
            raise ValueError("bug_type may only be set when error_class is 'execution'")
        if type(v.bug_type) is not int or not (1 <= v.bug_type <= 5):
            raise ValueError(f"bug_type {v.bug_type!r} must be an int in 1..5")


def derive_rating(v: Verdict, kind: str, params: StudyParams = DEFAULT_PARAMS) -> int:
    """Validate verdict and map to an FSRS rating in 1..4 based on kind latency."""
    validate_verdict(v)

    if kind not in params.latency:
        raise ValueError(f"unknown kind {kind!r}; expected one of {sorted(params.latency)}")

    limits = params.latency[kind]

    if v.result == "wrong":
        return 1
    if v.hints_used >= 2:
        return 1
    if v.result == "partial":
        return 2
    if v.result == "correct" and v.hints_used == 1:
        return 2
    if v.result == "correct" and v.hints_used == 0 and v.latency_s <= limits.fast:
        return 4
    if v.result == "correct" and v.hints_used == 0 and v.latency_s <= limits.benchmark:
        return 3
    return 2


def split_latency(
    total_s: float,
    kinds: Sequence[str],
    params: StudyParams = DEFAULT_PARAMS,
) -> Tuple[float, ...]:
    """Split total latency across kinds proportionally to params.cost(kind)."""
    if not kinds:
        return ()

    costs = [params.cost(k) for k in kinds]
    total_cost = sum(costs)
    if total_cost <= 0.0:
        return tuple(total_s / len(kinds) for _ in kinds)

    return tuple(total_s * (c / total_cost) for c in costs)


def verdict_from_dict(d: Mapping[str, Any]) -> Verdict:
    """Construct and validate a Verdict from a mapping."""
    allowed = {"result", "hints_used", "latency_s", "error_class", "bug_type"}
    extra = set(d.keys()) - allowed
    if extra:
        raise ValueError(f"unknown keys in verdict dict: {sorted(extra)}")

    if "result" not in d:
        raise ValueError("missing required key 'result'")

    hints_used = d.get("hints_used", 0)
    latency_val = d.get("latency_s", 0.0)
    if isinstance(latency_val, (int, float)) and not isinstance(latency_val, bool):
        latency_s = float(latency_val)
    else:
        # Will fail in validate_verdict
        latency_s = latency_val  # type: ignore

    v = Verdict(
        result=d["result"],
        hints_used=hints_used,
        latency_s=latency_s,
        error_class=d.get("error_class"),
        bug_type=d.get("bug_type"),
    )
    validate_verdict(v)
    return v

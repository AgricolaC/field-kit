# ---------------------------------------------------------------
# VENDORED: adapted from upstream; re-derive rather than patching blindly.
#   Source:    https://github.com/UKGovernmentBEIS/inspect_ai
#   Path:      src/inspect_ai/scorer/_reducer/reducer.py & src/inspect_ai/scorer/_metrics/std.py
#   Commit:    eb6fa8c14437b3ed01a3cd1c490ebcbc5c56531e  (2026-12-01)
#   Author:    UK AI Security Institute (Inspect AI contributors)
#   License:   MIT
#   Adapted:   evals/engine/stats.py: de-frameworked pass_at, pass_k, clustered_stderr
#   Deviation: ~125 lines: replaced numpy with stdlib math; dropped Score/registry wrappers
# ---------------------------------------------------------------
"""Statistical reducers and clustered standard error for multi-epoch eval arms."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence


def pass_at(values: Sequence[float], k: int, *, threshold: float = 1.0) -> float:
    """Unbiased Chen (2021) draw-without-replacement pass@k probability.

    Returns NaN when fewer than `k` finite scores exist, and 1.0 when `total - correct < k`.
    """
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    finite = [float(v) for v in values if not math.isnan(float(v))]
    total = len(finite)
    if total < k:
        return float("nan")
    correct = sum(1 for v in finite if v >= threshold)
    if total - correct < k:
        return 1.0
    return 1.0 - math.prod(1.0 - k / i for i in range(total - correct + 1, total + 1))


def pass_k(values: Sequence[float], k: int, *, threshold: float = 1.0) -> float:
    """Yao (2024) pass^k probability that all `k` attempts succeed."""
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    finite = [float(v) for v in values if not math.isnan(float(v))]
    total = len(finite)
    if total < k:
        return float("nan")
    correct = sum(1 for v in finite if v >= threshold)
    return math.comb(correct, k) / math.comb(total, k)


def clustered_stderr(partition: Sequence[Sequence[float]]) -> float:
    """Miller (2024) clustered standard error with finite-cluster correction C/(C-1)."""
    groups = [
        [float(v) for v in group if not math.isnan(float(v))]
        for group in partition
    ]
    groups = [g for g in groups if g]
    cluster_count = len(groups)
    if cluster_count < 2:
        return 0.0
    flat = [v for group in groups for v in group]
    if not flat:
        return 0.0
    mean_val = sum(flat) / len(flat)
    clustered_variance = sum((sum(v - mean_val for v in group)) ** 2 for group in groups)
    return math.sqrt(clustered_variance * cluster_count / (cluster_count - 1)) / len(flat)


@dataclass(frozen=True)
class SampleRun:
    task_id: str
    epoch: int
    score: float
    tokens: int = 0
    duration_sec: float = 0.0
    cached: bool = False
    error: str | None = None


@dataclass(frozen=True)
class ArmSummary:
    arm: str
    n_tasks: int
    n_runs: int
    mean: float
    pass_at_k: float
    pass_k: float
    stderr: float
    total_tokens: int
    mean_duration_sec: float
    cache_hits: int
    errors: int


def summarize_arm(arm: str, runs: Sequence[SampleRun], *, k: int = 1, threshold: float = 1.0) -> ArmSummary:
    by_task: dict[str, list[float]] = {}
    errors = 0
    for run in runs:
        if run.error:
            errors += 1
            continue
        by_task.setdefault(run.task_id, []).append(run.score)

    partition = list(by_task.values())
    all_scores = [s for group in partition for s in group]
    mean_val = (sum(all_scores) / len(all_scores)) if all_scores else float("nan")
    se = clustered_stderr(partition)

    pat_vals = [pass_at(g, k, threshold=threshold) for g in partition]
    pat_finite = [v for v in pat_vals if not math.isnan(v)]
    pat_mean = (sum(pat_finite) / len(pat_finite)) if pat_finite else float("nan")

    pk_vals = [pass_k(g, k, threshold=threshold) for g in partition]
    pk_finite = [v for v in pk_vals if not math.isnan(v)]
    pk_mean = (sum(pk_finite) / len(pk_finite)) if pk_finite else float("nan")

    total_tokens = sum(r.tokens for r in runs)
    mean_dur = (sum(r.duration_sec for r in runs) / len(runs)) if runs else 0.0
    cache_hits = sum(1 for r in runs if r.cached)

    return ArmSummary(
        arm=arm,
        n_tasks=len(by_task),
        n_runs=len(all_scores),
        mean=mean_val,
        pass_at_k=pat_mean,
        pass_k=pk_mean,
        stderr=se,
        total_tokens=total_tokens,
        mean_duration_sec=mean_dur,
        cache_hits=cache_hits,
        errors=errors,
    )


def compare_arms(control: ArmSummary, treatment: ArmSummary) -> Mapping[str, object]:
    """Compare treatment arm against vanilla control using combined clustered stderr."""
    if math.isnan(control.mean) or math.isnan(treatment.mean) or control.n_runs == 0 or treatment.n_runs == 0:
        return {"delta_mean": float("nan"), "combined_stderr": 0.0, "verdict": "insufficient-data"}
    delta = treatment.mean - control.mean
    combined_se = math.hypot(control.stderr, treatment.stderr)
    if combined_se > 0:
        if delta >= 2.0 * combined_se and delta >= 0.15:
            verdict = "strong-win"
        elif delta >= combined_se and delta > 0:
            verdict = "win"
        elif delta <= -2.0 * combined_se:
            verdict = "regression"
        else:
            verdict = "noise"
    else:
        if delta >= 0.15:
            verdict = "strong-win"
        elif delta > 0:
            verdict = "win"
        elif delta < 0:
            verdict = "regression"
        else:
            verdict = "tie"
    return {
        "delta_mean": delta,
        "delta_pass_at_k": treatment.pass_at_k - control.pass_at_k,
        "delta_pass_k": treatment.pass_k - control.pass_k,
        "delta_tokens": treatment.total_tokens - control.total_tokens,
        "combined_stderr": combined_se,
        "verdict": verdict,
    }

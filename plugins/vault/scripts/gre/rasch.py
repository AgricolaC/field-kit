#!/usr/bin/env python3
"""
Rasch (1-PL) kernel for the GRE MST engine.

PRD docs/prd/gre-adaptive-prep-kit.md section 5.1 and 5.3. Pure functions over
floats: no I/O, no database, no global state. Standard library only, because CI
installs no Python dependencies.
"""

import math
from typing import List, Sequence, Tuple

SCALE = 21.0            # sigma * ln(10) = 9.1 * 2.3026. NOT Elo's 400.
PRIOR_MEAN = 150.0
PRIOR_SD = 9.0
THETA_MIN = 130.0
THETA_MAX = 170.0
QUADRATURE_POINTS = 41

_CLAMP = 1e-12

__all__ = [
    "SCALE", "PRIOR_MEAN", "PRIOR_SD",
    "THETA_MIN", "THETA_MAX", "QUADRATURE_POINTS",
    "rasch_probability", "eap_estimate", "eap_theta", "posterior_sd",
]


def rasch_probability(theta: float, difficulty: float, scale: float = SCALE) -> float:
    """P(correct | theta, b) under the 1-parameter logistic model."""
    return 1.0 / (1.0 + 10.0 ** ((difficulty - theta) / scale))


def _grid(n: int) -> Tuple[List[float], List[float], float]:
    step = (THETA_MAX - THETA_MIN) / (n - 1)
    nodes = [THETA_MIN + step * i for i in range(n)]
    prior = [math.exp(-0.5 * ((x - PRIOR_MEAN) / PRIOR_SD) ** 2) for x in nodes]
    return nodes, prior, step


def _posterior(form: Sequence[float], responses: Sequence[int],
               n: int) -> Tuple[List[float], List[float], float]:
    """Unnormalised posterior weights over the quadrature grid."""
    if len(responses) != len(form):
        raise ValueError(
            "length mismatch: %d responses for %d items" % (len(responses), len(form)))
    if not all(type(r) is int and r in (0, 1) for r in responses):
        raise ValueError("responses must contain strictly binary integers (0 or 1)")
    nodes, prior, step = _grid(n)
    loglik = [0.0] * n
    for correct, difficulty in zip(responses, form):
        for i, theta in enumerate(nodes):
            p = min(max(rasch_probability(theta, difficulty), _CLAMP), 1.0 - _CLAMP)
            loglik[i] += math.log(p) if correct else math.log(1.0 - p)
    peak = max(loglik)
    weights = [math.exp(v - peak) * q for v, q in zip(loglik, prior)]
    return nodes, weights, step


def _integrate(nodes: Sequence[float], weights: Sequence[float],
               step: float, moment) -> float:
    total = 0.0
    for i in range(len(nodes) - 1):
        total += 0.5 * step * (moment(nodes[i]) * weights[i]
                               + moment(nodes[i + 1]) * weights[i + 1])
    return total


def eap_estimate(form: Sequence[float], responses: Sequence[int],
                 n: int = QUADRATURE_POINTS) -> Tuple[float, float]:
    """Expected a posteriori ability and standard error in a single posterior evaluation pass.

    Computes variance directly as the central second moment E[(X - theta)^2]
    to preserve 64-bit precision against catastrophic cancellation.
    """
    nodes, weights, step = _posterior(form, responses, n)
    mass = _integrate(nodes, weights, step, lambda x: 1.0)
    theta = _integrate(nodes, weights, step, lambda x: x) / mass
    variance = _integrate(nodes, weights, step, lambda x: (x - theta) ** 2) / mass
    return theta, math.sqrt(variance)


def eap_theta(form: Sequence[float], responses: Sequence[int],
              n: int = QUADRATURE_POINTS) -> float:
    """Expected a posteriori ability.

    Under 1-PL the raw score is a sufficient statistic, so this depends only on
    how many responses are correct, not which. Its role in this engine is
    cross-form equating between routed forms, never within-form scoring.
    """
    nodes, weights, step = _posterior(form, responses, n)
    mass = _integrate(nodes, weights, step, lambda x: 1.0)
    return _integrate(nodes, weights, step, lambda x: x) / mass


def posterior_sd(form: Sequence[float], responses: Sequence[int],
                 n: int = QUADRATURE_POINTS) -> float:
    """Posterior standard deviation, reported as the ability standard error."""
    _, sd = eap_estimate(form, responses, n)
    return sd

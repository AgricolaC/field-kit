"""Design-of-experiments (DOE) matrices as labeled, decoded pandas DataFrames.

pyDOE3 returns designs in *coded* units (-1/+1, or 0..k-1). Researchers want the
design in *real* factor units (temperature in C, concentration in mM) with named
columns, randomized run order, and a clear sense of what each design is for. This
module wraps pyDOE3 to do exactly that.

A `factors` spec maps factor names to their real-world levels:
  - two-level / continuous:  {"temp": (20, 60), "conc": (1, 10)}   # (low, high)
  - multi-level categorical:  {"catalyst": ["A", "B", "C"]}

Functions:
  full_factorial          every combination of given levels (cost grows fast)
  two_level_factorial     2^k full factorial (screening + interactions)
  fractional_factorial    2^(k-p) fraction (screening many factors cheaply)
  plackett_burman         very economical main-effects-only screening
  central_composite       response-surface design (curvature / optimization)
  box_behnken             response-surface design, no extreme corners
  latin_hypercube         space-filling sample for simulation / computer experiments

Each returns a DataFrame in real units; pass randomize=True (default) to also get
a randomized 'run_order'. Requires: pyDOE3, numpy, pandas.
"""

from __future__ import annotations

import argparse
import json


def _deps():
    try:
        import numpy as np
        import pandas as pd
    except ImportError as exc:
        raise SystemExit(
            f"Missing optional dependency ({exc.name}). Install with: uv pip install numpy pandas pyDOE3"
        ) from exc
    return np, pd


def _decode_two_level(coded, factors):
    """Map a -1/+1 coded matrix to real (low/high) units per factor."""
    _, pd = _deps()
    names = list(factors)
    out = {}
    for j, name in enumerate(names):
        lvl = factors[name]
        low, high = lvl[0], lvl[1]
        mid, half = (high + low) / 2.0, (high - low) / 2.0
        out[name] = mid + coded[:, j] * half
    return pd.DataFrame(out)


def _randomize(df, randomize, seed):
    if not randomize:
        return df.reset_index(drop=True)
    np, _ = _deps()
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(df)) + 1
    df = df.copy()
    df.insert(0, "run_order", order)
    return df.sort_values("run_order").reset_index(drop=True)


def full_factorial(factors, randomize=True, seed=0):
    """Every combination of the listed levels.

    factors values are explicit level lists, e.g.
      {"temp": [20, 40, 60], "catalyst": ["A", "B"]}  -> 3*2 = 6 runs.
    Runs = product of level counts, so this explodes quickly with many factors.
    """
    _, pd = _deps()
    from pyDOE3 import fullfact
    names = list(factors)
    levels = [list(factors[n]) for n in names]
    counts = [len(l) for l in levels]
    coded = fullfact(counts).astype(int)
    data = {n: [levels[j][coded[i, j]] for i in range(len(coded))]
            for j, n in enumerate(names)}
    return _randomize(pd.DataFrame(data), randomize, seed)


def two_level_factorial(factors, randomize=True, seed=0):
    """Full 2^k factorial: all main effects and all interactions, estimable.

    Each factor needs a (low, high) pair. Use for k up to ~5; beyond that the
    run count (2^k) gets expensive — switch to fractional_factorial or
    plackett_burman for screening.
    """
    from pyDOE3 import ff2n
    coded = ff2n(len(factors))
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def fractional_factorial(factors, generator, randomize=True, seed=0):
    """2^(k-p) fractional factorial from a generator string.

    `generator` is pyDOE3's Yates notation, e.g. for 4 factors in 8 runs (one of
    them aliased): "a b c abc". Each token defines a column; multi-letter tokens
    alias a factor with an interaction (this is the tradeoff — fewer runs, some
    effects confounded). Choose a higher-resolution generator if you need to
    separate main effects from two-factor interactions.
    """
    from pyDOE3 import fracfact
    coded = fracfact(generator)
    if coded.shape[1] != len(factors):
        raise ValueError(f"generator defines {coded.shape[1]} factors but "
                         f"{len(factors)} were named")
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def plackett_burman(factors, randomize=True, seed=0):
    """Plackett-Burman screening design: main effects only, very few runs.

    Ideal for screening many factors (run count is the next multiple of 4 above k)
    to find the vital few. Two-factor interactions are heavily confounded with main
    effects, so use it to screen, not to model interactions.
    """
    from pyDOE3 import pbdesign
    coded = pbdesign(len(factors))  # may include extra dummy columns
    coded = coded[:, :len(factors)]
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def central_composite(factors, center=(0, 1), alpha="orthogonal",
                      face="circumscribed", randomize=True, seed=0):
    """Central composite design (CCD) for response-surface / optimization work.

    Adds axial ("star") points and center points to a 2^k factorial so you can fit
    a quadratic model and locate an optimum. With face='circumscribed' the axial
    points sit OUTSIDE the (low, high) box (so real levels exceed your stated
    range); use face='inscribed' or 'faced' to keep everything within range.
    `center` = (n center pts in factorial block, n in axial block).
    """
    from pyDOE3 import ccdesign
    coded = ccdesign(len(factors), center=center, alpha=alpha, face=face)
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def box_behnken(factors, center=1, randomize=True, seed=0):
    """Box-Behnken response-surface design (needs >= 3 factors).

    Like a CCD it fits a quadratic, but it never uses the extreme corner
    combinations (all-low or all-high), which is useful when those corners are
    unsafe or infeasible. More economical than a CCD for 3-5 factors.
    """
    from pyDOE3 import bbdesign
    if len(factors) < 3:
        raise ValueError("box_behnken requires at least 3 factors")
    coded = bbdesign(len(factors), center=center)
    return _randomize(_decode_two_level(coded, factors), randomize, seed)


def latin_hypercube(factors, n_samples, criterion="maximin", seed=0,
                    randomize=False):
    """Space-filling Latin hypercube sample over continuous factor ranges.

    For computer experiments / simulations where you want even coverage of a
    high-dimensional space with relatively few points. Each factor needs a
    (low, high) range. `criterion`: 'maximin' spreads points apart;
    'center'/'centermaximin'/'correlation' are alternatives.
    """
    _, pd = _deps()
    from pyDOE3 import lhs
    # pyDOE3 draws from its own default_rng, so seeding numpy's global RNG has
    # no effect -- the seed has to be handed to lhs itself.
    names = list(factors)
    unit = lhs(  # in [0,1]
        len(names), samples=n_samples, criterion=criterion, seed=int(seed)
    )
    out = {}
    for j, n in enumerate(names):
        low, high = factors[n][0], factors[n][1]
        out[n] = low + unit[:, j] * (high - low)
    df = pd.DataFrame(out)
    return _randomize(df, randomize, seed)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate decoded, seeded Design-of-Experiments (DOE) matrices."
    )
    parser.add_argument(
        "--design",
        choices=["full_factorial", "two_level", "fractional", "plackett_burman", "central_composite", "box_behnken", "latin_hypercube"],
        required=True,
        help="DOE family to generate",
    )
    parser.add_argument(
        "--factors",
        required=True,
        help='JSON object mapping factor names to [low, high] or explicit level lists',
    )
    parser.add_argument("--generator", default=None, help="Yates generator string for fractional factorial")
    parser.add_argument("--samples", type=int, default=10, help="Sample count for latin_hypercube (default: 10)")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed (default: 42)")
    parser.add_argument("--no-randomize", action="store_true", help="Keep standard order instead of randomizing run_order")
    parser.add_argument("--output", default=None, help="Optional CSV output path")
    args = parser.parse_args()

    factors = json.loads(args.factors)
    rand = not args.no_randomize
    if args.design == "full_factorial":
        df = full_factorial(factors, randomize=rand, seed=args.seed)
    elif args.design == "two_level":
        df = two_level_factorial(factors, randomize=rand, seed=args.seed)
    elif args.design == "fractional":
        if not args.generator:
            parser.error("--generator is required for --design fractional")
        df = fractional_factorial(factors, args.generator, randomize=rand, seed=args.seed)
    elif args.design == "plackett_burman":
        df = plackett_burman(factors, randomize=rand, seed=args.seed)
    elif args.design == "central_composite":
        df = central_composite(factors, randomize=rand, seed=args.seed)
    elif args.design == "box_behnken":
        df = box_behnken(factors, randomize=rand, seed=args.seed)
    else:
        df = latin_hypercube(factors, n_samples=args.samples, seed=args.seed, randomize=rand)

    if args.output:
        df.to_csv(args.output, index=False)
        print(f"Wrote {len(df)} runs to {args.output}")
    else:
        print(df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

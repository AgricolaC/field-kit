# Aykırı Değer Transfer Valuation — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the transfer-valuation pipeline (comparable dataset + regression model + capped
narrative-adjustment layer) and produce the first real verdict, for the Mason Greenwood
(Marseille → Fenerbahçe) transfer, as specified in
`docs/superpowers/specs/2026-07-14-transfer-valuation-prd-design.md`.

**Architecture:** A small Python package (`src/valuation/`) with four modules — comparables
loading, the regression model, the adjustment layer, and verdict orchestration — plus a persistent
seed dataset (`data/comparables.csv`) and a CLI script that runs one transfer end-to-end. No
scraping automation, no database: this is solo-scoped, manual-per-video, per the tracer's
Criterion 6/Scope decision.

**Tech Stack:** Python 3.11+, pandas, numpy (plain OLS via `numpy.linalg.lstsq` — no scikit-learn;
keeping the regression a few lines of inspectable linear algebra matches the channel's "never a
black box" positioning), pytest.

## Global Constraints

- All monetary values are `fee_eur_m` (EUR millions). Convert GBP fees before they enter any file
  using the same ~1.17 GBP→EUR rate used to build the seed set below — do not mix currencies.
- Regression features are exactly: `age_at_transfer`, `per90_output`, `league_tier` (ordinal
  1–4: 1 = elite Big-5 club with regular UCL knockout football, 2 = Big-5 mid-table or Ligue 1,
  3 = Süper Lig Big Four or a comparable strong non-Big-5 side — includes domestic Süper
  Lig-to-Süper Lig moves and loan spells actually played in the Süper Lig regardless of the
  registered owning club's league, 4 = weaker non-Big-5 leagues such as the Danish Superliga or
  Norwegian Eliteserien), `position` (`winger` | `forward` | `attacking_mid`, encoded as two
  dummy variables `is_forward`/`is_attacking_mid` with `winger` as the baseline — 0/0). This is
  locked from the PRD's Deep Modules section — do not add or remove features without updating the
  PRD first. (Revised 2026-07-14: expanded from a 3-tier/2-position scheme after real Süper Lig
  transfer data — Şimşir, Muçi, Kökçü — didn't fit the original taxonomy; see Task 1.)
- Adjustment factors: a fixed, closed set of exactly these 5 names — `injury_history`,
  `contract_length_remaining`, `sell_on_clause`, `squad_need`, `release_clause` — each capped at
  `±5%` (`0.05`), at most 5 applied per verdict, no duplicates. This is locked from the PRD.
- `per90_output` is `(goals + assists) per 90 minutes` in the season immediately before the
  transfer — a raw-production proxy, not npxG/npxA-based. This is a documented simplification
  (see Task 1) because npxG/npxA at this granularity wasn't reliably extractable for the seed set
  within a solo, manual workflow — flag it on-screen, don't hide it.
- The regression is fit on only 11 seed comparables. Any model must expose a low-confidence flag
  (`n_comparables < 15`) and the CLI must print it — never present a prediction from a thin seed
  as more certain than it is.

---

### Task 1: Project scaffolding and the seed comparables dataset

**Files:**
- Create: `football-transfer-valuation/requirements.txt`
- Create: `football-transfer-valuation/conftest.py`
- Create: `football-transfer-valuation/data/comparables.csv`
- Create: `football-transfer-valuation/src/valuation/__init__.py`
- Test: `football-transfer-valuation/tests/test_comparables_seed.py`

**Interfaces:**
- Produces: `data/comparables.csv` with columns `player, fee_eur_m, age_at_transfer, position,
  league_tier, per90_output, minutes_basis, source` — every later task's loader and model consume
  exactly these column names.

- [ ] **Step 1: Create `requirements.txt`**

```
pandas>=2.0
numpy>=1.24
pytest>=7.4
```

- [ ] **Step 2: Install dependencies and verify**

Run: `cd football-transfer-valuation && pip install -r requirements.txt && python -c "import pandas, numpy, pytest; print('ok')"`
Expected: `ok`

- [ ] **Step 3: Create `conftest.py`** (so `tests/` can `import valuation` without packaging)

```python
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "src"))
```

- [ ] **Step 4: Create `src/valuation/__init__.py`** (empty — marks the package)

```python
```

- [ ] **Step 5: Create `data/comparables.csv`** with the real, sourced seed set — 8 Big-5-league
  attacking-transfer comparables (2024–2025 windows) plus 3 real Süper Lig-context transfers from
  the live 2026 summer window (added after the original 8 turned out to have zero Süper Lig
  representation — a real gap in the first draft of this dataset, not a hypothetical one). All
  fees converted to EUR at ~1.17 GBP→EUR where sourced in GBP, ages computed from each player's
  actual date of birth as of their transfer date, `per90_output` computed as (goals+assists) per
  90 minutes from the season immediately before the move. `minutes_basis` is `exact_percentile`
  where the source reported per-90 rates directly, `exact_minutes` where the source reported
  precise minutes, `estimated_from_appearances` where minutes were approximated from appearance
  counts (no exact-minutes source was found within a solo research pass for these rows — a
  disclosed limitation, not hidden):

```csv
player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
Pedro Neto,63.2,24.4,winger,2,0.58,estimated_from_appearances,"Transfermarkt (fee £54M+£2.6M, DOB 9 Mar 2000); StatMuse (2023-24 Wolves PL: 2G 9A in 20 apps)"
Michael Olise,58.5,22.6,winger,2,1.13,exact_percentile,"Transfermarkt (fee £45M+£5M, DOB 12 Dec 2001); Crystal Palace FC / Opta (2023-24 PL per-90 percentiles: 0.71 G/90, 0.42 A/90)"
Desire Doue,50.0,19.1,winger,2,0.31,estimated_from_appearances,"Press reports (fee EUR50M); Wikipedia (DOB 3 Jun 2005); StatMuse (2023-24 Rennes: 4G 6A in 42 apps)"
Bryan Mbeumo,83.1,25.9,forward,2,0.84,estimated_from_appearances,"Transfermarkt (fee £65M+£6M, DOB 7 Aug 1999); Opta Analyst / Premier League (2024-25 Brentford: 20G 7A, 0.53 G/90)"
Luis Diaz,76.6,28.5,winger,1,0.56,estimated_from_appearances,"Transfermarkt (fee £60M+£5.5M, DOB 13 Jan 1997); Premier League / StatMuse (2024-25 Liverpool PL: 13G 5A in 36 apps)"
Matheus Cunha,73.1,26.2,forward,2,0.67,estimated_from_appearances,"Transfermarkt (fee £62.5M, DOB 27 May 1999); Opta Analyst (2024-25 Wolves: 15G 6A in 33 apps, 8.6 npxG)"
Julian Alvarez,95.4,24.5,forward,1,0.67,estimated_from_appearances,"Transfermarkt (fee £64.4M+£17.1M, DOB 31 Jan 2000); Man City / StatMuse (2023-24 PL: 11G 9A in 36 apps)"
Dominic Solanke,70.2,26.9,forward,2,0.59,estimated_from_appearances,"Transfermarkt (fee ~£60M, DOB 14 Sep 1997); Premier League / StatMuse (2023-24 Bournemouth: 19G 3A in 38 apps)"
Aral Simsir,15.0,24.0,winger,4,1.06,exact_minutes,"Fanatik/Transfermarkt (fee EUR13M+EUR2M bonus, DOB 19 Jun 2002, Trabzonspor record signing); FootyStats/LiveScore (2025-26 Midtjylland Superliga: 9G 15A in 2040 min)"
Ernest Muci,8.5,25.2,winger,3,0.68,exact_minutes,"Haberler.com/Koha (fee EUR8.5M+VAT, permanent buyout of loan, DOB 19 Mar 2001); FotMob (2025-26 Super Lig on loan at Trabzonspor from Besiktas: 11G 3A in 1857 min)"
Orkun Kokcu,30.0,25.4,attacking_mid,3,0.58,exact_minutes,"OneFootball/TransferFeed (fee EUR30M, mandatory buy option triggered, DOB 29 Dec 2000); Sporx/Hurriyet (2025-26 Super Lig on loan at Besiktas from Benfica: 8G 8A in 2485 min)"
```

- [ ] **Step 6: Write the smoke test**

```python
import pandas as pd

COMPARABLES_PATH = "data/comparables.csv"


def test_seed_has_eleven_real_rows():
    df = pd.read_csv(COMPARABLES_PATH)
    assert len(df) == 11


def test_seed_has_no_missing_values():
    df = pd.read_csv(COMPARABLES_PATH)
    assert not df.isnull().values.any()


def test_seed_fees_are_positive():
    df = pd.read_csv(COMPARABLES_PATH)
    assert (df["fee_eur_m"] > 0).all()
```

- [ ] **Step 7: Run the test**

Run: `cd football-transfer-valuation && pytest tests/test_comparables_seed.py -v`
Expected: 3 passed

- [ ] **Step 8: Commit**

```bash
git add football-transfer-valuation/requirements.txt football-transfer-valuation/conftest.py \
        football-transfer-valuation/data/comparables.csv \
        football-transfer-valuation/src/valuation/__init__.py \
        football-transfer-valuation/tests/test_comparables_seed.py
git commit -m "feat(valuation): scaffold project and seed comparables.csv with 11 real transfers"
```

---

### Task 2: Comparables loader with schema validation

**Files:**
- Create: `football-transfer-valuation/src/valuation/comparables.py`
- Test: `football-transfer-valuation/tests/test_comparables.py`

**Interfaces:**
- Consumes: `data/comparables.csv` (Task 1).
- Produces: `load_comparables(path: str) -> pandas.DataFrame` — every later task that needs the
  seed set calls this, never `pd.read_csv` directly.

- [ ] **Step 1: Write the failing tests**

```python
import textwrap

import pandas as pd
import pytest

from valuation.comparables import REQUIRED_COLUMNS, load_comparables


def _write_csv(tmp_path, content):
    path = tmp_path / "comparables.csv"
    path.write_text(textwrap.dedent(content))
    return str(path)


def test_loads_valid_csv(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        Test Player,50.0,24.0,winger,2,0.5,exact_percentile,"test"
        """,
    )
    df = load_comparables(path)
    assert len(df) == 1
    assert list(df.columns) == REQUIRED_COLUMNS


def test_missing_column_raises(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis
        Test Player,50.0,24.0,winger,2,0.5,exact_percentile
        """,
    )
    with pytest.raises(ValueError, match="missing required columns"):
        load_comparables(path)


def test_invalid_position_raises(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        Test Player,50.0,24.0,goalkeeper,2,0.5,exact_percentile,"test"
        """,
    )
    with pytest.raises(ValueError, match="invalid position"):
        load_comparables(path)


def test_invalid_league_tier_raises(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        Test Player,50.0,24.0,winger,99,0.5,exact_percentile,"test"
        """,
    )
    with pytest.raises(ValueError, match="invalid league_tier"):
        load_comparables(path)


def test_attacking_mid_position_is_valid(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        Test Player,30.0,25.0,attacking_mid,3,0.5,exact_minutes,"test"
        """,
    )
    df = load_comparables(path)
    assert df.iloc[0]["position"] == "attacking_mid"


def test_league_tier_four_is_valid(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        Test Player,15.0,24.0,winger,4,1.0,exact_minutes,"test"
        """,
    )
    df = load_comparables(path)
    assert df.iloc[0]["league_tier"] == 4


def test_empty_csv_raises(tmp_path):
    path = _write_csv(
        tmp_path,
        """\
        player,fee_eur_m,age_at_transfer,position,league_tier,per90_output,minutes_basis,source
        """,
    )
    with pytest.raises(ValueError, match="no rows"):
        load_comparables(path)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd football-transfer-valuation && pytest tests/test_comparables.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'valuation.comparables'`

- [ ] **Step 3: Write the implementation**

```python
"""Loads and validates the persistent comparable-transfer dataset."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    "player",
    "fee_eur_m",
    "age_at_transfer",
    "position",
    "league_tier",
    "per90_output",
    "minutes_basis",
    "source",
]
VALID_POSITIONS = {"winger", "forward", "attacking_mid"}
VALID_LEAGUE_TIERS = {1, 2, 3, 4}


def load_comparables(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"comparables.csv missing required columns: {missing}")

    df = df[REQUIRED_COLUMNS]

    bad_positions = sorted(set(df["position"]) - VALID_POSITIONS)
    if bad_positions:
        raise ValueError(f"comparables.csv has invalid position values: {bad_positions}")

    bad_tiers = sorted(set(df["league_tier"]) - VALID_LEAGUE_TIERS)
    if bad_tiers:
        raise ValueError(f"comparables.csv has invalid league_tier values: {bad_tiers}")

    if df.empty:
        raise ValueError("comparables.csv has no rows — seed it before fitting a model")

    return df
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd football-transfer-valuation && pytest tests/test_comparables.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add football-transfer-valuation/src/valuation/comparables.py football-transfer-valuation/tests/test_comparables.py
git commit -m "feat(valuation): add comparables loader with schema validation"
```

---

### Task 3: Regression valuation model

**Files:**
- Create: `football-transfer-valuation/src/valuation/model.py`
- Test: `football-transfer-valuation/tests/test_model.py`

**Interfaces:**
- Consumes: a `pandas.DataFrame` with the columns from Task 2's `REQUIRED_COLUMNS`.
- Produces: `FittedModel` (fields: `coefficients: dict[str, float]`, `intercept: float`,
  `n_comparables: int`; method `is_low_confidence() -> bool`), `fit_valuation_model(df) ->
  FittedModel`, `predict_fair_value(model, *, age_at_transfer, per90_output, league_tier,
  position) -> float`. Task 5 (verdict orchestration) calls both functions by these exact names.

- [ ] **Step 1: Write the failing tests**

```python
import numpy as np
import pandas as pd
import pytest

from valuation.model import (
    FEATURE_COLUMNS,
    LOW_CONFIDENCE_THRESHOLD,
    fit_valuation_model,
    predict_fair_value,
)


def _synthetic_comparables(n=20):
    """Noiseless data generated from a KNOWN linear formula, so OLS must recover it exactly:
    fee = 10 + 2*age + 5*per90_output - 1*league_tier + 3*is_forward + 6*is_attacking_mid
    (winger is the baseline: is_forward=0, is_attacking_mid=0)
    """
    rng = np.random.default_rng(42)
    ages = rng.uniform(19, 30, n)
    per90 = rng.uniform(0.2, 1.2, n)
    tiers = rng.integers(1, 5, n)  # 1-4
    position_codes = rng.integers(0, 3, n)  # 0=winger, 1=forward, 2=attacking_mid
    positions = ["winger", "forward", "attacking_mid"]
    is_forward = (position_codes == 1).astype(float)
    is_attacking_mid = (position_codes == 2).astype(float)
    fees = 10 + 2 * ages + 5 * per90 - 1 * tiers + 3 * is_forward + 6 * is_attacking_mid

    return pd.DataFrame(
        {
            "player": [f"Synthetic {i}" for i in range(n)],
            "fee_eur_m": fees,
            "age_at_transfer": ages,
            "position": [positions[c] for c in position_codes],
            "league_tier": tiers,
            "per90_output": per90,
            "minutes_basis": ["exact_percentile"] * n,
            "source": ["synthetic"] * n,
        }
    )


def test_fit_recovers_known_linear_relationship():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)

    assert model.intercept == pytest.approx(10, abs=0.1)
    assert model.coefficients["age_at_transfer"] == pytest.approx(2, abs=0.1)
    assert model.coefficients["per90_output"] == pytest.approx(5, abs=0.1)
    assert model.coefficients["league_tier"] == pytest.approx(-1, abs=0.1)
    assert model.coefficients["is_forward"] == pytest.approx(3, abs=0.1)
    assert model.coefficients["is_attacking_mid"] == pytest.approx(6, abs=0.1)


def test_predict_matches_known_formula():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)

    predicted = predict_fair_value(
        model, age_at_transfer=25.0, per90_output=0.8, league_tier=2, position="attacking_mid"
    )
    expected = 10 + 2 * 25.0 + 5 * 0.8 - 1 * 2 + 6 * 1
    assert predicted == pytest.approx(expected, abs=0.5)


def test_low_confidence_flag_true_below_threshold():
    df = _synthetic_comparables(n=11)
    model = fit_valuation_model(df)
    assert model.n_comparables == 11
    assert model.is_low_confidence() is True


def test_low_confidence_flag_false_at_or_above_threshold():
    df = _synthetic_comparables(n=LOW_CONFIDENCE_THRESHOLD)
    model = fit_valuation_model(df)
    assert model.is_low_confidence() is False


def test_predict_rejects_unknown_position():
    df = _synthetic_comparables()
    model = fit_valuation_model(df)
    with pytest.raises(ValueError, match="unknown position"):
        predict_fair_value(
            model, age_at_transfer=25.0, per90_output=0.8, league_tier=2, position="goalkeeper"
        )


def test_feature_columns_are_locked():
    assert FEATURE_COLUMNS == [
        "age_at_transfer",
        "per90_output",
        "league_tier",
        "is_forward",
        "is_attacking_mid",
    ]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd football-transfer-valuation && pytest tests/test_model.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'valuation.model'`

- [ ] **Step 3: Write the implementation**

```python
"""Linear regression valuation model:
fee ~ age + per90_output + league_tier + is_forward + is_attacking_mid.

Plain OLS via numpy.linalg.lstsq, not scikit-learn — the coefficients are a few lines of
inspectable linear algebra, matching the channel's "never a black box" positioning: every verdict
must be explainable on-screen as "here is the equation and here are its coefficients."
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "age_at_transfer",
    "per90_output",
    "league_tier",
    "is_forward",
    "is_attacking_mid",
]
LOW_CONFIDENCE_THRESHOLD = 15
VALID_POSITIONS = ("winger", "forward", "attacking_mid")


@dataclass
class FittedModel:
    coefficients: dict[str, float]
    intercept: float
    n_comparables: int

    def predict(self, features: dict[str, float]) -> float:
        value = self.intercept
        for name in FEATURE_COLUMNS:
            value += self.coefficients[name] * features[name]
        return value

    def is_low_confidence(self) -> bool:
        return self.n_comparables < LOW_CONFIDENCE_THRESHOLD


def _encode_position(position: str) -> dict[str, int]:
    """One-hot encode position with 'winger' as the baseline (both flags 0)."""
    if position not in VALID_POSITIONS:
        raise ValueError(f"unknown position: {position!r}")
    return {
        "is_forward": 1 if position == "forward" else 0,
        "is_attacking_mid": 1 if position == "attacking_mid" else 0,
    }


def fit_valuation_model(comparables: pd.DataFrame) -> FittedModel:
    df = comparables.copy()
    encoded = df["position"].apply(_encode_position).apply(pd.Series)
    df = pd.concat([df.reset_index(drop=True), encoded.reset_index(drop=True)], axis=1)

    X = df[FEATURE_COLUMNS].to_numpy(dtype=float)
    X = np.column_stack([np.ones(len(X)), X])
    y = df["fee_eur_m"].to_numpy(dtype=float)

    coeffs, *_ = np.linalg.lstsq(X, y, rcond=None)
    intercept = float(coeffs[0])
    feature_coeffs = dict(zip(FEATURE_COLUMNS, (float(c) for c in coeffs[1:])))

    return FittedModel(coefficients=feature_coeffs, intercept=intercept, n_comparables=len(df))


def predict_fair_value(
    model: FittedModel,
    *,
    age_at_transfer: float,
    per90_output: float,
    league_tier: int,
    position: str,
) -> float:
    features = {
        "age_at_transfer": age_at_transfer,
        "per90_output": per90_output,
        "league_tier": league_tier,
        **_encode_position(position),
    }
    return model.predict(features)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd football-transfer-valuation && pytest tests/test_model.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add football-transfer-valuation/src/valuation/model.py football-transfer-valuation/tests/test_model.py
git commit -m "feat(valuation): add OLS regression valuation model with low-confidence flag"
```

---

### Task 4: Capped narrative-adjustment layer

**Files:**
- Create: `football-transfer-valuation/src/valuation/adjustments.py`
- Test: `football-transfer-valuation/tests/test_adjustments.py`

**Interfaces:**
- Produces: `AdjustmentFactor` (frozen dataclass: `name: str, direction: str, magnitude_pct:
  float`, validates in `__post_init__`), `apply_adjustments(predicted_fair_value: float, factors:
  list[AdjustmentFactor]) -> float`. Task 5 imports both by these exact names.

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from valuation.adjustments import AdjustmentFactor, apply_adjustments


def test_single_up_adjustment_increases_value():
    factor = AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.05)
    result = apply_adjustments(100.0, [factor])
    assert result == pytest.approx(105.0)


def test_single_down_adjustment_decreases_value():
    factor = AdjustmentFactor(name="injury_history", direction="down", magnitude_pct=0.05)
    result = apply_adjustments(100.0, [factor])
    assert result == pytest.approx(95.0)


def test_no_adjustments_returns_unchanged_value():
    assert apply_adjustments(100.0, []) == pytest.approx(100.0)


def test_multiple_adjustments_stack():
    factors = [
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.04),
        AdjustmentFactor(name="contract_length_remaining", direction="down", magnitude_pct=0.02),
    ]
    result = apply_adjustments(100.0, factors)
    assert result == pytest.approx(102.0)


def test_exactly_five_factors_succeeds():
    factors = [
        AdjustmentFactor(name=name, direction="up", magnitude_pct=0.01)
        for name in [
            "injury_history",
            "contract_length_remaining",
            "sell_on_clause",
            "squad_need",
            "release_clause",
        ]
    ]
    apply_adjustments(100.0, factors)  # exactly 5 must succeed


def test_more_than_five_factors_raises():
    factors = [
        AdjustmentFactor(name=name, direction="up", magnitude_pct=0.01)
        for name in [
            "injury_history",
            "contract_length_remaining",
            "sell_on_clause",
            "squad_need",
            "release_clause",
        ]
    ]
    # The count check fires before the duplicate check (cheaper check first), so a
    # 6-item list — even one built by duplicating an existing factor — raises on
    # count, not on the duplicate.
    with pytest.raises(ValueError, match="at most 5 adjustment factors allowed"):
        apply_adjustments(100.0, factors + [factors[0]])


def test_duplicate_factor_name_raises():
    factors = [
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.02),
        AdjustmentFactor(name="squad_need", direction="down", magnitude_pct=0.01),
    ]
    with pytest.raises(ValueError, match="duplicate adjustment factor"):
        apply_adjustments(100.0, factors)


def test_unknown_factor_name_raises():
    with pytest.raises(ValueError, match="unknown adjustment factor"):
        AdjustmentFactor(name="fan_sentiment", direction="up", magnitude_pct=0.05)


def test_invalid_direction_raises():
    with pytest.raises(ValueError, match="direction must be"):
        AdjustmentFactor(name="squad_need", direction="sideways", magnitude_pct=0.05)


def test_magnitude_over_cap_raises():
    with pytest.raises(ValueError, match="magnitude_pct must be"):
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.06)


def test_zero_magnitude_raises():
    with pytest.raises(ValueError, match="magnitude_pct must be"):
        AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.0)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd football-transfer-valuation && pytest tests/test_adjustments.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'valuation.adjustments'`

- [ ] **Step 3: Write the implementation**

```python
"""Fixed, capped narrative-adjustment checklist applied on top of the regression verdict.

The regression number stays dominant: adjustments can only nudge it, at most 5% each, from a
closed list of 5 named factors — never enough to flip a verdict, and never an open-ended
"vibes" layer.
"""
from __future__ import annotations

from dataclasses import dataclass

MAX_ADJUSTMENT_FACTORS = 5
MAX_MAGNITUDE_PCT = 0.05

ALLOWED_FACTOR_NAMES = {
    "injury_history",
    "contract_length_remaining",
    "sell_on_clause",
    "squad_need",
    "release_clause",
}


@dataclass(frozen=True)
class AdjustmentFactor:
    name: str
    direction: str  # "up" or "down"
    magnitude_pct: float

    def __post_init__(self) -> None:
        if self.name not in ALLOWED_FACTOR_NAMES:
            raise ValueError(f"unknown adjustment factor: {self.name!r}")
        if self.direction not in ("up", "down"):
            raise ValueError(f"direction must be 'up' or 'down', got {self.direction!r}")
        if not (0 < self.magnitude_pct <= MAX_MAGNITUDE_PCT):
            raise ValueError(
                f"magnitude_pct must be in (0, {MAX_MAGNITUDE_PCT}], got {self.magnitude_pct}"
            )


def apply_adjustments(predicted_fair_value: float, factors: list[AdjustmentFactor]) -> float:
    if len(factors) > MAX_ADJUSTMENT_FACTORS:
        raise ValueError(
            f"at most {MAX_ADJUSTMENT_FACTORS} adjustment factors allowed, got {len(factors)}"
        )

    seen_names: set[str] = set()
    adjusted = predicted_fair_value
    for factor in factors:
        if factor.name in seen_names:
            raise ValueError(f"duplicate adjustment factor: {factor.name!r}")
        seen_names.add(factor.name)
        sign = 1 if factor.direction == "up" else -1
        adjusted += predicted_fair_value * sign * factor.magnitude_pct
    return adjusted
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd football-transfer-valuation && pytest tests/test_adjustments.py -v`
Expected: 11 passed

- [ ] **Step 5: Commit**

```bash
git add football-transfer-valuation/src/valuation/adjustments.py football-transfer-valuation/tests/test_adjustments.py
git commit -m "feat(valuation): add capped narrative-adjustment layer"
```

---

### Task 5: Verdict orchestration

**Files:**
- Create: `football-transfer-valuation/src/valuation/verdict.py`
- Test: `football-transfer-valuation/tests/test_verdict.py`

**Interfaces:**
- Consumes: `FittedModel`/`predict_fair_value` (Task 3), `AdjustmentFactor`/`apply_adjustments`
  (Task 4).
- Produces: `ValuationVerdict` (fields: `player, predicted_fair_value_eur_m, actual_fee_eur_m,
  adjusted_fair_value_eur_m, pct_over_under, adjustments_applied, low_confidence`),
  `compute_verdict(model, *, player, age_at_transfer, per90_output, league_tier, position,
  actual_fee_eur_m, adjustments=None) -> ValuationVerdict`. Task 6 (the CLI) calls this by name.

- [ ] **Step 1: Write the failing tests**

```python
import pytest

from valuation.adjustments import AdjustmentFactor
from valuation.model import FittedModel
from valuation.verdict import compute_verdict


def _flat_model(n_comparables=20):
    """A model whose prediction is always exactly 50, regardless of input, for
    arithmetic clarity in these tests."""
    return FittedModel(
        coefficients={
            "age_at_transfer": 0.0,
            "per90_output": 0.0,
            "league_tier": 0.0,
            "is_forward": 0.0,
            "is_attacking_mid": 0.0,
        },
        intercept=50.0,
        n_comparables=n_comparables,
    )


def test_verdict_with_no_adjustments_matches_raw_prediction():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=50.0,
    )
    assert verdict.predicted_fair_value_eur_m == pytest.approx(50.0)
    assert verdict.adjusted_fair_value_eur_m == pytest.approx(50.0)
    assert verdict.pct_over_under == pytest.approx(0.0)


def test_verdict_flags_overpayment():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=60.0,  # 20% above the flat 50.0 prediction
    )
    assert verdict.pct_over_under == pytest.approx(0.20)


def test_verdict_applies_adjustments_before_pct_over_under():
    model = _flat_model()
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=52.5,
        adjustments=[AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.05)],
    )
    # adjusted fair value = 50 * 1.05 = 52.5, so actual fee matches exactly -> 0%
    assert verdict.adjusted_fair_value_eur_m == pytest.approx(52.5)
    assert verdict.pct_over_under == pytest.approx(0.0)


def test_verdict_propagates_low_confidence_flag():
    model = _flat_model(n_comparables=8)
    verdict = compute_verdict(
        model,
        player="Test Player",
        age_at_transfer=24.0,
        per90_output=0.8,
        league_tier=2,
        position="forward",
        actual_fee_eur_m=50.0,
    )
    assert verdict.low_confidence is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd football-transfer-valuation && pytest tests/test_verdict.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'valuation.verdict'`

- [ ] **Step 3: Write the implementation**

```python
"""Orchestrates the regression model and adjustment layer into one published verdict."""
from __future__ import annotations

from dataclasses import dataclass

from valuation.adjustments import AdjustmentFactor, apply_adjustments
from valuation.model import FittedModel, predict_fair_value


@dataclass
class ValuationVerdict:
    player: str
    predicted_fair_value_eur_m: float
    actual_fee_eur_m: float
    adjusted_fair_value_eur_m: float
    pct_over_under: float  # positive = overpaid, negative = underpaid, vs adjusted fair value
    adjustments_applied: list[AdjustmentFactor]
    low_confidence: bool


def compute_verdict(
    model: FittedModel,
    *,
    player: str,
    age_at_transfer: float,
    per90_output: float,
    league_tier: int,
    position: str,
    actual_fee_eur_m: float,
    adjustments: list[AdjustmentFactor] | None = None,
) -> ValuationVerdict:
    adjustments = adjustments or []
    predicted = predict_fair_value(
        model,
        age_at_transfer=age_at_transfer,
        per90_output=per90_output,
        league_tier=league_tier,
        position=position,
    )
    adjusted = apply_adjustments(predicted, adjustments)
    pct_over_under = (actual_fee_eur_m - adjusted) / adjusted

    return ValuationVerdict(
        player=player,
        predicted_fair_value_eur_m=predicted,
        actual_fee_eur_m=actual_fee_eur_m,
        adjusted_fair_value_eur_m=adjusted,
        pct_over_under=pct_over_under,
        adjustments_applied=adjustments,
        low_confidence=model.is_low_confidence(),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd football-transfer-valuation && pytest tests/test_verdict.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add football-transfer-valuation/src/valuation/verdict.py football-transfer-valuation/tests/test_verdict.py
git commit -m "feat(valuation): orchestrate model + adjustments into ValuationVerdict"
```

---

### Task 6: CLI script — first real deliverable (Mason Greenwood verdict)

**Files:**
- Create: `football-transfer-valuation/scripts/run_valuation.py`

**Interfaces:**
- Consumes: `load_comparables` (Task 2), `fit_valuation_model` (Task 3), `AdjustmentFactor`
  (Task 4), `compute_verdict` (Task 5).
- Produces: printed verdict output — this is the manually-reviewed artifact per the ledger's
  Loop plan (Criterion 6), not something a later task imports.

- [ ] **Step 1: Write the script**

```python
"""Compute and print the valuation verdict for a single transfer.

First real run: Mason Greenwood, Marseille -> Fenerbahce, summer 2026 window.
Fee corrected 2026-07-14: independent verification (Goal, Turkiye Today, Milliyet)
converges on EUR40M fixed + EUR2M add-ons = EUR42M, not the EUR45M+EUR5M figure
from the original row-1 tracer research, which was wrong. Performance data
(16G/7A in 2,472 Ligue 1 minutes, npxG/90 = 0.46, top-8th-percentile Ligue 1)
is unaffected and still from the row-1 tracer.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from valuation.adjustments import AdjustmentFactor
from valuation.comparables import load_comparables
from valuation.model import fit_valuation_model
from valuation.verdict import compute_verdict

COMPARABLES_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "comparables.csv"


def main() -> None:
    comparables = load_comparables(str(COMPARABLES_PATH))
    model = fit_valuation_model(comparables)

    verdict = compute_verdict(
        model,
        player="Mason Greenwood",
        age_at_transfer=24.8,
        per90_output=0.84,  # (16 goals + 7 assists) per 90 min, 2,472 Ligue 1 minutes
        league_tier=2,  # Marseille, Ligue 1
        position="forward",
        actual_fee_eur_m=42.0,  # EUR40M fixed + EUR2M add-ons (verified 2026-07-14)
        adjustments=[
            AdjustmentFactor(name="squad_need", direction="up", magnitude_pct=0.04),
        ],
    )

    print(f"Player: {verdict.player}")
    print(f"Model-predicted fair value: EUR{verdict.predicted_fair_value_eur_m:.1f}M")
    print(f"After adjustments:          EUR{verdict.adjusted_fair_value_eur_m:.1f}M")
    print(f"Actual fee:                 EUR{verdict.actual_fee_eur_m:.1f}M")
    print(f"Verdict: {verdict.pct_over_under:+.1%} vs model fair value")
    if verdict.adjustments_applied:
        names = ", ".join(f.name for f in verdict.adjustments_applied)
        print(f"Adjustments applied: {names}")
    if verdict.low_confidence:
        print(
            f"WARNING: only {model.n_comparables} comparables in the seed set — "
            "low-confidence prediction, disclose this on-screen/in-thread"
        )


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run it and manually review the output**

Run: `cd football-transfer-valuation && python scripts/run_valuation.py`
Expected: prints a `Player:`, `Model-predicted fair value:`, `After adjustments:`, `Actual fee:`,
`Verdict:` block, plus the `WARNING: only 11 comparables...` line (the seed set is below the
15-row confidence threshold). This is the manual-verification checkpoint from the ledger's Loop
plan — read the printed verdict and sanity-check it against football knowledge before it goes
into any post. This script's output is not itself the published content; the creator writes the
short-form clip/thread copy around this number by hand.

- [ ] **Step 3: Commit**

```bash
git add football-transfer-valuation/scripts/run_valuation.py
git commit -m "feat(valuation): add CLI script, run first verdict for Greenwood transfer"
```

---

## Self-Review Notes

- **Spec coverage:** Deep Module 1 (comparables dataset) → Task 1 + 2. Deep Module 2 (valuation
  model + adjustment layer) → Tasks 3 + 4 + 5. "First video's subject: Greenwood" → Task 6.
  "Solo, manual, no automation" → no scraping/pipeline tasks exist, by design.
- **Placeholder scan:** no TBD/TODO; the one open item (npxG/npxA vs raw G+A/90) is documented as
  a permanent, disclosed simplification in Global Constraints, not a deferred placeholder.
- **Type consistency:** `FittedModel`, `AdjustmentFactor`, `ValuationVerdict` field names are
  identical across the Task 3/4/5/6 code blocks — checked by hand while writing this plan.
- **Known limitation, partially resolved:** the original 8 seed comparables were all Big-5-league
  transfers with zero Süper Lig representation — a real gap caught before implementation started
  (2026-07-14), not after. Task 1's seed now includes 3 real, verified Süper Lig-context transfers
  (Şimşir, Muçi, Kökçü), exercising `league_tier` 3 and 4 and the new `attacking_mid` position for
  the first time. The set is still thin (11 rows, below the 15-row confidence threshold) — the
  low-confidence flag exists specifically to keep this honest on-screen until it grows further,
  e.g. once Greenwood's own (corrected) transfer is added after publishing the first video.
- **Bug caught before implementation:** the original plan hard-coded Mason Greenwood's fee as
  EUR45M+EUR5M (from the row-1 tracer's research). Independent re-verification found the real
  figure is EUR40M+EUR2M=EUR42M. Fixed in Task 6 before any code was written — this would have
  been a wrong number in the channel's first published verdict.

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

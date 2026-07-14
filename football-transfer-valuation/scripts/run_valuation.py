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

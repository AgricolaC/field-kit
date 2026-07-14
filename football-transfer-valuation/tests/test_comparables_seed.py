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

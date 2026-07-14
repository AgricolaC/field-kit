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

"""Checks on the committed Parquet snapshot in data/marts/ (runs in CI, no database)."""

import json
from pathlib import Path

import pandas as pd
import pytest

from scripts.export_marts import TABLES

MARTS = Path(__file__).resolve().parent.parent / "data" / "marts"


@pytest.fixture(scope="module")
def info():
    return json.loads((MARTS / "export_info.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def frames():
    return {name: pd.read_parquet(MARTS / f"{name}.parquet") for name in TABLES}


def test_every_table_is_exported(frames):
    assert set(frames) == {"fact_ae_monthly", "dim_provider", "dim_region", "dim_date", "nhs_targets"}


def test_row_counts_match_export_info(frames, info):
    assert {name: len(df) for name, df in frames.items()} == info["row_counts"]


def test_fact_grain_is_one_row_per_provider_per_month(frames):
    fact = frames["fact_ae_monthly"]
    assert not fact.duplicated(["provider_code", "month_start_date"]).any()


def test_fact_keys_join_to_dimensions(frames):
    fact = frames["fact_ae_monthly"]
    assert set(fact["provider_code"]) <= set(frames["dim_provider"]["provider_code"])
    assert set(fact["region_key"]) <= set(frames["dim_region"]["region_key"])
    assert set(fact["month_start_date"]) <= set(frames["dim_date"]["month_start_date"])


def test_month_range_matches_export_info(frames, info):
    months = frames["dim_date"]["month_start_date"]
    assert months.min().strftime("%Y-%m") == info["first_month"]
    assert months.max().strftime("%Y-%m") == info["latest_month"]


def test_types_are_usable(frames):
    assert str(frames["fact_ae_monthly"]["month_start_date"].dtype).startswith("datetime64")
    assert frames["nhs_targets"]["pct_within_4h"].dtype == "float64"

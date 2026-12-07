"""The app's calculations (app/metrics.py, app/data.py).

1. Rounding and threshold rules on small hand-made numbers.
2. The figures the app shows match analysis/results/, which the SQL in analysis/
   produced from the database. Both read the same marts (the app through the
   committed Parquet snapshot), so any difference means one of them is wrong.
   These run in CI: no database needed.
"""

from pathlib import Path

import pandas as pd
import pytest

from app import metrics
from app.data import (
    complete_rolling_years,
    latest_12_months,
    previous_12_months,
    read_marts,
)

RESULTS = Path(__file__).resolve().parent.parent / "analysis" / "results"


# ---- 1. rules ----


@pytest.mark.parametrize(
    "num, den, expected",
    [
        (1, 8, 12.5),
        (1, 16, 6.3),  # 6.25 rounds half away from zero, like PostgreSQL (Python's round() gives 6.2)
        (-1, 16, -6.3),
        (2, 3, 66.7),
        (0, 5, 0.0),
        (5, 0, None),  # no denominator, no percentage
    ],
)
def test_pct_rounds_like_postgresql(num, den, expected):
    assert metrics.pct(num, den) == expected


def test_pct_within_4h_is_from_counts():
    assert metrics.pct_within_4h(1000, 250) == 75.0
    assert metrics.pct_within_4h(0, 0) is None


def test_change_pp_uses_unrounded_values():
    # 74.44% -> 74.95%: rounded values 74.4 and 75.0 would give 0.6, the real change is 0.51
    assert metrics.change_pp(10_000, 2_556, 10_000, 2_505) == 0.5


@pytest.mark.parametrize(
    "attendances, over_4h, expected",
    [(100, 5, True), (100, 6, False), (20, 1, True), (19, 1, False), (0, 0, False)],
)
def test_meets_standard_at_exactly_95(attendances, over_4h, expected):
    assert metrics.meets_standard(attendances, over_4h) is expected


# ---- 2. periods and figures from the committed snapshot ----


@pytest.fixture(scope="module")
def marts():
    return read_marts()


def test_rolling_years_are_newest_first(marts):
    years = complete_rolling_years(marts.dates)
    latest, previous = latest_12_months(marts.dates), previous_12_months(marts.dates)
    assert len(latest) == len(previous) == 12
    assert min(latest) > max(previous)
    assert years[0].startswith(min(latest).strftime("%b %Y"))


def _expected(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / f"{name}.csv")


def _as_results(df: pd.DataFrame, expected: pd.DataFrame) -> pd.DataFrame:
    """Give the app's frame the results file's shape: month as YYYY-MM, same column names."""
    df = df.copy()
    if "month_start_date" in df:
        df.insert(0, "month", df.pop("month_start_date").dt.strftime("%Y-%m"))
    assert len(df.columns) == len(expected.columns)
    df.columns = expected.columns
    return df.reset_index(drop=True)


CASES = {
    "q1_type1_providers_missing_4h_standard": lambda m: metrics.type1_providers_missing_standard(
        m.fact, m.providers, m.regions
    ),
    "q1b_providers_meeting_standard_by_month": lambda m: metrics.providers_meeting_standard_by_month(m.fact),
    "q2_england_monthly_trend": lambda m: metrics.england_monthly(m.fact),
    "q3_regional_differences_last_12_months": lambda m: metrics.regional_summary(
        m.fact, m.regions, latest_12_months(m.dates)
    ),
    "q4_providers_12h_waits_last_12_months": lambda m: metrics.providers_12h_waits(
        m.fact, m.providers, m.regions, latest_12_months(m.dates)
    ),
    "q5_year_on_year_by_region": lambda m: metrics.year_on_year(
        m.fact, m.regions, previous_12_months(m.dates), latest_12_months(m.dates)
    ),
}


def test_every_saved_result_has_a_check():
    assert {p.stem for p in RESULTS.glob("q*.csv")} == set(CASES)


@pytest.mark.parametrize("name", sorted(CASES))
def test_app_figures_match_saved_results(marts, name):
    """Same rows, same order, same values as the SQL output."""
    expected = _expected(name)
    got = _as_results(CASES[name](marts), expected)
    pd.testing.assert_frame_equal(got, expected, check_dtype=False)

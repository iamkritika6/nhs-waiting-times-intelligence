"""Load the committed Parquet snapshot of the marts (data/marts/) and work out time periods.

The app never connects to PostgreSQL: scripts/export_marts.py writes this snapshot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import streamlit as st

MARTS_DIR = Path(__file__).resolve().parent.parent / "data" / "marts"
TABLES = ("fact_ae_monthly", "dim_provider", "dim_region", "dim_date", "nhs_targets")


@dataclass(frozen=True)
class Marts:
    fact: pd.DataFrame
    providers: pd.DataFrame
    regions: pd.DataFrame
    dates: pd.DataFrame
    targets: pd.DataFrame
    info: dict


def read_marts(marts_dir: Path = MARTS_DIR) -> Marts:
    frames = {name: pd.read_parquet(marts_dir / f"{name}.parquet") for name in TABLES}
    info = json.loads((marts_dir / "export_info.json").read_text(encoding="utf-8"))
    return Marts(
        fact=frames["fact_ae_monthly"],
        providers=frames["dim_provider"],
        regions=frames["dim_region"],
        dates=frames["dim_date"].sort_values("month_start_date", ignore_index=True),
        targets=frames["nhs_targets"],
        info=info,
    )


@st.cache_data(show_spinner=False)
def load_marts() -> Marts:
    """Cached for the whole app session; the files only change when a new snapshot is committed."""
    return read_marts()


# ---- time periods (from dim_date, so they move forward when a new month is loaded) ----


def latest_month(dates: pd.DataFrame) -> pd.Timestamp:
    return dates["month_start_date"].max()


def months_in_rolling_year(dates: pd.DataFrame, rolling_year: str) -> list[pd.Timestamp]:
    return dates.loc[dates["rolling_year"] == rolling_year, "month_start_date"].tolist()


def complete_rolling_years(dates: pd.DataFrame) -> list[str]:
    """Complete 12-month periods ending on the latest month, newest first."""
    # rolling_year_number counts back from the latest month: 0 = latest 12 months, 1 = the 12 before.
    years = dates[dates["rolling_year_complete"]].sort_values("rolling_year_number")
    return years["rolling_year"].drop_duplicates().tolist()


def latest_12_months(dates: pd.DataFrame) -> list[pd.Timestamp]:
    return dates.loc[dates["is_latest_12_months"], "month_start_date"].tolist()


def previous_12_months(dates: pd.DataFrame) -> list[pd.Timestamp]:
    """The 12 months before the latest 12 (empty if the data is shorter than 24 months)."""
    years = complete_rolling_years(dates)
    return months_in_rolling_year(dates, years[1]) if len(years) > 1 else []


def month_label(dates: pd.DataFrame, month: pd.Timestamp) -> str:
    return dates.loc[dates["month_start_date"] == month, "month_label"].iloc[0]


def same_month_last_year(month: pd.Timestamp) -> pd.Timestamp:
    return month - pd.DateOffset(years=1)


def target_pct(targets: pd.DataFrame, code: str) -> float:
    return float(targets.loc[targets["target_code"] == code, "pct_within_4h"].iloc[0])

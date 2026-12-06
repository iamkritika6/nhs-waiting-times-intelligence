"""Export the dbt marts to Parquet files for the Streamlit app.

    python scripts/export_marts.py

Streamlit Community Cloud cannot reach the local PostgreSQL database, so the app
reads a committed snapshot of the five mart tables instead. Re-run this after
each monthly load and dbt build, then commit data/marts/.

Writes data/marts/<table>.parquet and data/marts/export_info.json (export time,
month range and row counts), so the app can show how fresh its data is.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from collections.abc import Sequence
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT_DIR = ROOT / "data" / "marts"

# Table -> ORDER BY, so files are written in a fixed order and only change
# in git when the data itself changes.
TABLES: dict[str, str] = {
    "fact_ae_monthly": "month_start_date, provider_code",
    "dim_provider": "provider_code",
    "dim_region": "region_name",
    "dim_date": "month_start_date",
    "nhs_targets": "target_code",
}


def to_frame(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> pd.DataFrame:
    """Turn database rows into a DataFrame with clean types.

    psycopg2 returns NUMERIC as Decimal and DATE as datetime.date; Parquet and
    pandas work better with float and datetime64, so those columns are converted.
    """
    df = pd.DataFrame(list(rows), columns=list(columns))
    for col in df.columns:
        sample = df[col].dropna()
        if sample.empty:
            continue
        first = sample.iloc[0]
        if isinstance(first, Decimal):
            df[col] = df[col].map(lambda v: None if v is None else float(v)).astype("float64")
        elif isinstance(first, dt.date) and not isinstance(first, dt.datetime):
            df[col] = pd.to_datetime(df[col])
    return df


def build_export_info(frames: dict[str, pd.DataFrame], exported_at: dt.datetime) -> dict:
    """Summary written next to the Parquet files."""
    months = frames["dim_date"]["month_start_date"]
    return {
        "exported_at_utc": exported_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "first_month": months.min().strftime("%Y-%m"),
        "latest_month": months.max().strftime("%Y-%m"),
        "row_counts": {name: int(len(df)) for name, df in frames.items()},
        "source": "NHS England, A&E Attendances and Emergency Admissions",
        "licence": "Contains public sector information licensed under the Open Government Licence v3.0.",
    }


def read_table(conn, table: str, order_by: str) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(f"SELECT * FROM marts.{table} ORDER BY {order_by}")  # names are fixed above
        columns = [d[0] for d in cur.description]
        return to_frame(columns, cur.fetchall())


def export(conn, out_dir: Path = OUT_DIR) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = {name: read_table(conn, name, order) for name, order in TABLES.items()}
    for name, df in frames.items():
        df.to_parquet(out_dir / f"{name}.parquet", index=False)
    info = build_export_info(frames, dt.datetime.now(dt.UTC))
    (out_dir / "export_info.json").write_text(
        json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return info


def main() -> int:
    from ingestion import db

    conn = db.connect()
    try:
        info = export(conn)
    finally:
        conn.close()
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

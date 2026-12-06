"""Export of the marts to Parquet.

The conversion functions are tested on hand-made rows (these run everywhere).
The database test exports the real marts and compares row counts; it skips with
a clear reason when PostgreSQL or the marts are not available, as in CI, where
the NHS files are never downloaded.
"""

import datetime as dt
import json
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from scripts.export_marts import TABLES, build_export_info, export, to_frame

ROOT = Path(__file__).resolve().parent.parent


def test_to_frame_converts_decimal_and_date_types():
    df = to_frame(
        ["code", "pct", "month", "rows", "flag"],
        [("a", Decimal("95.00"), dt.date(2026, 3, 1), 10, True), ("b", None, None, 20, False)],
    )
    assert df["pct"].dtype == "float64"
    assert df["pct"].iloc[0] == 95.0 and pd.isna(df["pct"].iloc[1])
    assert str(df["month"].dtype).startswith("datetime64")
    assert df["month"].iloc[0] == pd.Timestamp("2026-03-01")
    assert df["rows"].tolist() == [10, 20]
    assert df["flag"].tolist() == [True, False]


def test_to_frame_keeps_all_null_column():
    df = to_frame(["x"], [(None,), (None,)])
    assert df["x"].isna().all()


def test_build_export_info():
    frames = {
        "dim_date": pd.DataFrame({"month_start_date": pd.to_datetime(["2024-11-01", "2026-10-01"])}),
        "fact_ae_monthly": pd.DataFrame({"a": [1, 2, 3]}),
    }
    info = build_export_info(frames, dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.UTC))
    assert info["exported_at_utc"] == "2026-12-06T12:00:00Z"
    assert (info["first_month"], info["latest_month"]) == ("2024-11", "2026-10")
    assert info["row_counts"] == {"dim_date": 2, "fact_ae_monthly": 3}
    assert "Open Government Licence v3.0" in info["licence"]


@pytest.fixture
def marts_conn():
    psycopg2 = pytest.importorskip("psycopg2")
    from ingestion import db

    try:
        conn = db.connect()
    except (psycopg2.OperationalError, RuntimeError) as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'marts'")
        n_tables = cur.fetchone()[0]
    if n_tables == 0:
        conn.close()
        pytest.skip("marts schema not built in this database (CI has no NHS data); run the pipeline locally")
    yield conn
    conn.close()


@pytest.mark.db
def test_export_row_counts_match_the_marts(marts_conn, tmp_path):
    info = export(marts_conn, tmp_path)
    with marts_conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f"SELECT count(*) FROM marts.{table}")
            db_rows = cur.fetchone()[0]
            parquet_rows = len(pd.read_parquet(tmp_path / f"{table}.parquet"))
            assert parquet_rows == db_rows == info["row_counts"][table], table


@pytest.mark.db
def test_committed_snapshot_is_up_to_date(marts_conn):
    """Fails if the marts changed but data/marts/ was not re-exported and committed."""
    committed = json.loads((ROOT / "data" / "marts" / "export_info.json").read_text(encoding="utf-8"))
    with marts_conn.cursor() as cur:
        for table in TABLES:
            cur.execute(f"SELECT count(*) FROM marts.{table}")
            assert cur.fetchone()[0] == committed["row_counts"][table], (
                f"{table}: re-run scripts/export_marts.py"
            )

"""Run every analysis query and save its real output.

    python scripts/run_analysis.py

For each analysis/q*.sql file this writes analysis/results/<name>.csv and
analysis/results/<name>.md, so every number shown in the README can be traced
to the query file and run that produced it.
"""

from __future__ import annotations

import csv
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

ANALYSIS_DIR = ROOT / "analysis"
RESULTS_DIR = ANALYSIS_DIR / "results"


def format_value(value: object) -> str:
    """Integers get thousands separators; decimals keep their rounding; NULL shows as blank."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, Decimal):
        return str(value)
    return str(value)


def to_markdown(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> str:
    """Render a Markdown table; numbers are right-aligned."""

    def is_number(v: object) -> bool:
        return isinstance(v, (int, Decimal, float)) and not isinstance(v, bool)

    numeric = [bool(rows) and all(is_number(r[i]) or r[i] is None for r in rows) for i in range(len(columns))]
    header = "| " + " | ".join(columns) + " |"
    divider = "|" + "|".join("---:" if n else "---" for n in numeric) + "|"
    body = ["| " + " | ".join(format_value(v) for v in row) + " |" for row in rows]
    return "\n".join([header, divider, *body])


def run_query(conn, sql_text: str) -> tuple[list[str], list[tuple]]:
    with conn.cursor() as cur:
        cur.execute(sql_text)
        columns = [d[0] for d in cur.description]
        return columns, cur.fetchall()


def main() -> int:
    from ingestion import db

    RESULTS_DIR.mkdir(exist_ok=True)
    run_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    conn = db.connect()
    try:
        for path in sorted(ANALYSIS_DIR.glob("q*.sql")):
            columns, rows = run_query(conn, path.read_text(encoding="utf-8"))
            with open(RESULTS_DIR / f"{path.stem}.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")  # LF on every OS
                writer.writerow(columns)
                writer.writerows(rows)
            table = to_markdown(columns, rows)
            (RESULTS_DIR / f"{path.stem}.md").write_text(
                f"Query: `analysis/{path.name}`  \nRun: {run_at}\n\n{table}\n",
                encoding="utf-8",
                newline="\n",
            )
            print(f"\n### {path.stem} ({len(rows)} rows)\n\n{table}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

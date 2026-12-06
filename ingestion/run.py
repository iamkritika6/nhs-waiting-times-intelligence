"""Command-line entry point.

python -m ingestion.run                 # download missing files, then load
python -m ingestion.run --no-download   # use only files already in data/raw/
python -m ingestion.run --skip-load     # download and check files, no database
"""

from __future__ import annotations

import argparse
from pathlib import Path

import requests

from ingestion import db
from ingestion.download import get_file, read_manifest
from ingestion.load import ensure_schema, load_file
from ingestion.parse import check_period, parse_ae_csv

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "sources" / "manifest.csv"
RAW_DIR = ROOT / "data" / "raw"
LOG_PATH = RAW_DIR / "download_log.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest NHS England A&E monthly files.")
    parser.add_argument("--no-download", action="store_true", help="only use files already in data/raw/")
    parser.add_argument("--force-download", action="store_true", help="download again even if present")
    parser.add_argument("--skip-load", action="store_true", help="do not touch the database")
    args = parser.parse_args(argv)

    entries = read_manifest(MANIFEST)
    session = requests.Session()
    conn = None
    if not args.skip_load:
        conn = db.connect()
        ensure_schema(conn)

    counts: dict[str, int] = {}
    try:
        for entry in entries:
            record = get_file(
                entry,
                RAW_DIR / entry.dataset,
                LOG_PATH,
                session,
                allow_download=not args.no_download,
                force=args.force_download,
            )
            parsed = parse_ae_csv(record.local_path.read_bytes())
            check_period(parsed, entry.period)
            action = "checked" if conn is None else load_file(conn, record, parsed)
            counts[action] = counts.get(action, 0) + 1
            print(
                f"{entry.period}  {action:<8} {len(parsed.rows):>4} rows  "
                f"{record.method:<8} {record.sha256[:12]}  {entry.file_name}"
            )
    finally:
        if conn is not None:
            conn.close()

    print("Summary:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

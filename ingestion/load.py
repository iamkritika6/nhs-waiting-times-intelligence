"""Load parsed files into the raw schema, idempotently.

Rule: one loaded file per (dataset, month).
- Same month, same SHA-256 as already loaded  -> skip (re-running changes nothing).
- Same month, different SHA-256 (a revision)  -> delete that month's rows, insert the new ones.
- Month not loaded yet                         -> insert.
Each file is handled in one transaction, so a failure never leaves a half-loaded month.
"""

from __future__ import annotations

from pathlib import Path

from psycopg2 import sql
from psycopg2.extras import execute_values

from ingestion.download import FileRecord
from ingestion.parse import RAW_COLUMNS, ParsedFile

SCHEMA_SQL = Path(__file__).resolve().parent.parent / "sql" / "raw_schema.sql"
LINEAGE_COLUMNS = ("source_period", "source_file", "file_sha256", "source_line")


def decide_action(loaded_sha: str | None, new_sha: str) -> str:
    if loaded_sha is None:
        return "insert"
    if loaded_sha == new_sha:
        return "skip"
    return "replace"


def ensure_schema(conn, schema: str = "raw") -> None:
    ddl = SCHEMA_SQL.read_text(encoding="utf-8")
    with conn, conn.cursor() as cur:
        cur.execute(sql.SQL(ddl).format(schema=sql.Identifier(schema)))


def load_file(conn, record: FileRecord, parsed: ParsedFile, schema: str = "raw") -> str:
    """Load one file. Returns the action taken: insert, replace or skip."""
    entry = record.entry
    s = sql.Identifier(schema)
    with conn, conn.cursor() as cur:  # commits on success, rolls back on error
        cur.execute(
            sql.SQL(
                "SELECT file_sha256 FROM {}.file_log WHERE dataset = %s AND source_period = %s FOR UPDATE"
            ).format(s),
            (entry.dataset, entry.period),
        )
        found = cur.fetchone()
        action = decide_action(found[0] if found else None, record.sha256)
        if action == "skip":
            return action

        cur.execute(
            sql.SQL("DELETE FROM {}.ae_monthly WHERE source_period = %s").format(s),
            (entry.period,),
        )
        columns = sql.SQL(", ").join(map(sql.Identifier, RAW_COLUMNS + LINEAGE_COLUMNS))
        insert = sql.SQL("INSERT INTO {}.ae_monthly ({}) VALUES %s").format(s, columns)
        values = [
            values_ + (entry.period, record.local_path.name, record.sha256, line)
            for line, values_ in parsed.rows
        ]
        execute_values(cur, insert.as_string(cur), values, page_size=500)

        cur.execute(
            sql.SQL(
                """
                INSERT INTO {}.file_log
                    (dataset, source_period, source_url, local_file, file_sha256,
                     download_method, downloaded_at, row_count, loaded_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, now())
                ON CONFLICT (dataset, source_period) DO UPDATE SET
                    source_url = EXCLUDED.source_url,
                    local_file = EXCLUDED.local_file,
                    file_sha256 = EXCLUDED.file_sha256,
                    download_method = EXCLUDED.download_method,
                    downloaded_at = EXCLUDED.downloaded_at,
                    row_count = EXCLUDED.row_count,
                    loaded_at = now()
                """
            ).format(s),
            (
                entry.dataset,
                entry.period,
                entry.url,
                record.local_path.name,
                record.sha256,
                record.method,
                record.downloaded_at,
                len(parsed.rows),
            ),
        )
    return action

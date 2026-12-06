"""Load logic. The decision rule is tested on its own; the database test
proves idempotency for real and is skipped when PostgreSQL is not running."""

import uuid
from pathlib import Path

import pytest

from ingestion.download import FileRecord, ManifestEntry
from ingestion.load import decide_action, ensure_schema, load_file
from ingestion.parse import parse_ae_csv
from tests.conftest import build_csv, provider_row, total_row


@pytest.mark.parametrize(
    "loaded, new, expected",
    [(None, "aaa", "insert"), ("aaa", "aaa", "skip"), ("aaa", "bbb", "replace")],
)
def test_decide_action(loaded, new, expected):
    assert decide_action(loaded, new) == expected


@pytest.fixture
def db_schema():
    psycopg2 = pytest.importorskip("psycopg2")
    from ingestion import db

    try:
        conn = db.connect()
    except (psycopg2.OperationalError, RuntimeError) as exc:
        pytest.skip(f"PostgreSQL not available: {exc}")
    schema = f"test_raw_{uuid.uuid4().hex[:8]}"
    ensure_schema(conn, schema)
    yield conn, schema
    with conn, conn.cursor() as cur:
        cur.execute(f'DROP SCHEMA "{schema}" CASCADE')
    conn.close()


def _record(sha, name="October-2026-CSV-WD35qg.csv"):
    entry = ManifestEntry("ae_monthly", "2026-10", "https://www.england.nhs.uk/x/" + name, "link")
    return FileRecord(entry, Path(name), sha, "manual", None)


def _counts(conn, schema):
    with conn.cursor() as cur:
        cur.execute(f'SELECT count(*) FROM "{schema}".ae_monthly')
        rows = cur.fetchone()[0]
        cur.execute(f'SELECT count(*), max(file_sha256) FROM "{schema}".file_log')
        logs, sha = cur.fetchone()
    return rows, logs, sha


@pytest.mark.db
def test_loading_twice_does_not_duplicate(db_schema):
    conn, schema = db_schema
    parsed = parse_ae_csv(
        build_csv([provider_row(org_code="AAA"), provider_row(org_code="BBB"), total_row()])
    )

    assert load_file(conn, _record("sha-1"), parsed, schema) == "insert"
    assert load_file(conn, _record("sha-1"), parsed, schema) == "skip"
    assert _counts(conn, schema) == (3, 1, "sha-1")


@pytest.mark.db
def test_revised_file_replaces_the_month(db_schema):
    conn, schema = db_schema
    original = parse_ae_csv(
        build_csv([provider_row(org_code="AAA"), provider_row(org_code="BBB"), total_row()])
    )
    revised = parse_ae_csv(build_csv([provider_row(org_code="AAA"), total_row()]))

    load_file(conn, _record("sha-1"), original, schema)
    assert load_file(conn, _record("sha-2", "October-2026-revised.csv"), revised, schema) == "replace"
    assert _counts(conn, schema) == (2, 1, "sha-2")

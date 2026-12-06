"""Shared helpers: build small A&E-shaped CSV files in memory."""

from __future__ import annotations

import pytest

from ingestion.parse import EXPECTED_HEADER


def _csv_line(values) -> str:
    out = []
    for v in values:
        v = str(v)
        out.append(f'"{v}"' if "," in v else v)
    return ",".join(out)


def provider_row(
    period_label="MSitAE-OCTOBER-2026",
    org_code="RAN",
    parent_org="NHS ENGLAND LONDON",
    org_name="EXAMPLE NHS TRUST",
    fill="0",
):
    return [period_label, org_code, parent_org, org_name] + [fill] * (len(EXPECTED_HEADER) - 4)


def total_row(fill="0"):
    return ["TOTAL"] * 4 + [fill] * (len(EXPECTED_HEADER) - 4)


def build_csv(rows, header=EXPECTED_HEADER, line_end="\r\n", encoding="utf-8") -> bytes:
    lines = [_csv_line(header)] + [_csv_line(r) for r in rows]
    return (line_end.join(lines) + line_end).encode(encoding)


@pytest.fixture
def make_csv():
    return build_csv

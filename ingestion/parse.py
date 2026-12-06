"""Read an A&E monthly CSV into rows of text, checking its shape on the way.

Nothing here converts types or cleans values: that is staging's job (dbt).
This module only answers "is this the file we expect, and what are its rows?"
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass

# The header exactly as NHS England publishes it (checked against the
# November 2024 and October 2026 files, which are identical).
EXPECTED_HEADER: tuple[str, ...] = (
    "Period",
    "Org Code",
    "Parent Org",
    "Org name",
    "A&E attendances Type 1",
    "A&E attendances Type 2",
    "A&E attendances Other A&E Department",
    "A&E attendances Booked Appointments Type 1",
    "A&E attendances Booked Appointments Type 2",
    "A&E attendances Booked Appointments Other Department",
    "Attendances over 4hrs Type 1",
    "Attendances over 4hrs Type 2",
    "Attendances over 4hrs Other Department",
    "Attendances over 4hrs Booked Appointments Type 1",
    "Attendances over 4hrs Booked Appointments Type 2",
    "Attendances over 4hrs Booked Appointments Other Department",
    "Patients who have waited 4-12 hs from DTA to admission",
    "Patients who have waited 12+ hrs from DTA to admission",
    "Emergency admissions via A&E - Type 1",
    "Emergency admissions via A&E - Type 2",
    "Emergency admissions via A&E - Other A&E department",
    "Other emergency admissions",
)

# Matching column names in the raw table (same order as EXPECTED_HEADER).
RAW_COLUMNS: tuple[str, ...] = (
    "period",
    "org_code",
    "parent_org",
    "org_name",
    "att_type1",
    "att_type2",
    "att_other",
    "att_booked_type1",
    "att_booked_type2",
    "att_booked_other",
    "over4h_type1",
    "over4h_type2",
    "over4h_other",
    "over4h_booked_type1",
    "over4h_booked_type2",
    "over4h_booked_other",
    "dta_wait_4_12h",
    "dta_wait_12h_plus",
    "emerg_adm_ae_type1",
    "emerg_adm_ae_type2",
    "emerg_adm_ae_other",
    "emerg_adm_other",
)

TOTAL_MARKER = "TOTAL"

_MONTHS = {
    "JANUARY": 1,
    "FEBRUARY": 2,
    "MARCH": 3,
    "APRIL": 4,
    "MAY": 5,
    "JUNE": 6,
    "JULY": 7,
    "AUGUST": 8,
    "SEPTEMBER": 9,
    "OCTOBER": 10,
    "NOVEMBER": 11,
    "DECEMBER": 12,
}
_PERIOD_LABEL = re.compile(r"^MSITAE-([A-Z]+)-(\d{4})$")  # compared after .upper()


class ParseError(ValueError):
    """The file is not the shape we expect. The message says what is wrong."""


@dataclass(frozen=True)
class ParsedFile:
    # (line number in the file, values as text) for every non-blank data row,
    # TOTAL row included. Line 1 is the header, so data starts at line 2.
    rows: tuple[tuple[int, tuple[str, ...]], ...]


def decode_bytes(data: bytes) -> str:
    """UTF-8 (with or without a byte-order mark), falling back to Windows-1252."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def check_header(header: list[str]) -> None:
    found = tuple(name.strip() for name in header)
    if found == EXPECTED_HEADER:
        return
    missing = [c for c in EXPECTED_HEADER if c not in found]
    unexpected = [c for c in found if c not in EXPECTED_HEADER]
    detail = []
    if missing:
        detail.append(f"missing: {missing}")
    if unexpected:
        detail.append(f"unexpected: {unexpected}")
    if not detail:
        detail.append("same columns but in a different order")
    raise ParseError("Header does not match the expected A&E layout (" + "; ".join(detail) + ").")


def parse_ae_csv(data: bytes) -> ParsedFile:
    """Split the file into text rows, checking the header and field counts."""
    reader = csv.reader(io.StringIO(decode_bytes(data), newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ParseError("File is empty.") from None
    check_header(header)

    rows = []
    for values in reader:
        line = reader.line_num
        if not values or all(v.strip() == "" for v in values):
            continue  # blank line (e.g. at the end of the file)
        if len(values) != len(EXPECTED_HEADER):
            raise ParseError(f"Line {line} has {len(values)} fields; expected {len(EXPECTED_HEADER)}.")
        rows.append((line, tuple(values)))  # values kept exactly, spaces and all

    if not any(v[0] != TOTAL_MARKER for _, v in rows):
        raise ParseError("File has a header but no provider rows.")
    return ParsedFile(rows=tuple(rows))


def period_label_to_month(label: str) -> str:
    """'MSitAE-OCTOBER-2026' -> '2026-10'."""
    match = _PERIOD_LABEL.match(label.strip().upper())
    if not match or match.group(1) not in _MONTHS:
        raise ParseError(f"Unrecognised period label {label!r}.")
    return f"{match.group(2)}-{_MONTHS[match.group(1)]:02d}"


def check_period(parsed: ParsedFile, expected_period: str) -> None:
    """Every provider row must belong to the month the manifest says this file is."""
    for line, values in parsed.rows:
        if values[0] == TOTAL_MARKER:
            continue
        found = period_label_to_month(values[0])
        if found != expected_period:
            raise ParseError(
                f"Line {line} is for {found}, but the manifest says this file is {expected_period}."
            )

import pytest

from ingestion.parse import (
    EXPECTED_HEADER,
    RAW_COLUMNS,
    ParseError,
    check_period,
    decode_bytes,
    parse_ae_csv,
    period_label_to_month,
)
from tests.conftest import provider_row, total_row


def test_raw_columns_line_up_with_header():
    assert len(RAW_COLUMNS) == len(EXPECTED_HEADER) == 22
    assert len(set(RAW_COLUMNS)) == 22


def test_rows_are_kept_as_text_with_line_numbers(make_csv):
    parsed = parse_ae_csv(make_csv([provider_row(fill="1234"), total_row(fill="99")]))
    assert [line for line, _ in parsed.rows] == [2, 3]
    first = parsed.rows[0][1]
    assert first[0] == "MSitAE-OCTOBER-2026"
    assert first[4] == "1234"  # still a string, not an int
    assert all(isinstance(v, str) for v in first)


def test_total_row_is_kept_for_reconciliation(make_csv):
    parsed = parse_ae_csv(make_csv([provider_row(), total_row()]))
    assert parsed.rows[-1][1][0] == "TOTAL"


def test_quoted_commas_in_names_stay_in_one_field(make_csv):
    row = provider_row(org_name="WRIGHTINGTON, WIGAN AND LEIGH TEACHING HOSPITALS NHS FOUNDATION TRUST")
    parsed = parse_ae_csv(make_csv([row]))
    assert parsed.rows[0][1][3].startswith("WRIGHTINGTON, WIGAN")
    assert len(parsed.rows[0][1]) == 22


def test_values_are_not_trimmed_in_raw(make_csv):
    # The Nov 2024 file has "NHS ENGLAND MIDLANDS " with a trailing space.
    # Raw keeps it; staging will trim it.
    parsed = parse_ae_csv(make_csv([provider_row(parent_org="NHS ENGLAND MIDLANDS ")]))
    assert parsed.rows[0][1][2] == "NHS ENGLAND MIDLANDS "


def test_blank_lines_are_ignored(make_csv):
    data = make_csv([provider_row()]) + b"\r\n\r\n,,,\r\n"
    assert len(parse_ae_csv(data).rows) == 1


def test_byte_order_mark_is_removed(make_csv):
    data = b"\xef\xbb\xbf" + make_csv([provider_row()])
    assert len(parse_ae_csv(data).rows) == 1  # header still matches


def test_windows_1252_fallback():
    assert decode_bytes("ST JOHN’S".encode("cp1252")) == "ST JOHN’S"


def test_unix_line_endings_work(make_csv):
    assert len(parse_ae_csv(make_csv([provider_row()], line_end="\n")).rows) == 1


def test_changed_header_is_rejected_loudly(make_csv):
    header = list(EXPECTED_HEADER)
    header[4] = "A&E attendances Type One"
    with pytest.raises(ParseError, match="missing.*A&E attendances Type 1"):
        parse_ae_csv(make_csv([provider_row()], header=header))


def test_reordered_header_is_rejected(make_csv):
    header = list(EXPECTED_HEADER)
    header[4], header[5] = header[5], header[4]
    with pytest.raises(ParseError, match="different order"):
        parse_ae_csv(make_csv([provider_row()], header=header))


def test_row_with_wrong_field_count_is_rejected(make_csv):
    with pytest.raises(ParseError, match="Line 3 has 21 fields"):
        parse_ae_csv(make_csv([provider_row(), provider_row()[:-1]]))


def test_empty_file_is_rejected():
    with pytest.raises(ParseError, match="empty"):
        parse_ae_csv(b"")


def test_header_only_file_is_rejected(make_csv):
    with pytest.raises(ParseError, match="no provider rows"):
        parse_ae_csv(make_csv([total_row()]))


@pytest.mark.parametrize(
    "label, expected",
    [
        ("MSitAE-OCTOBER-2026", "2026-10"),
        ("MSitAE-NOVEMBER-2024", "2024-11"),
        ("msitae-may-2025 ", "2025-05"),
    ],
)
def test_period_label_to_month(label, expected):
    assert period_label_to_month(label) == expected


@pytest.mark.parametrize("label", ["OCTOBER-2026", "MSitAE-OCTOBRE-2026", "MSitAE-10-2026"])
def test_bad_period_label_is_rejected(label):
    with pytest.raises(ParseError):
        period_label_to_month(label)


def test_check_period_accepts_matching_file(make_csv):
    check_period(parse_ae_csv(make_csv([provider_row(), total_row()])), "2026-10")


def test_check_period_catches_wrong_file_in_manifest(make_csv):
    parsed = parse_ae_csv(make_csv([provider_row(period_label="MSitAE-SEPTEMBER-2026")]))
    with pytest.raises(ParseError, match="is for 2026-09, but the manifest says"):
        check_period(parsed, "2026-10")

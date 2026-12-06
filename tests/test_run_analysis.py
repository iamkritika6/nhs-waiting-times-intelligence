from decimal import Decimal

from scripts.run_analysis import format_value, to_markdown


def test_format_value():
    assert format_value(2500999) == "2,500,999"
    assert format_value(Decimal("74.0")) == "74.0"  # keeps the trailing zero from round()
    assert format_value(None) == ""
    assert format_value("RXF") == "RXF"
    assert format_value(True) == "true"


def test_markdown_table_aligns_numbers_right_and_text_left():
    table = to_markdown(
        ["region", "attendances", "pct"],
        [("London", 1000, Decimal("75.2")), ("ENGLAND", 25000, Decimal("74.0"))],
    )
    lines = table.splitlines()
    assert lines[0] == "| region | attendances | pct |"
    assert lines[1] == "|---|---:|---:|"
    assert lines[2] == "| London | 1,000 | 75.2 |"
    assert lines[3] == "| ENGLAND | 25,000 | 74.0 |"


def test_column_with_nulls_and_numbers_is_still_numeric():
    table = to_markdown(["n"], [(1,), (None,)])
    assert table.splitlines()[1] == "|---:|"


def test_empty_result_has_header_only():
    assert to_markdown(["a", "b"], []) == "| a | b |\n|---|---|"

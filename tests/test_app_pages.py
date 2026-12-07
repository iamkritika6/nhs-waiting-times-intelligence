"""Run the real Streamlit app headless with Streamlit's AppTest (no browser, no database).

- Smoke test: every page runs without an exception.
- Every page shows the urgent-help signpost, the disclaimer, the OGL attribution and the
  non-affiliation statement.
- Figures on screen match analysis/results/.
- A few widget paths that could break: single month, a provider without Type 1, show all.
"""

import re
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.text import APP_TITLE, ATTRIBUTION, DISCLAIMER, NOT_AFFILIATED, RANKING_CAVEAT, URGENT_HELP

ROOT = Path(__file__).resolve().parent.parent
ENTRY = str(ROOT / "app" / "streamlit_app.py")
RESULTS = ROOT / "analysis" / "results"

PAGES = {
    "views/overview.py": APP_TITLE,
    "views/england_trend.py": "England trend",
    "views/regional.py": "Regional comparison",
    "views/provider.py": "Provider explorer",
    "views/about.py": "About the data",
}


def run_page(page: str) -> AppTest:
    at = AppTest.from_file(ENTRY, default_timeout=60)
    at.run()
    if page != "views/overview.py":
        at.switch_page(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def all_text(elements) -> str:
    return "\n".join(str(e.value) for e in elements)


@pytest.fixture(scope="module", params=sorted(PAGES))
def page(request):
    return request.param, run_page(request.param)


def test_page_runs_and_has_its_title(page):
    path, at = page
    assert [t.value for t in at.title] == [PAGES[path]]


def test_page_shows_disclaimer_attribution_and_non_affiliation(page):
    _, at = page
    sidebar = all_text([*at.sidebar.info, *at.sidebar.caption])
    assert DISCLAIMER in sidebar
    assert NOT_AFFILIATED in sidebar
    footer = all_text(at.main.caption)
    for text in (DISCLAIMER, ATTRIBUTION, NOT_AFFILIATED):
        assert text in footer


def test_page_shows_urgent_help_signpost_in_sidebar_and_footer(page):
    """Shown as a warning box (not small print): first thing in the sidebar, and in the footer."""
    _, at = page
    assert at.sidebar.warning[0].value == URGENT_HELP
    assert at.main.warning[-1].value == URGENT_HELP


def test_urgent_help_wording():
    assert "NHS 111 online or call 111" in URGENT_HELP
    assert "call 999" in URGENT_HELP
    assert "does not show current waiting times" in URGENT_HELP


def test_each_provider_ranking_has_the_caveat_underneath():
    at = run_page("views/provider.py")
    captions = [c.value for c in at.main.caption]
    assert captions.count(RANKING_CAVEAT) == 2  # one under each ranking table


def test_app_wording_is_factual():
    """No judgemental or advice-like words in any text the app shows."""
    banned = re.compile(r"\b(worst|best|avoid|bad|poor|failing)\b", re.IGNORECASE)
    for path in (ROOT / "app").rglob("*.py"):
        strings = re.findall(r'"([^"\n]*)"', path.read_text(encoding="utf-8"))
        hits = [text for text in strings if banned.search(text)]
        assert not hits, f"{path.name}: {hits}"


def test_about_page_states_non_affiliation_prominently():
    at = run_page("views/about.py")
    assert NOT_AFFILIATED in [i.value for i in at.main.info]


def _metric(at: AppTest, label_start: str) -> str:
    matches = [mt for mt in at.metric if mt.label.startswith(label_start)]
    assert len(matches) == 1, label_start
    return matches[0].value


def test_overview_headline_figures_match_q2():
    q2 = pd.read_csv(RESULTS / "q2_england_monthly_trend.csv").iloc[-1]
    at = run_page("views/overview.py")
    assert at.subheader[0].value == pd.Timestamp(q2["month"]).strftime("%b %Y")
    assert _metric(at, "4-hour, all A&E types") == f"{q2['pct_within_4h_all_types']:.1f}%"
    assert _metric(at, "4-hour, Type 1") == f"{q2['pct_within_4h_type1']:.1f}%"
    assert _metric(at, "Attendances") == f"{q2['attendances']:,}"
    assert _metric(at, "12+ hour waits") == f"{q2['waits_12h_plus_from_decision_to_admit']:,}"


def test_overview_latest_12_months_matches_q3_england_row():
    england = pd.read_csv(RESULTS / "q3_regional_differences_last_12_months.csv").iloc[-1]
    at = run_page("views/overview.py")
    assert _metric(at, "4-hour, latest 12 months") == f"{england['pct_within_4h_all_types']:.1f}%"


def test_regional_tables_match_q3_and_q5():
    at = run_page("views/regional.py")
    q3 = pd.read_csv(RESULTS / "q3_regional_differences_last_12_months.csv")
    q5 = pd.read_csv(RESULTS / "q5_year_on_year_by_region.csv")
    pd.testing.assert_frame_equal(at.dataframe[0].value.reset_index(drop=True), q3, check_dtype=False)
    pd.testing.assert_frame_equal(at.dataframe[1].value.reset_index(drop=True), q5, check_dtype=False)


def test_provider_rankings_match_q1_and_q4():
    at = run_page("views/provider.py")
    q1 = pd.read_csv(RESULTS / "q1_type1_providers_missing_4h_standard.csv")
    q4 = pd.read_csv(RESULTS / "q4_providers_12h_waits_last_12_months.csv")
    q1_app = at.dataframe[-2].value.rename(columns={"pct_within_4h_all_months": "pct_within_4h_24_months"})
    pd.testing.assert_frame_equal(q1_app.reset_index(drop=True), q1, check_dtype=False)
    pd.testing.assert_frame_equal(at.dataframe[-1].value.reset_index(drop=True), q4, check_dtype=False)


def test_regional_single_month():
    at = run_page("views/regional.py")
    at.radio[0].set_value("Single month").run()
    assert not at.exception
    assert at.subheader[2].value.startswith("All figures, October 2026")


def test_provider_without_type1_and_outside_latest_12_months():
    """A5D4Q reported Mar-Sep 2025 only and has no Type 1 department."""
    at = run_page("views/provider.py")
    at.toggle[0].set_value(False).run()
    at.selectbox[1].select("A5D4Q").run()
    assert not at.exception
    assert any("did not report in the latest 12 months" in i.value for i in at.info)


def test_provider_show_all_ranking():
    at = run_page("views/provider.py")
    at.toggle[1].set_value(True).run()
    assert not at.exception
    assert len(at.dataframe[-2].value) > 10

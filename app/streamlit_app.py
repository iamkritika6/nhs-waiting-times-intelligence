"""NHS A&E waiting times in England: Streamlit app.

Run from the project folder:

    streamlit run app/streamlit_app.py

Reads the Parquet snapshot in data/marts/ (no database needed).
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))  # so the pages can import app.metrics, app.data, app.charts

from app.data import load_marts  # noqa: E402

DISCLAIMER = (
    "These are published NHS performance statistics, not medical advice. Do not use them to "
    "decide where to get care. If you need help, contact NHS 111; in an emergency call 999."
)
ATTRIBUTION = (
    "Source: NHS England, A&E Attendances and Emergency Admissions. Contains public sector "
    "information licensed under the Open Government Licence v3.0."
)

st.set_page_config(
    page_title="NHS A&E waiting times in England", page_icon=":material/monitoring:", layout="wide"
)

VIEWS = Path(__file__).resolve().parent / "views"
pages = [
    st.Page(VIEWS / "overview.py", title="Overview", icon=":material/home:", default=True),
    st.Page(VIEWS / "england_trend.py", title="England trend", icon=":material/show_chart:"),
    st.Page(VIEWS / "regional.py", title="Regional comparison", icon=":material/map:"),
    st.Page(VIEWS / "provider.py", title="Provider explorer", icon=":material/local_hospital:"),
    st.Page(VIEWS / "about.py", title="About the data", icon=":material/info:"),
]
page = st.navigation(pages)

marts = load_marts()
with st.sidebar:
    st.caption(
        f"Data: {marts.dates['month_label'].iloc[0]} to {marts.dates['month_label'].iloc[-1]}  \n"
        f"Snapshot exported {marts.info['exported_at_utc'][:10]}"
    )
    st.info(DISCLAIMER, icon=":material/health_and_safety:")

page.run()

st.divider()
st.caption(f"{DISCLAIMER}  \n{ATTRIBUTION}")

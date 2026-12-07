import streamlit as st

from app.data import load_marts
from app.text import NOT_AFFILIATED

m = load_marts()
info = m.info

st.title("About the data")
st.info(NOT_AFFILIATED, icon=":material/info:")

st.subheader("Source and licence")
st.markdown(
    "All figures come from NHS England's monthly "
    "[A&E Attendances and Emergency Admissions](https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/) "  # noqa: E501
    "statistics, provider-level files.  \n"
    "Contains public sector information licensed under the "
    "[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)."
)
st.markdown(
    f"- **Months covered:** {m.dates['month_label'].iloc[0]} to {m.dates['month_label'].iloc[-1]} "
    f"({len(m.dates)} months)\n"
    f"- **Rows:** {info['row_counts']['fact_ae_monthly']:,} provider-months, "
    f"{info['row_counts']['dim_provider']:,} providers, {info['row_counts']['dim_region']} regions\n"
    f"- **Snapshot exported:** {info['exported_at_utc'][:10]}"
)

st.divider()
st.subheader("How the figures are calculated")
st.markdown(
    """
- **% within 4 hours** = (attendances − attendances over 4 hours) ÷ attendances. "Over 4 hours" is the
  total time in A&E, from arrival to admission, transfer or discharge.
- **All percentages come from summed counts**, never by averaging percentages, so a large provider
  counts more than a small one. Figures are rounded to one decimal place.
- **All A&E types** includes Type 1, Type 2 and other departments (urgent treatment centres, minor
  injury units), and booked appointments, as in NHS England's headline figure.
- **Type 1** departments are consultant-led, 24-hour emergency departments. Type 1 figures include
  booked Type 1 appointments.
- **12+ hour waits** are counted from the *decision to admit* to admission, not from arrival.
- **Provider meeting the standard**: a provider with Type 1 attendances that month, with at least 95%
  of all its attendances (all types) within 4 hours. This is NHS England's trust-level measure.
"""
)

st.divider()
st.subheader("Targets shown")
targets = m.targets.sort_values("pct_within_4h", ascending=False)
st.dataframe(
    targets[["target_label", "pct_within_4h", "applies_to_period", "scope", "source_url"]],
    hide_index=True,
    column_config={
        "target_label": "Target",
        "pct_within_4h": st.column_config.NumberColumn("% within 4 hours", format="%.0f"),
        "applies_to_period": "Applies to",
        "scope": "Scope",
        "source_url": st.column_config.LinkColumn("Source", display_text="NHS England"),
    },
)
st.caption(
    "Charts show the 95% standard. The 78% interim target is marked on the England trend for March 2026, "
    "the only month it applied to. The 82% and 85% targets fall after the data ends, so they are not drawn."
)

st.divider()
st.subheader("Limitations")
st.markdown(
    """
- **Monthly totals per provider, not patient records.** The data can show differences between
  providers and regions but cannot explain why they happen.
- **Providers are not like-for-like.** Urgent treatment centres see less complex patients than major
  emergency departments, so their percentages are usually higher.
- **Provider changes are not merged.** Some providers changed name or stopped reporting part way
  through; their codes are kept separate, so their trends may break.
- **Ranking thresholds are this project's choices**: the Type 1 ranking includes only providers with
  Type 1 activity in every month, and the 12-hour ranking leaves out providers with fewer than 10,000
  admissions via A&E.
- **Figures are as published** when the data was loaded. NHS England may revise past months; later
  revisions appear here only after the next load and export.
- **A&E only.** Referral to Treatment (RTT) waiting lists are not included.
"""
)

st.divider()
st.subheader("How this app was built")
st.markdown(
    "Python loads each monthly file into PostgreSQL (checked with SHA-256 so revised files replace old "
    "ones without duplicates). dbt builds a star schema and tests it, including a reconciliation to "
    "NHS England's national totals for every month. This app reads a Parquet snapshot of those tables, "
    "and its figures match the saved results of the project's SQL analysis."
)

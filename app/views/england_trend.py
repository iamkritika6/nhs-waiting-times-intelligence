import pandas as pd
import streamlit as st

from app import charts, metrics
from app.data import load_marts, target_pct

m = load_marts()
standard = target_pct(m.targets, "standard_95")
interim = m.targets.set_index("target_code").loc["interim_2025_26"]

st.title("England trend")
st.markdown(
    "Monthly A&E activity and four-hour performance for England. Percentages are calculated "
    "from the month's summed counts, so large and small providers count in proportion to their size."
)

trend = metrics.england_monthly(m.fact)

st.subheader("Share of patients seen within 4 hours")
long = pd.concat(
    [
        pd.DataFrame(
            {
                "month_start_date": trend["month_start_date"],
                "series": "All A&E types",
                "pct": trend["pct_within_4h_all_types"],
            }
        ),
        pd.DataFrame(
            {
                "month_start_date": trend["month_start_date"],
                "series": "Type 1 (major A&E)",
                "pct": trend["pct_within_4h_type1"],
            }
        ),
    ],
    ignore_index=True,
)
interim_marker = None
if trend["month_start_date"].eq(interim["applies_to_month"]).any():
    interim_marker = (
        interim["applies_to_month"],
        float(interim["pct_within_4h"]),
        f"{interim['pct_within_4h']:.0f}% interim target ({interim['applies_to_period']} only)",
    )
st.altair_chart(charts.pct_trend(long, standard, interim=interim_marker), width="stretch")
st.caption(
    f"Dashed line: the {standard:.0f}% four-hour operational standard. "
    + (
        f"Diamond: the {interim['pct_within_4h']:.0f}% interim target, which applied to "
        f"{interim['applies_to_period']} only. "
        if interim_marker
        else ""
    )
    + "Type 1 departments are consultant-led, 24-hour emergency departments; "
    "'all types' also includes single-specialty units and urgent treatment centres."
)

st.divider()
c1, c2 = st.columns(2)
with c1:
    st.subheader("Attendances")
    st.altair_chart(charts.monthly_bars(trend, "attendances", "Attendances"), width="stretch")
with c2:
    st.subheader("12+ hour waits to be admitted")
    st.altair_chart(charts.monthly_bars(trend, "waits_12h_plus_from_dta", "12+ hour waits"), width="stretch")
st.caption(
    "A 12+ hour wait here is counted from the decision to admit a patient to their admission, "
    "not from arrival at A&E."
)

st.divider()
st.subheader("Data table")
table = trend.assign(month=trend["month_start_date"].dt.strftime("%b %Y")).drop(columns="month_start_date")
table = table[
    [
        "month",
        "attendances",
        "pct_within_4h_all_types",
        "pct_within_4h_type1",
        "waits_12h_plus_from_dta",
        "emergency_admissions",
    ]
]
st.dataframe(
    table,
    hide_index=True,
    column_config={
        "month": "Month",
        "attendances": st.column_config.NumberColumn("Attendances", format="localized"),
        "pct_within_4h_all_types": st.column_config.NumberColumn("% within 4h, all types", format="%.1f"),
        "pct_within_4h_type1": st.column_config.NumberColumn("% within 4h, Type 1", format="%.1f"),
        "waits_12h_plus_from_dta": st.column_config.NumberColumn(
            "12+ hour waits from DTA", format="localized"
        ),
        "emergency_admissions": st.column_config.NumberColumn("Emergency admissions", format="localized"),
    },
)
st.download_button(
    "Download as CSV",
    table.to_csv(index=False).encode("utf-8"),
    file_name="england_monthly_trend.csv",
    mime="text/csv",
    icon=":material/download:",
)

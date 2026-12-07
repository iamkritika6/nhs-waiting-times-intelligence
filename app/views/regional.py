import streamlit as st

from app import charts, metrics
from app.data import (
    complete_rolling_years,
    latest_12_months,
    load_marts,
    months_in_rolling_year,
    previous_12_months,
    target_pct,
)

m = load_marts()
standard = target_pct(m.targets, "standard_95")

st.title("Regional comparison")
st.markdown(
    "How the seven NHS England regions compare. Pick a 12-month period or a single month; "
    "England is shown as a grey bar."
)

years = complete_rolling_years(m.dates)
month_options = m.dates.sort_values("month_start_date", ascending=False)
c1, c2 = st.columns([1, 2])
with c1:
    kind = st.radio("Period", ["12 months", "Single month"], horizontal=True)
with c2:
    if kind == "12 months":
        period = st.selectbox(
            "12-month period",
            years,
            format_func=lambda y: f"{y} (latest)" if y == years[0] else y,
        )
        months = months_in_rolling_year(m.dates, period)
        period_label = period
    else:
        month = st.selectbox(
            "Month",
            month_options["month_start_date"].tolist(),
            format_func=lambda d: d.strftime("%B %Y"),
        )
        months = [month]
        period_label = month.strftime("%B %Y")

summary = metrics.regional_summary(m.fact, m.regions, months)
regions_only, england = summary.iloc[:-1], summary.iloc[-1]
chart_rows = summary.replace({"region": {"ENGLAND": "England"}})  # England drawn as a grey bar

st.divider()
c1, c2 = st.columns(2)
with c1:
    st.subheader("Within 4 hours, all A&E types")
    st.altair_chart(
        charts.ranked_bars(
            chart_rows, "region", "pct_within_4h_all_types", "% within 4 hours", highlight="England"
        ),
        width="stretch",
    )
    st.caption(
        f"England: {england['pct_within_4h_all_types']:.1f}% ({period_label}). "
        f"No region reached the {standard:.0f}% standard."
        if regions_only["pct_within_4h_all_types"].max() < standard
        else f"England: {england['pct_within_4h_all_types']:.1f}% ({period_label})."
    )
with c2:
    st.subheader("12+ hour waits per 100 admissions")
    st.altair_chart(
        charts.ranked_bars(
            chart_rows,
            "region",
            "waits_12h_plus_per_100_admissions_via_ae",
            "12+ hour waits per 100 admissions",
            highlight="England",
        ),
        width="stretch",
    )
    st.caption(
        "Waits of more than 12 hours from decision to admit, per 100 emergency admissions via A&E. "
        "A ratio of two published counts, so regions of different sizes can be compared."
    )

st.divider()
st.subheader(f"All figures, {period_label}")
column_config = {
    "region": "Region",
    "attendances": st.column_config.NumberColumn("Attendances", format="localized"),
    "pct_within_4h_all_types": st.column_config.NumberColumn("% 4h, all types", format="%.1f"),
    "pct_within_4h_type1": st.column_config.NumberColumn("% 4h, Type 1", format="%.1f"),
    "waits_12h_plus_from_dta": st.column_config.NumberColumn(
        "12+ hour waits", format="localized", help="Waits of more than 12 hours from decision to admit."
    ),
    "waits_12h_plus_per_100_admissions_via_ae": st.column_config.NumberColumn(
        "Per 100 admissions", format="%.1f", help="12+ hour waits per 100 emergency admissions via A&E."
    ),
}
st.dataframe(summary, hide_index=True, column_config=column_config)
st.download_button(
    "Download as CSV",
    summary.to_csv(index=False).encode("utf-8"),
    file_name="regional_comparison.csv",
    mime="text/csv",
    icon=":material/download:",
)

prev12 = previous_12_months(m.dates)
if prev12:
    last12 = latest_12_months(m.dates)
    st.divider()
    st.subheader(f"Change between the two 12-month periods ({years[1]} to {years[0]})")
    yoy = metrics.year_on_year(m.fact, m.regions, prev12, last12)
    st.dataframe(
        yoy,
        hide_index=True,
        column_config={
            "region": "Region",
            "attendances_year1": st.column_config.NumberColumn("Attendances, year 1", format="localized"),
            "attendances_year2": st.column_config.NumberColumn("Attendances, year 2", format="localized"),
            "attendance_growth_pct": st.column_config.NumberColumn("Growth %", format="%+.1f"),
            "pct_within_4h_year1": st.column_config.NumberColumn("% 4h, year 1", format="%.1f"),
            "pct_within_4h_year2": st.column_config.NumberColumn("% 4h, year 2", format="%.1f"),
            "change_pp": st.column_config.NumberColumn("Change (pp)", format="%+.1f"),
        },
    )
    st.caption(
        f"Year 1 = {years[1]}; year 2 = {years[0]}. "
        "Change is in percentage points (pp), worked out from unrounded values, so it can differ by 0.1 "
        "from subtracting the two rounded percentages. Sorted by the largest improvement."
    )

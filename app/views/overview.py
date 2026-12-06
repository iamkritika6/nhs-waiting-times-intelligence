import pandas as pd
import streamlit as st

from app import charts, metrics
from app.data import (
    latest_12_months,
    latest_month,
    load_marts,
    month_label,
    previous_12_months,
    same_month_last_year,
    target_pct,
)
from app.text import APP_SUBTITLE, APP_TITLE

m = load_marts()
fact, dates = m.fact, m.dates
standard = target_pct(m.targets, "standard_95")

latest = latest_month(dates)
year_ago = same_month_last_year(latest)
latest_lbl, year_ago_lbl = month_label(dates, latest), month_label(dates, year_ago)

st.title(APP_TITLE)
st.markdown(f"**{APP_SUBTITLE}**")
st.markdown(
    f"How long people waited in A&E in England, {dates['month_label'].iloc[0]} to {latest_lbl}, "
    f"against the {standard:.0f}% four-hour standard. Every figure is calculated from NHS England's "
    "published monthly counts."
)

# ---- latest month vs the same month a year earlier ----
monthly = metrics.england_monthly(fact).set_index("month_start_date")
now, before = monthly.loc[latest], monthly.loc[year_ago]
sums = (
    metrics.add_type1_columns(fact)
    .groupby("month_start_date")[["attendances_all", "over4h_all", "att_type1_all", "over4h_type1_all"]]
    .sum()
)
s_now, s_before = sums.loc[latest], sums.loc[year_ago]

pp_all = metrics.change_pp(
    s_before["attendances_all"], s_before["over4h_all"], s_now["attendances_all"], s_now["over4h_all"]
)
pp_type1 = metrics.change_pp(
    s_before["att_type1_all"], s_before["over4h_type1_all"], s_now["att_type1_all"], s_now["over4h_type1_all"]
)

st.subheader(latest_lbl)
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "4-hour, all A&E types",
    f"{now['pct_within_4h_all_types']:.1f}%",
    delta=f"{pp_all:+.1f} pp vs {year_ago_lbl}",
    help="Attendances within 4 hours of arrival ÷ all attendances, including booked appointments.",
    border=True,
)
c2.metric(
    "4-hour, Type 1 (major A&E)",
    f"{now['pct_within_4h_type1']:.1f}%",
    delta=f"{pp_type1:+.1f} pp vs {year_ago_lbl}",
    help=(
        "Type 1 departments are consultant-led, 24-hour emergency departments. "
        "Includes booked Type 1 appointments."
    ),
    border=True,
)
growth = metrics.pct(int(now["attendances"]) - int(before["attendances"]), int(before["attendances"]))
c3.metric(
    "Attendances",
    f"{int(now['attendances']):,}",
    delta=f"{growth:+.1f}% vs {year_ago_lbl}",
    delta_color="off",
    border=True,
)
waits_change = int(now["waits_12h_plus_from_dta"]) - int(before["waits_12h_plus_from_dta"])
c4.metric(
    "12+ hour waits after decision to admit",
    f"{int(now['waits_12h_plus_from_dta']):,}",
    delta=f"{waits_change:+,} vs {year_ago_lbl}",
    delta_color="inverse",
    help="Patients who waited more than 12 hours from the decision to admit them to actually being admitted.",
    border=True,
)

# ---- context: the latest 12 months and the trust-level standard ----
last12 = latest_12_months(dates)
regional = metrics.regional_summary(fact, m.regions, last12)
england_12 = regional.iloc[-1]
by_month = metrics.providers_meeting_standard_by_month(fact).set_index("month_start_date")
meeting_now = by_month.loc[latest]

c1, c2, c3 = st.columns(3)
c1.metric(
    f"Within 4 hours, latest 12 months ({dates.loc[dates['is_latest_12_months'], 'rolling_year'].iloc[0]})",
    f"{england_12['pct_within_4h_all_types']:.1f}%",
    help="All A&E types, from the 12 months' summed counts.",
    border=True,
)
c2.metric(
    f"Gap to the {standard:.0f}% standard, {latest_lbl}",
    f"{standard - now['pct_within_4h_all_types']:.1f} pp",
    border=True,
)
c3.metric(
    f"Providers with Type 1 A&E meeting {standard:.0f}%, {latest_lbl}",
    f"{int(meeting_now['providers_meeting_95'])} of {int(meeting_now['providers_with_type1'])}",
    help="Providers that reported Type 1 attendances that month, judged on all their A&E types (NHS England's trust-level measure).",  # noqa: E501
    border=True,
)

# ---- trend ----
st.subheader("Four-hour performance by month")
trend = metrics.england_monthly(fact)
long = pd.DataFrame(
    {
        "month_start_date": trend["month_start_date"],
        "series": "All A&E types",
        "pct": trend["pct_within_4h_all_types"],
    }
)
st.altair_chart(charts.pct_trend(long, standard, height=280), width="stretch")
st.caption(
    "Hover over a point for the exact figure. The England trend page adds Type 1 and the interim target."
)

# ---- what the data shows (all sentences built from the numbers above) ----
st.subheader("What the data shows")
regions_only = regional.iloc[:-1]
worst, best = regions_only.iloc[0], regions_only.iloc[-1]
months_any_met = by_month[by_month["providers_meeting_95"] > 0]
prev12 = previous_12_months(dates)
points = [
    f"England did not reach the {standard:.0f}% standard in any month: the best month was "
    f"{trend.loc[trend['pct_within_4h_all_types'].idxmax(), 'month_start_date']:%B %Y} at "
    f"{trend['pct_within_4h_all_types'].max():.1f}%.",
    f"Over the latest 12 months, {best['region']} had the highest share seen within 4 hours "
    f"({best['pct_within_4h_all_types']:.1f}%) and {worst['region']} the lowest "
    f"({worst['pct_within_4h_all_types']:.1f}%).",
    f"Providers with a Type 1 department met {standard:.0f}% in only "
    f"{int(months_any_met['providers_meeting_95'].sum())} "
    f"provider-months out of {int(by_month['providers_with_type1'].sum()):,}.",
]
if prev12:
    yoy = metrics.year_on_year(fact, m.regions, prev12, last12)
    eng = yoy.iloc[-1]
    points.append(
        f"Compared with the 12 months before, England's attendances grew {eng['attendance_growth_pct']:.1f}% "
        f"and four-hour performance changed by {eng['change_pp']:+.1f} percentage points "
        f"({eng['pct_within_4h_year1']:.1f}% to {eng['pct_within_4h_year2']:.1f}%)."
    )
st.markdown("\n".join(f"- {p}" for p in points))

st.subheader("Explore")
c1, c2, c3, c4 = st.columns(4)
c1.page_link("views/england_trend.py", label="England trend", icon=":material/show_chart:")
c2.page_link("views/regional.py", label="Regional comparison", icon=":material/map:")
c3.page_link("views/provider.py", label="Provider explorer", icon=":material/local_hospital:")
c4.page_link("views/about.py", label="About the data", icon=":material/info:")

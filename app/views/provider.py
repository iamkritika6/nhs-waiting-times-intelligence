import pandas as pd
import streamlit as st

from app import charts, metrics
from app.data import latest_12_months, load_marts, target_pct
from app.text import RANKING_CAVEAT

m = load_marts()
standard = target_pct(m.targets, "standard_95")
last12 = latest_12_months(m.dates)
period = m.dates.loc[m.dates["is_latest_12_months"], "rolling_year"].iloc[0]

st.title("Provider explorer")
st.markdown(
    "Look up one A&E provider (an NHS trust or independent provider) and see how its four-hour "
    "performance compares with England. Rankings of the providers with the longest waits are further down."
)
st.warning(
    "Providers are not like-for-like. Urgent treatment centres and minor injury units see less "
    "complex patients and usually report higher percentages than major (Type 1) emergency departments.",
    icon=":material/compare_arrows:",
)

providers = m.providers.merge(m.regions[["region_key", "region_short_name"]], on="region_key")
providers = providers.sort_values("provider_name", ignore_index=True)

c1, c2 = st.columns([1, 2])
with c1:
    region = st.selectbox("Region", ["All regions", *sorted(providers["region_short_name"].unique())])
    type1_only = st.toggle("Only providers with a Type 1 department", value=True)
choices = providers
if region != "All regions":
    choices = choices[choices["region_short_name"] == region]
if type1_only:
    choices = choices[choices["reported_type1_attendances"]]
with c2:
    if choices.empty:
        st.info("No providers match these filters.")
        st.stop()
    labels = dict(
        zip(
            choices["provider_code"],
            choices["provider_name"] + " (" + choices["provider_code"] + ")",
            strict=True,
        )
    )
    code = st.selectbox(f"Provider ({len(choices)} to choose from)", list(labels), format_func=labels.get)

info = providers.set_index("provider_code").loc[code]
first, last = info["first_month"], info["last_month"]
facts = [
    f"**Region:** {info['region_short_name']}",
    f"**Months reported:** {int(info['months_reported'])} ({first:%b %Y} to {last:%b %Y})",
    f"**Type 1 department:** {'yes' if info['reported_type1_attendances'] else 'no'}",
]
st.markdown("  \n".join(facts))
if info["name_changed"]:
    st.caption("This provider's name changed during the period; the latest name is shown.")

# ---- latest 12 months: provider vs England ----
summary = metrics.provider_period_summary(m.fact, code, last12)
england = metrics.regional_summary(m.fact, m.regions, last12).iloc[-1]
st.divider()
st.subheader(f"Latest 12 months ({period})")
if summary["months_reported"] == 0:
    st.info(
        "This provider did not report in the latest 12 months; the monthly chart below shows its history."
    )
else:
    if summary["months_reported"] < len(last12):
        st.caption(f"Reported in {summary['months_reported']} of the {len(last12)} months.")

    def vs_england(value, england_value):
        if value is None or england_value is None:
            return None
        return f"{value - england_value:+.1f} pp vs England"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Attendances", f"{summary['attendances']:,}", border=True)
    c2.metric(
        "Within 4 hours, all types",
        f"{summary['pct_within_4h_all_types']:.1f}%"
        if summary["pct_within_4h_all_types"] is not None
        else "n/a",
        delta=vs_england(summary["pct_within_4h_all_types"], england["pct_within_4h_all_types"]),
        border=True,
    )
    c3.metric(
        "Within 4 hours, Type 1",
        f"{summary['pct_within_4h_type1']:.1f}%" if summary["pct_within_4h_type1"] is not None else "n/a",
        delta=vs_england(summary["pct_within_4h_type1"], england["pct_within_4h_type1"]),
        border=True,
    )
    rate = summary["waits_12h_plus_per_100_admissions_via_ae"]
    c4.metric(
        "12+ hour wait rate",
        f"{rate:.1f}" if rate is not None else "n/a",
        delta=(
            f"{rate - england['waits_12h_plus_per_100_admissions_via_ae']:+.1f} vs England"
            if rate is not None
            else None
        ),
        delta_color="inverse",
        help="Waits of more than 12 hours from decision to admit, per 100 emergency admissions via A&E.",
        border=True,
    )
    st.caption("Differences from England are in percentage points, from the rounded figures shown.")

# ---- monthly chart ----
st.divider()
st.subheader("Four-hour performance by month")
monthly = metrics.provider_monthly(m.fact, code)
eng_monthly = metrics.england_monthly(m.fact)
series = [
    pd.DataFrame(
        {
            "month_start_date": monthly["month_start_date"],
            "series": "All A&E types",
            "pct": monthly["pct_within_4h_all_types"],
        }
    )
]
if monthly["pct_within_4h_type1"].notna().any():
    series.append(
        pd.DataFrame(
            {
                "month_start_date": monthly["month_start_date"],
                "series": "Type 1 (major A&E)",
                "pct": monthly["pct_within_4h_type1"],
            }
        )
    )
series.append(
    pd.DataFrame(
        {
            "month_start_date": eng_monthly["month_start_date"],
            "series": "England, all types",
            "pct": eng_monthly["pct_within_4h_all_types"],
        }
    )
)
st.altair_chart(charts.pct_trend(pd.concat(series, ignore_index=True), standard), width="stretch")

with st.expander("Monthly figures for this provider"):
    table = monthly.assign(month=monthly["month_start_date"].dt.strftime("%b %Y")).drop(
        columns="month_start_date"
    )
    st.dataframe(
        table[["month", *[c for c in table.columns if c != "month"]]],
        hide_index=True,
        column_config={
            "month": "Month",
            "attendances": st.column_config.NumberColumn("Attendances", format="localized"),
            "pct_within_4h_all_types": st.column_config.NumberColumn("% within 4h, all types", format="%.1f"),
            "pct_within_4h_type1": st.column_config.NumberColumn("% within 4h, Type 1", format="%.1f"),
            "waits_12h_plus_from_dta": st.column_config.NumberColumn(
                "12+ hour waits from DTA", format="localized"
            ),
            "admissions_via_ae": st.column_config.NumberColumn(
                "Emergency admissions via A&E", format="localized"
            ),
        },
    )

# ---- rankings ----
st.divider()
n_months = m.dates["month_start_date"].nunique()
st.subheader(f"Providers with Type 1 A&E furthest from the {standard:.0f}% standard")
st.caption(
    f"Only providers that reported Type 1 attendances in all {n_months} months, judged on all their "
    f"A&E types each month. Sorted by the number of months below {standard:.0f}%, then by the "
    f"{n_months}-month percentage."
)
show_all = st.toggle("Show all providers, not just the first 10")
q1 = metrics.type1_providers_missing_standard(m.fact, m.providers, m.regions, top=None if show_all else 10)
st.dataframe(
    q1,
    hide_index=True,
    column_config={
        "provider_code": st.column_config.TextColumn("Code", width="small"),
        "provider_name": st.column_config.TextColumn("Provider", width="medium"),
        "region": st.column_config.TextColumn("Region", width="small"),
        "months_with_type1": st.column_config.NumberColumn("Months", help="Months with Type 1 attendances"),
        "months_meeting_95": f"Months ≥ {standard:.0f}%",
        "months_missed": f"Months < {standard:.0f}%",
        "pct_within_4h_all_months": st.column_config.NumberColumn(f"% 4h, {n_months} months", format="%.1f"),
    },
)
st.caption(RANKING_CAVEAT)

st.divider()
st.subheader(f"Highest rates of 12+ hour waits, latest 12 months ({period})")
st.caption(
    "12+ hour waits from decision to admit per 100 emergency admissions via A&E. Providers with fewer "
    f"than {metrics.MIN_ADMISSIONS_FOR_12H_RANKING:,} admissions via A&E in the period are left out, so "
    "very small numbers cannot lead the list."
)
q4 = metrics.providers_12h_waits(m.fact, m.providers, m.regions, last12)
st.dataframe(
    q4,
    hide_index=True,
    column_config={
        "provider_code": st.column_config.TextColumn("Code", width="small"),
        "provider_name": st.column_config.TextColumn("Provider", width="medium"),
        "region": st.column_config.TextColumn("Region", width="small"),
        "admissions_via_ae": st.column_config.NumberColumn("Admissions via A&E", format="localized"),
        "waits_12h_plus": st.column_config.NumberColumn("12+ hour waits", format="localized"),
        "waits_12h_plus_per_100_admissions": st.column_config.NumberColumn(
            "Per 100 admissions", format="%.1f", help="12+ hour waits per 100 emergency admissions via A&E."
        ),
    },
)
st.caption(RANKING_CAVEAT)

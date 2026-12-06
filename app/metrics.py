"""Calculations behind the Streamlit app, in plain pandas (no Streamlit here).

Every percentage is calculated from summed counts, never by averaging monthly or
provider percentages, and rounded half away from zero to one decimal place, the
same way PostgreSQL's round() works. That way the app shows exactly the numbers
in analysis/results/, which come from the SQL in analysis/.

Type 1 includes booked Type 1 appointments, as in NHS England's headline figure.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

STANDARD_PCT = 95  # the 4-hour operational standard
MIN_ADMISSIONS_FOR_12H_RANKING = 10_000  # same cut-off as analysis/q4

_ONE_DP = Decimal("0.1")


def _round_1dp(value: Decimal) -> float:
    return float(value.quantize(_ONE_DP, rounding=ROUND_HALF_UP))


def _exact_pct(numerator: int, denominator: int) -> Decimal:
    return Decimal(100 * int(numerator)) / Decimal(int(denominator))


def pct(numerator: int, denominator: int) -> float | None:
    """100 * numerator / denominator, rounded to 1 dp. None when the denominator is 0."""
    if int(denominator) == 0:
        return None
    return _round_1dp(_exact_pct(numerator, denominator))


def pct_within_4h(attendances: int, over_4h: int) -> float | None:
    """% of attendances that were within 4 hours, from counts."""
    return pct(int(attendances) - int(over_4h), attendances)


def change_pp(att_before: int, over_before: int, att_after: int, over_after: int) -> float | None:
    """Change in % within 4 hours, in percentage points, from unrounded values (as in analysis/q5)."""
    if int(att_before) == 0 or int(att_after) == 0:
        return None
    after = _exact_pct(int(att_after) - int(over_after), att_after)
    before = _exact_pct(int(att_before) - int(over_before), att_before)
    return _round_1dp(after - before)


def meets_standard(attendances: int, over_4h: int) -> bool:
    """True when at least 95% were within 4 hours. Whole-number maths, so no float edge cases."""
    attendances, over_4h = int(attendances), int(over_4h)
    return attendances > 0 and 100 * (attendances - over_4h) >= STANDARD_PCT * attendances


def add_type1_columns(fact: pd.DataFrame) -> pd.DataFrame:
    """Type 1 attendances and over-4-hour counts including booked Type 1 appointments."""
    return fact.assign(
        att_type1_all=fact["att_type1"] + fact["att_booked_type1"],
        over4h_type1_all=fact["over4h_type1"] + fact["over4h_booked_type1"],
    )


def _sums(df: pd.DataFrame, by: str | list[str]) -> pd.DataFrame:
    cols = [
        "attendances_all",
        "over4h_all",
        "att_type1_all",
        "over4h_type1_all",
        "dta_wait_12h_plus",
        "emerg_adm_via_ae",
        "emerg_adm_all",
    ]
    return add_type1_columns(df).groupby(by, sort=True)[cols].sum().reset_index()


def england_monthly(fact: pd.DataFrame) -> pd.DataFrame:
    """England by month (analysis/q2)."""
    s = _sums(fact, "month_start_date")
    return pd.DataFrame(
        {
            "month_start_date": s["month_start_date"],
            "attendances": s["attendances_all"].astype(int),
            "pct_within_4h_all_types": [
                pct_within_4h(a, o) for a, o in zip(s["attendances_all"], s["over4h_all"], strict=True)
            ],
            "pct_within_4h_type1": [
                pct_within_4h(a, o) for a, o in zip(s["att_type1_all"], s["over4h_type1_all"], strict=True)
            ],
            "waits_12h_plus_from_dta": s["dta_wait_12h_plus"].astype(int),
            "emergency_admissions": s["emerg_adm_all"].astype(int),
        }
    )


def _filter_months(fact: pd.DataFrame, months: Iterable[pd.Timestamp]) -> pd.DataFrame:
    return fact[fact["month_start_date"].isin(list(months))]


def regional_summary(
    fact: pd.DataFrame, regions: pd.DataFrame, months: Iterable[pd.Timestamp]
) -> pd.DataFrame:
    """Regions over a set of months, lowest % within 4 hours first, then an England row (analysis/q3)."""
    df = _filter_months(fact, months).merge(regions[["region_key", "region_short_name"]], on="region_key")
    by_region = _sums(df, "region_short_name").rename(columns={"region_short_name": "region"})
    england = by_region.drop(columns="region").sum().to_frame().T.assign(region="ENGLAND")

    def summarise(s: pd.DataFrame) -> pd.DataFrame:
        rows = s.to_dict("records")
        return pd.DataFrame(
            {
                "region": [r["region"] for r in rows],
                "attendances": [int(r["attendances_all"]) for r in rows],
                "pct_within_4h_all_types": [
                    pct_within_4h(r["attendances_all"], r["over4h_all"]) for r in rows
                ],
                "pct_within_4h_type1": [
                    pct_within_4h(r["att_type1_all"], r["over4h_type1_all"]) for r in rows
                ],
                "waits_12h_plus_from_dta": [int(r["dta_wait_12h_plus"]) for r in rows],
                "waits_12h_plus_per_100_admissions_via_ae": [
                    pct(r["dta_wait_12h_plus"], r["emerg_adm_via_ae"]) for r in rows
                ],
            }
        )

    regional = summarise(by_region).sort_values(
        ["pct_within_4h_all_types", "region"], kind="stable", ignore_index=True
    )
    return pd.concat([regional, summarise(england)], ignore_index=True)


def year_on_year(
    fact: pd.DataFrame,
    regions: pd.DataFrame,
    year1: Iterable[pd.Timestamp],
    year2: Iterable[pd.Timestamp],
) -> pd.DataFrame:
    """Each region's change between two 12-month periods, biggest improvement first (analysis/q5)."""
    df = fact.merge(regions[["region_key", "region_short_name"]], on="region_key")
    y1 = _filter_months(df, year1).groupby("region_short_name")[["attendances_all", "over4h_all"]].sum()
    y2 = _filter_months(df, year2).groupby("region_short_name")[["attendances_all", "over4h_all"]].sum()
    y1.loc["ENGLAND"] = y1.sum()
    y2.loc["ENGLAND"] = y2.sum()

    rows = []
    for region in y1.index:
        a1, o1 = int(y1.at[region, "attendances_all"]), int(y1.at[region, "over4h_all"])
        a2, o2 = int(y2.at[region, "attendances_all"]), int(y2.at[region, "over4h_all"])
        exact_change = _exact_pct(a2 - o2, a2) - _exact_pct(a1 - o1, a1)
        rows.append(
            {
                "_exact_change": exact_change,
                "region": region,
                "attendances_year1": a1,
                "attendances_year2": a2,
                "attendance_growth_pct": pct(a2 - a1, a1),
                "pct_within_4h_year1": pct_within_4h(a1, o1),
                "pct_within_4h_year2": pct_within_4h(a2, o2),
                "change_pp": change_pp(a1, o1, a2, o2),
            }
        )
    out = pd.DataFrame(rows)
    out["_england"] = out["region"] == "ENGLAND"
    # Sort on the unrounded change, so regions that round to the same value keep their true order.
    out = out.sort_values(["_england", "_exact_change"], ascending=[True, False], kind="stable")
    return out.drop(columns=["_england", "_exact_change"]).reset_index(drop=True)


def type1_months(fact: pd.DataFrame) -> pd.DataFrame:
    """Provider-months with Type 1 attendances (incl. booked), and whether each met 95% on all types."""
    df = fact[fact["att_type1"] + fact["att_booked_type1"] > 0]
    return df.assign(
        meets_95=[meets_standard(a, o) for a, o in zip(df["attendances_all"], df["over4h_all"], strict=True)]
    )


def providers_meeting_standard_by_month(fact: pd.DataFrame) -> pd.DataFrame:
    """Each month: providers with Type 1 activity, and how many met 95% (analysis/q1b)."""
    out = (
        type1_months(fact)
        .groupby("month_start_date")
        .agg(providers_with_type1=("provider_code", "size"), providers_meeting_95=("meets_95", "sum"))
        .reset_index()
    )
    return out.astype({"providers_with_type1": int, "providers_meeting_95": int})


def _provider_labels(providers: pd.DataFrame, regions: pd.DataFrame) -> pd.DataFrame:
    return (
        providers[["provider_code", "provider_name", "region_key"]]
        .merge(regions[["region_key", "region_short_name"]], on="region_key")[
            ["provider_code", "provider_name", "region_short_name"]
        ]
        .rename(columns={"region_short_name": "region"})
    )


def type1_providers_missing_standard(
    fact: pd.DataFrame, providers: pd.DataFrame, regions: pd.DataFrame, top: int | None = 10
) -> pd.DataFrame:
    """Providers with Type 1 activity in every month, most months below 95% first (analysis/q1)."""
    months_in_data = fact["month_start_date"].nunique()
    per = (
        type1_months(fact)
        .groupby("provider_code")
        .agg(
            months_with_type1=("month_start_date", "size"),
            months_meeting_95=("meets_95", "sum"),
            attendances=("attendances_all", "sum"),
            over4h=("over4h_all", "sum"),
        )
        .reset_index()
    )
    per = per[per["months_with_type1"] == months_in_data]
    per = per.assign(
        months_missed=per["months_with_type1"] - per["months_meeting_95"],
        pct_within_4h_all_months=[
            pct_within_4h(a, o) for a, o in zip(per["attendances"], per["over4h"], strict=True)
        ],
    )
    out = per.merge(_provider_labels(providers, regions), on="provider_code")
    out = out.sort_values(
        ["months_missed", "pct_within_4h_all_months", "provider_code"],
        ascending=[False, True, True],
        kind="stable",
    )
    cols = [
        "provider_code",
        "provider_name",
        "region",
        "months_with_type1",
        "months_meeting_95",
        "months_missed",
        "pct_within_4h_all_months",
    ]
    out = out[cols].astype({"months_with_type1": int, "months_meeting_95": int, "months_missed": int})
    return (out.head(top) if top else out).reset_index(drop=True)


def providers_12h_waits(
    fact: pd.DataFrame,
    providers: pd.DataFrame,
    regions: pd.DataFrame,
    months: Iterable[pd.Timestamp],
    min_admissions: int = MIN_ADMISSIONS_FOR_12H_RANKING,
    top: int | None = 10,
) -> pd.DataFrame:
    """12h+ waits from decision to admit per 100 emergency admissions via A&E (analysis/q4)."""
    per = (
        _filter_months(fact, months)
        .groupby("provider_code")[["dta_wait_12h_plus", "emerg_adm_via_ae"]]
        .sum()
        .reset_index()
        .rename(columns={"dta_wait_12h_plus": "waits_12h_plus", "emerg_adm_via_ae": "admissions_via_ae"})
    )
    per = per[per["admissions_via_ae"] >= min_admissions]
    per = per.assign(
        waits_12h_plus_per_100_admissions=[
            pct(w, a) for w, a in zip(per["waits_12h_plus"], per["admissions_via_ae"], strict=True)
        ]
    )
    out = per.merge(_provider_labels(providers, regions), on="provider_code")
    out = out.sort_values(
        ["waits_12h_plus_per_100_admissions", "provider_code"], ascending=[False, True], kind="stable"
    )
    cols = [
        "provider_code",
        "provider_name",
        "region",
        "admissions_via_ae",
        "waits_12h_plus",
        "waits_12h_plus_per_100_admissions",
    ]
    out = out[cols].astype({"admissions_via_ae": int, "waits_12h_plus": int})
    return (out.head(top) if top else out).reset_index(drop=True)


def provider_monthly(fact: pd.DataFrame, provider_code: str) -> pd.DataFrame:
    """One provider by month. Type 1 % is empty in months with no Type 1 attendances."""
    df = add_type1_columns(fact[fact["provider_code"] == provider_code]).sort_values("month_start_date")
    return pd.DataFrame(
        {
            "month_start_date": df["month_start_date"].to_numpy(),
            "attendances": df["attendances_all"].astype(int).to_numpy(),
            "pct_within_4h_all_types": [
                pct_within_4h(a, o) for a, o in zip(df["attendances_all"], df["over4h_all"], strict=True)
            ],
            "pct_within_4h_type1": [
                pct_within_4h(a, o) for a, o in zip(df["att_type1_all"], df["over4h_type1_all"], strict=True)
            ],
            "waits_12h_plus_from_dta": df["dta_wait_12h_plus"].astype(int).to_numpy(),
            "admissions_via_ae": df["emerg_adm_via_ae"].astype(int).to_numpy(),
        }
    )


def provider_period_summary(fact: pd.DataFrame, provider_code: str, months: Iterable[pd.Timestamp]) -> dict:
    """One provider's totals over a set of months, with percentages from summed counts."""
    df = add_type1_columns(_filter_months(fact[fact["provider_code"] == provider_code], months))
    att, over = int(df["attendances_all"].sum()), int(df["over4h_all"].sum())
    t1_att, t1_over = int(df["att_type1_all"].sum()), int(df["over4h_type1_all"].sum())
    waits, adm = int(df["dta_wait_12h_plus"].sum()), int(df["emerg_adm_via_ae"].sum())
    return {
        "months_reported": int(len(df)),
        "attendances": att,
        "pct_within_4h_all_types": pct_within_4h(att, over),
        "pct_within_4h_type1": pct_within_4h(t1_att, t1_over),
        "waits_12h_plus_from_dta": waits,
        "admissions_via_ae": adm,
        "waits_12h_plus_per_100_admissions_via_ae": pct(waits, adm),
    }

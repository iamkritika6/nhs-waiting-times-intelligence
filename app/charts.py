"""Altair chart builders. Colours follow one rule: colour = what the series is, never its rank.

Blue is "all A&E types", orange is "Type 1 (major A&E)", grey is a reference
(England or a target). Every chart has tooltips, and pages show the same numbers
in a table, so nothing depends on colour alone.
"""

from __future__ import annotations

import math

import altair as alt
import pandas as pd

BLUE = "#257de0"  # all types / single-series bars
ORANGE = "#f47230"  # Type 1
GREY = "#6b6b6b"  # England comparison, targets and their labels (5.3:1 on white, readable as small text)

SERIES_COLOURS = {
    "All A&E types": BLUE,
    "Type 1 (major A&E)": ORANGE,
    "England, all types": GREY,
}

CHART_HEIGHT = 320  # every chart in the app is this tall

MONTH_AXIS = alt.Axis(format="%b %Y", labelAngle=0, tickCount="month", title=None, grid=False)


def pct_domain(values: pd.Series, top: float = 100) -> list[float]:
    """Y range for a % chart: from a round number below the lowest value up to 100, so 95% is visible."""
    low = values.dropna().min()
    floor = 0 if pd.isna(low) else max(0, math.floor((low - 5) / 10) * 10)
    return [floor, top]


def pct_trend(
    long: pd.DataFrame,
    standard_pct: float,
    interim: tuple[pd.Timestamp, float, str] | None = None,
    height: int = CHART_HEIGHT,
) -> alt.LayerChart:
    """Lines of % within 4 hours by month.

    long: columns month_start_date, series, pct (one row per month per series).
    interim: optional (month, pct, label) drawn as a single marked point, e.g. the
    78% target that applied to March 2026 only.
    """
    series = [s for s in SERIES_COLOURS if s in set(long["series"])]
    colour = alt.Color(
        "series:N",
        scale=alt.Scale(domain=series, range=[SERIES_COLOURS[s] for s in series]),
        legend=alt.Legend(title=None, orient="top", columns=2, labelLimit=220),
    )
    # Every layer uses this same scale; otherwise the target layers pull the axis down to 0.
    y_scale = alt.Scale(domain=pct_domain(long["pct"]), zero=False)
    y = alt.Y("pct:Q", title="% within 4 hours", scale=y_scale, axis=alt.Axis(format=".0f"))
    x = alt.X("month_start_date:T", axis=MONTH_AXIS)
    tooltip = [
        alt.Tooltip("month_start_date:T", title="Month", format="%b %Y"),
        alt.Tooltip("series:N", title="Series"),
        alt.Tooltip("pct:Q", title="% within 4 hours", format=".1f"),
    ]
    base = alt.Chart(long).encode(x=x, y=y, color=colour)
    lines = base.mark_line(strokeWidth=2)
    points = base.mark_point(filled=True, size=40, opacity=0.9).encode(tooltip=tooltip)
    # Bigger invisible points so the tooltip is easy to hit.
    hits = base.mark_point(size=300, opacity=0).encode(tooltip=tooltip)

    standard = pd.DataFrame({"pct": [standard_pct], "label": [f"{standard_pct:.0f}% standard"]})
    rule = (
        alt.Chart(standard)
        .mark_rule(color=GREY, strokeDash=[6, 4], strokeWidth=1.5)
        .encode(y=alt.Y("pct:Q", scale=y_scale), tooltip=[alt.Tooltip("label:N", title="Target")])
    )
    rule_text = (
        alt.Chart(standard)
        .mark_text(align="left", dx=4, dy=-7, color=GREY, fontSize=11)
        .encode(y=alt.Y("pct:Q", scale=y_scale), x=alt.value(0), text="label:N")
    )
    layers = [rule, rule_text, lines, points, hits]

    if interim is not None:
        month, value, label = interim
        target = pd.DataFrame({"month_start_date": [month], "pct": [value], "label": [label]})
        layers.append(
            alt.Chart(target)
            .mark_point(shape="diamond", size=140, filled=True, color=GREY, stroke="white", strokeWidth=1)
            .encode(
                x="month_start_date:T",
                y=alt.Y("pct:Q", scale=y_scale),
                tooltip=[alt.Tooltip("label:N", title="Target")],
            )
        )
        layers.append(
            alt.Chart(target)
            # Placed well below the diamond, in the gap between the two lines.
            .mark_text(align="center", dy=34, color=GREY, fontSize=11)
            .encode(x="month_start_date:T", y=alt.Y("pct:Q", scale=y_scale), text="label:N")
        )
    return alt.layer(*layers).properties(height=height)


def monthly_bars(df: pd.DataFrame, value: str, title: str, height: int = CHART_HEIGHT) -> alt.Chart:
    """One series of monthly counts as thin bars (one colour: it is one measure)."""
    months = pd.to_datetime(df["month_start_date"]).sort_values()
    # Label every fourth month from the first, so the axis never shows a month after the data ends.
    ticks = [m.isoformat() for m in months.iloc[::4]]
    axis = alt.Axis(format="%b %Y", labelAngle=0, values=ticks, title=None, grid=False)
    return (
        alt.Chart(df)
        .mark_bar(color=BLUE, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("month_start_date:T", axis=axis, timeUnit="yearmonth"),
            y=alt.Y(f"{value}:Q", title=title, axis=alt.Axis(format="~s")),
            tooltip=[
                alt.Tooltip("month_start_date:T", title="Month", format="%b %Y"),
                alt.Tooltip(f"{value}:Q", title=title, format=","),
            ],
        )
        .properties(height=height)
    )


def ranked_bars(
    df: pd.DataFrame,
    category: str,
    value: str,
    title: str,
    highlight: str | None = None,
    value_format: str = ".1f",
    height: int = CHART_HEIGHT,
) -> alt.LayerChart:
    """Horizontal bars, sorted by value. The `highlight` row (e.g. England) is grey, the rest blue.

    Showing England as its own bar, instead of a line across the chart, keeps every value label clear.
    """
    colour = (
        alt.condition(alt.datum[category] == highlight, alt.value(GREY), alt.value(BLUE))
        if highlight is not None
        else alt.value(BLUE)
    )
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4, height={"band": 0.7})
        .encode(
            y=alt.Y(f"{category}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=200)),
            x=alt.X(f"{value}:Q", title=title),
            color=colour,
            tooltip=[
                alt.Tooltip(f"{category}:N", title=category.replace("_", " ").capitalize()),
                alt.Tooltip(f"{value}:Q", title=title, format=value_format),
            ],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(align="left", dx=4, fontSize=11)
        .encode(
            y=alt.Y(f"{category}:N", sort="-x", title=None),
            x=alt.X(f"{value}:Q"),
            text=alt.Text(f"{value}:Q", format=value_format),
        )
    )
    return alt.layer(bars, labels).properties(height=height)

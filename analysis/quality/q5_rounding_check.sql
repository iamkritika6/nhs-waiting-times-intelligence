-- Check for the README note under Q5: is any gap between "Year 2 minus Year 1"
-- (using the rounded percentages shown) and the published change_pp only a
-- rounding effect? Shows unrounded values to 4 decimal places.

WITH periods AS (
    SELECT
        r.region_short_name,
        CASE WHEN f.month_start_date < DATE '2025-11-01' THEN 'year1' ELSE 'year2' END AS period,
        f.attendances_all,
        f.over4h_all
    FROM marts.fact_ae_monthly f
    JOIN marts.dim_region r ON r.region_key = f.region_key
),

summed AS (
    SELECT
        coalesce(region_short_name, 'ENGLAND') AS region,
        sum(attendances_all) FILTER (WHERE period = 'year1') AS att_y1,
        sum(attendances_all) FILTER (WHERE period = 'year2') AS att_y2,
        sum(over4h_all) FILTER (WHERE period = 'year1') AS over4h_y1,
        sum(over4h_all) FILTER (WHERE period = 'year2') AS over4h_y2
    FROM periods
    GROUP BY ROLLUP (region_short_name)
),

pct AS (
    SELECT
        region,
        100.0 * (att_y1 - over4h_y1) / att_y1 AS y1,
        100.0 * (att_y2 - over4h_y2) / att_y2 AS y2
    FROM summed
)

SELECT
    region,
    round(y1, 4) AS pct_year1_unrounded,
    round(y2, 4) AS pct_year2_unrounded,
    round(y2 - y1, 4) AS change_unrounded,
    round(y2 - y1, 1) AS change_pp_shown,
    round(y2, 1) - round(y1, 1) AS change_from_rounded_values,
    round(y2 - y1, 1) <> round(y2, 1) - round(y1, 1) AS differs
FROM pct
ORDER BY (region = 'ENGLAND'), region;

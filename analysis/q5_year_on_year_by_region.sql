-- Q5. How did each region change between the two 12-month periods in the data?
--     Year 1 = November 2024 to October 2025; Year 2 = November 2025 to October 2026.
-- Attendance growth is a percentage; the change in four-hour performance is in
-- percentage points (pp). Both are calculated from summed counts.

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
)

SELECT
    region,
    att_y1 AS attendances_year1,
    att_y2 AS attendances_year2,
    round(100.0 * (att_y2 - att_y1) / att_y1, 1) AS attendance_growth_pct,
    round(100.0 * (att_y1 - over4h_y1) / att_y1, 1) AS pct_within_4h_year1,
    round(100.0 * (att_y2 - over4h_y2) / att_y2, 1) AS pct_within_4h_year2,
    round(100.0 * (att_y2 - over4h_y2) / att_y2 - 100.0 * (att_y1 - over4h_y1) / att_y1, 1)
        AS change_pp
FROM summed
-- Regions that round to the same change_pp are ordered by the unrounded change,
-- then by name, so the order is fixed (the Streamlit app sorts the same way).
ORDER BY
    (region = 'ENGLAND'),
    change_pp DESC,
    100.0 * (att_y2 - over4h_y2) / att_y2 - 100.0 * (att_y1 - over4h_y1) / att_y1 DESC,
    region;

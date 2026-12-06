-- Q1. Which providers with Type 1 (major) A&E departments most often missed the
--     95% four-hour standard, November 2024 to October 2026?
--
-- Method (matches NHS England's trust-level measure, see docs/definitions.md):
--   * a provider counts in a month if it reported Type 1 attendances (incl. booked);
--   * performance is on ALL types including booked appointments;
--   * % within 4 hours = (attendances - over 4 hours) / attendances, from counts.
-- Only providers with Type 1 activity in all 24 months are ranked, so every
-- provider is judged over the same period.

WITH type1_months AS (
    SELECT provider_code, month_start_date, attendances_all, over4h_all
    FROM marts.fact_ae_monthly
    WHERE att_type1 + att_booked_type1 > 0
),

per_provider AS (
    SELECT
        provider_code,
        count(*) AS months_with_type1,
        count(*) FILTER (
            WHERE 100.0 * (attendances_all - over4h_all) / attendances_all >= 95
        ) AS months_meeting_95,
        sum(attendances_all) AS attendances,
        sum(over4h_all) AS over4h
    FROM type1_months
    GROUP BY provider_code
)

SELECT
    p.provider_code,
    d.provider_name,
    r.region_short_name AS region,
    p.months_with_type1,
    p.months_meeting_95,
    p.months_with_type1 - p.months_meeting_95 AS months_missed,
    round(100.0 * (p.attendances - p.over4h) / p.attendances, 1) AS pct_within_4h_24_months
FROM per_provider p
JOIN marts.dim_provider d USING (provider_code)
JOIN marts.dim_region r ON r.region_key = d.region_key
WHERE p.months_with_type1 = 24
ORDER BY months_missed DESC, pct_within_4h_24_months ASC, p.provider_code
LIMIT 10;

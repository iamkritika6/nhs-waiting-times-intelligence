-- Q4. Which providers had the highest rate of 12-hour-plus waits from decision to
--     admit, relative to their emergency admissions via A&E, over the latest
--     12 months (November 2025 to October 2026)?
--
-- Rate = 12h+ DTA waits per 100 emergency admissions via A&E (a ratio of two
-- published counts, not a patient-level probability). Providers with fewer than
-- 10,000 admissions via A&E in the period are left out, so very small
-- denominators cannot dominate the ranking.

WITH per_provider AS (
    SELECT
        provider_code,
        sum(dta_wait_12h_plus) AS waits_12h_plus,
        sum(emerg_adm_via_ae) AS admissions_via_ae
    FROM marts.fact_ae_monthly
    WHERE month_start_date BETWEEN DATE '2025-11-01' AND DATE '2026-10-01'
    GROUP BY provider_code
)

SELECT
    p.provider_code,
    d.provider_name,
    r.region_short_name AS region,
    p.admissions_via_ae,
    p.waits_12h_plus,
    round(100.0 * p.waits_12h_plus / p.admissions_via_ae, 1) AS waits_12h_plus_per_100_admissions
FROM per_provider p
JOIN marts.dim_provider d USING (provider_code)
JOIN marts.dim_region r ON r.region_key = d.region_key
WHERE p.admissions_via_ae >= 10000
ORDER BY waits_12h_plus_per_100_admissions DESC, p.provider_code
LIMIT 10;

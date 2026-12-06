-- Q3. How do NHS England regions compare over the latest 12 months
--     (November 2025 to October 2026)?
-- 12-hour waits are shown per 100 emergency admissions via A&E (the same unit as
-- Q4), so regions of different sizes can be compared. ROLLUP adds an England row.

SELECT
    coalesce(r.region_short_name, 'ENGLAND') AS region,
    sum(f.attendances_all) AS attendances,
    round(100.0 * (sum(f.attendances_all) - sum(f.over4h_all)) / sum(f.attendances_all), 1)
        AS pct_within_4h_all_types,
    round(
        100.0 * (sum(f.att_type1 + f.att_booked_type1) - sum(f.over4h_type1 + f.over4h_booked_type1))
        / sum(f.att_type1 + f.att_booked_type1), 1
    ) AS pct_within_4h_type1,
    sum(f.dta_wait_12h_plus) AS waits_12h_plus_from_dta,
    round(100.0 * sum(f.dta_wait_12h_plus) / sum(f.emerg_adm_via_ae), 1)
        AS waits_12h_plus_per_100_admissions_via_ae
FROM marts.fact_ae_monthly f
JOIN marts.dim_region r ON r.region_key = f.region_key
WHERE f.month_start_date BETWEEN DATE '2025-11-01' AND DATE '2026-10-01'
GROUP BY ROLLUP (r.region_short_name)
ORDER BY (r.region_short_name IS NULL), pct_within_4h_all_types;

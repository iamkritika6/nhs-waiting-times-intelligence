-- Q2. How did England's A&E activity and four-hour performance change month by
--     month, November 2024 to October 2026?
-- All percentages are calculated from summed counts (never averaged).
-- Type 1 includes booked Type 1 appointments, as in NHS England's headline figure.

SELECT
    to_char(month_start_date, 'YYYY-MM') AS month,
    sum(attendances_all) AS attendances,
    round(100.0 * (sum(attendances_all) - sum(over4h_all)) / sum(attendances_all), 1)
        AS pct_within_4h_all_types,
    round(
        100.0 * (sum(att_type1 + att_booked_type1) - sum(over4h_type1 + over4h_booked_type1))
        / sum(att_type1 + att_booked_type1), 1
    ) AS pct_within_4h_type1,
    sum(dta_wait_12h_plus) AS waits_12h_plus_from_decision_to_admit,
    sum(emerg_adm_all) AS emergency_admissions
FROM marts.fact_ae_monthly
GROUP BY month_start_date
ORDER BY month_start_date;

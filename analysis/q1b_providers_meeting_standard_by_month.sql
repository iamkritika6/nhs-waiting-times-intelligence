-- Q1b. Each month: how many providers reported Type 1 attendances, and how many of
--      them met 95% within 4 hours on all types? (Context for Q1, and a check
--      against the commentary: "0 out of 120" in October 2026.)

SELECT
    to_char(month_start_date, 'YYYY-MM') AS month,
    count(*) AS providers_with_type1,
    count(*) FILTER (
        WHERE 100.0 * (attendances_all - over4h_all) / attendances_all >= 95
    ) AS providers_meeting_95
FROM marts.fact_ae_monthly
WHERE att_type1 + att_booked_type1 > 0
GROUP BY month_start_date
ORDER BY month_start_date;

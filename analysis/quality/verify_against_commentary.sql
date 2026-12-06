-- Independent check: recompute NHS England's October 2026 headline figures from
-- marts.fact_ae_monthly, to compare with the October 2026 Statistical Commentary
-- (figures quoted in docs/definitions.md). Also confirms the headline formula:
-- within 4 hours = all attendances (incl. booked) - all over-4-hour attendances.
WITH oct AS (
    SELECT * FROM marts.fact_ae_monthly WHERE month_start_date = DATE '2026-10-01'
)
SELECT 'Total attendances (all types incl. booked)' AS measure,
       sum(attendances_all)::text AS from_marts, '2,500,999' AS commentary FROM oct
UNION ALL SELECT 'Booked appointments', sum(attendances_booked)::text, '77,118' FROM oct
UNION ALL SELECT 'Within 4 hours, all types',
       (sum(attendances_all) - sum(over4h_all))::text, '1,849,865' FROM oct
UNION ALL SELECT '% within 4 hours, all types',
       round(100.0 * (sum(attendances_all) - sum(over4h_all)) / sum(attendances_all), 1)::text, '74.0' FROM oct
UNION ALL SELECT 'Within 4 hours, Type 1 (incl. booked Type 1)',
       (sum(att_type1 + att_booked_type1) - sum(over4h_type1 + over4h_booked_type1))::text, '931,279' FROM oct
UNION ALL SELECT '% within 4 hours, Type 1',
       round(100.0 * (sum(att_type1 + att_booked_type1) - sum(over4h_type1 + over4h_booked_type1))
             / sum(att_type1 + att_booked_type1), 1)::text, '60.1' FROM oct
UNION ALL SELECT 'Within 4 hours, Type 3 (incl. booked)',
       (sum(att_other + att_booked_other) - sum(over4h_other + over4h_booked_other))::text, '865,376' FROM oct
UNION ALL SELECT '% within 4 hours, Type 3',
       round(100.0 * (sum(att_other + att_booked_other) - sum(over4h_other + over4h_booked_other))
             / sum(att_other + att_booked_other), 1)::text, '96.5' FROM oct
UNION ALL SELECT 'DTA delays over 4 hours (4-12h + 12h+)',
       sum(dta_wait_4_12h + dta_wait_12h_plus)::text, '142,908' FROM oct
UNION ALL SELECT 'DTA delays over 12 hours', sum(dta_wait_12h_plus)::text, '57,840' FROM oct
UNION ALL SELECT 'Emergency admissions (all)', sum(emerg_adm_all)::text, '556,247' FROM oct;

-- Revised totals for April-August 2026, as listed in the commentary's revisions table.
SELECT to_char(month_start_date, 'Mon-YY') AS month, sum(attendances_all) AS total_attendances_marts,
       round(100.0 * (sum(attendances_all) - sum(over4h_all)) / sum(attendances_all), 1) AS pct_within_4h_marts
FROM marts.fact_ae_monthly
WHERE month_start_date BETWEEN DATE '2026-04-01' AND DATE '2026-08-01'
GROUP BY month_start_date
ORDER BY month_start_date;

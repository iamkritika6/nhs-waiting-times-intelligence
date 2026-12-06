-- Month-by-month reconciliation: NHS England's published TOTAL row vs the sum
-- of provider rows in marts.fact_ae_monthly. Shows the two headline totals and
-- counts how many of the 18 source columns differ (expected: 0).
WITH mart AS (
    SELECT month_start_date,
           count(*)                         AS fact_rows,
           sum(attendances_all)             AS attendances_all,
           sum(over4h_all)                  AS over4h_all,
           sum(att_type1) AS att_type1, sum(att_type2) AS att_type2, sum(att_other) AS att_other,
           sum(att_booked_type1) AS att_booked_type1, sum(att_booked_type2) AS att_booked_type2,
           sum(att_booked_other) AS att_booked_other,
           sum(over4h_type1) AS over4h_type1, sum(over4h_type2) AS over4h_type2,
           sum(over4h_other) AS over4h_other, sum(over4h_booked_type1) AS over4h_booked_type1,
           sum(over4h_booked_type2) AS over4h_booked_type2, sum(over4h_booked_other) AS over4h_booked_other,
           sum(dta_wait_4_12h) AS dta_wait_4_12h, sum(dta_wait_12h_plus) AS dta_wait_12h_plus,
           sum(emerg_adm_ae_type1) AS emerg_adm_ae_type1, sum(emerg_adm_ae_type2) AS emerg_adm_ae_type2,
           sum(emerg_adm_ae_other) AS emerg_adm_ae_other, sum(emerg_adm_other) AS emerg_adm_other
    FROM marts.fact_ae_monthly
    GROUP BY 1
),
pub AS (
    SELECT t.*,
           att_type1 + att_type2 + att_other + att_booked_type1 + att_booked_type2 + att_booked_other
               AS attendances_all,
           over4h_type1 + over4h_type2 + over4h_other
               + over4h_booked_type1 + over4h_booked_type2 + over4h_booked_other AS over4h_all
    FROM staging.stg_ae_monthly_totals t
)
SELECT to_char(p.month_start_date, 'YYYY-MM')       AS month,
       l.row_count - 1                              AS provider_rows_in_file,
       m.fact_rows,
       p.attendances_all                            AS published_attendances,
       m.attendances_all                            AS mart_attendances,
       m.attendances_all - p.attendances_all        AS diff_att,
       p.over4h_all                                 AS published_over4h,
       m.over4h_all                                 AS mart_over4h,
       m.over4h_all - p.over4h_all                  AS diff_over4h,
       (p.att_type1 IS DISTINCT FROM m.att_type1)::int
     + (p.att_type2 IS DISTINCT FROM m.att_type2)::int
     + (p.att_other IS DISTINCT FROM m.att_other)::int
     + (p.att_booked_type1 IS DISTINCT FROM m.att_booked_type1)::int
     + (p.att_booked_type2 IS DISTINCT FROM m.att_booked_type2)::int
     + (p.att_booked_other IS DISTINCT FROM m.att_booked_other)::int
     + (p.over4h_type1 IS DISTINCT FROM m.over4h_type1)::int
     + (p.over4h_type2 IS DISTINCT FROM m.over4h_type2)::int
     + (p.over4h_other IS DISTINCT FROM m.over4h_other)::int
     + (p.over4h_booked_type1 IS DISTINCT FROM m.over4h_booked_type1)::int
     + (p.over4h_booked_type2 IS DISTINCT FROM m.over4h_booked_type2)::int
     + (p.over4h_booked_other IS DISTINCT FROM m.over4h_booked_other)::int
     + (p.dta_wait_4_12h IS DISTINCT FROM m.dta_wait_4_12h)::int
     + (p.dta_wait_12h_plus IS DISTINCT FROM m.dta_wait_12h_plus)::int
     + (p.emerg_adm_ae_type1 IS DISTINCT FROM m.emerg_adm_ae_type1)::int
     + (p.emerg_adm_ae_type2 IS DISTINCT FROM m.emerg_adm_ae_type2)::int
     + (p.emerg_adm_ae_other IS DISTINCT FROM m.emerg_adm_ae_other)::int
     + (p.emerg_adm_other IS DISTINCT FROM m.emerg_adm_other)::int AS columns_differing_of_18
FROM pub p
JOIN mart m USING (month_start_date)
JOIN raw.file_log l ON l.dataset = 'ae_monthly' AND to_date(l.source_period, 'YYYY-MM') = p.month_start_date
ORDER BY 1;

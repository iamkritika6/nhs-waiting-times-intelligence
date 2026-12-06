-- Warning 1: emergency admissions via A&E greater than attendances (64 rows).
-- Summarise by provider: how many months, and what the rows look like.
SELECT f.provider_code, p.provider_name,
       count(*)                    AS months_flagged,
       sum(f.attendances_all)      AS attendances_all,
       sum(f.emerg_adm_via_ae)     AS emerg_adm_via_ae,
       sum(f.emerg_adm_ae_type1)   AS adm_type1,
       sum(f.emerg_adm_ae_type2)   AS adm_type2,
       sum(f.emerg_adm_ae_other)   AS adm_other
FROM marts.fact_ae_monthly f
JOIN marts.dim_provider p USING (provider_code)
WHERE f.emerg_adm_via_ae > f.attendances_all
GROUP BY 1, 2
ORDER BY months_flagged DESC, 1;

-- How many of the 64 rows report zero attendances of every kind?
SELECT count(*) AS flagged_rows,
       count(*) FILTER (WHERE attendances_all = 0) AS with_zero_attendances
FROM marts.fact_ae_monthly
WHERE emerg_adm_via_ae > attendances_all;

-- Warning 2: DTA waits over 4 hours greater than admissions via A&E (1 row).
SELECT f.provider_code, p.provider_name, f.month_start_date,
       f.dta_wait_4_12h, f.dta_wait_12h_plus, f.emerg_adm_via_ae,
       f.attendances_all
FROM marts.fact_ae_monthly f
JOIN marts.dim_provider p USING (provider_code)
WHERE f.dta_wait_4_12h + f.dta_wait_12h_plus > f.emerg_adm_via_ae;

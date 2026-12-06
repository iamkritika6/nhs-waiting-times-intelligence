-- Row counts through every layer, with the expected relationships.
SELECT 'raw.file_log (files)'              AS layer, count(*) AS row_count FROM raw.file_log
UNION ALL SELECT 'raw.ae_monthly (all rows)',        count(*) FROM raw.ae_monthly
UNION ALL SELECT 'raw.ae_monthly (TOTAL rows)',      count(*) FROM raw.ae_monthly WHERE upper(btrim(org_code)) = 'TOTAL'
UNION ALL SELECT 'staging.stg_ae_monthly',           count(*) FROM staging.stg_ae_monthly
UNION ALL SELECT 'staging.stg_ae_monthly_totals',    count(*) FROM staging.stg_ae_monthly_totals
UNION ALL SELECT 'marts.fact_ae_monthly',            count(*) FROM marts.fact_ae_monthly
UNION ALL SELECT 'marts.dim_provider',               count(*) FROM marts.dim_provider
UNION ALL SELECT 'marts.dim_region',                 count(*) FROM marts.dim_region
UNION ALL SELECT 'marts.dim_date',                   count(*) FROM marts.dim_date
UNION ALL SELECT 'dim_provider with name_changed',   count(*) FROM marts.dim_provider WHERE name_changed;

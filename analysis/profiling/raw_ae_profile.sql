-- Profiling queries for raw.ae_monthly (run before writing staging models).

-- 1. Every value in the 18 numeric columns that is NOT a plain whole number.
WITH cells AS (
    SELECT source_period, org_code, col, val
    FROM raw.ae_monthly
    CROSS JOIN LATERAL (VALUES
        ('att_type1', att_type1), ('att_type2', att_type2), ('att_other', att_other),
        ('att_booked_type1', att_booked_type1), ('att_booked_type2', att_booked_type2),
        ('att_booked_other', att_booked_other), ('over4h_type1', over4h_type1),
        ('over4h_type2', over4h_type2), ('over4h_other', over4h_other),
        ('over4h_booked_type1', over4h_booked_type1), ('over4h_booked_type2', over4h_booked_type2),
        ('over4h_booked_other', over4h_booked_other), ('dta_wait_4_12h', dta_wait_4_12h),
        ('dta_wait_12h_plus', dta_wait_12h_plus), ('emerg_adm_ae_type1', emerg_adm_ae_type1),
        ('emerg_adm_ae_type2', emerg_adm_ae_type2), ('emerg_adm_ae_other', emerg_adm_ae_other),
        ('emerg_adm_other', emerg_adm_other)
    ) AS c(col, val)
)
SELECT coalesce(val, '<NULL>') AS non_integer_value, count(*) AS cells
FROM cells
WHERE val IS NULL OR val !~ '^[0-9]+$'
GROUP BY 1
ORDER BY 2 DESC;

-- 2. Text fields with leading or trailing whitespace.
SELECT 'period' AS col, count(*) FROM raw.ae_monthly WHERE period <> btrim(period)
UNION ALL SELECT 'org_code', count(*) FROM raw.ae_monthly WHERE org_code <> btrim(org_code)
UNION ALL SELECT 'parent_org', count(*) FROM raw.ae_monthly WHERE parent_org <> btrim(parent_org)
UNION ALL SELECT 'org_name', count(*) FROM raw.ae_monthly WHERE org_name <> btrim(org_name);

-- 3. Distinct regions (parent_org) after trimming, with months present.
SELECT btrim(parent_org) AS region, count(DISTINCT source_period) AS months, count(*) AS rows
FROM raw.ae_monthly
WHERE org_code <> 'TOTAL'
GROUP BY 1
ORDER BY 1;

-- 4. Duplicate provider codes within a month (should be none).
SELECT source_period, btrim(org_code) AS org_code, count(*)
FROM raw.ae_monthly
WHERE org_code <> 'TOTAL'
GROUP BY 1, 2
HAVING count(*) > 1;

-- 5. Provider codes whose name or region changes across the 24 months.
SELECT btrim(org_code) AS org_code,
       count(DISTINCT btrim(org_name))   AS names,
       count(DISTINCT btrim(parent_org)) AS regions,
       string_agg(DISTINCT btrim(org_name), ' | ')   AS all_names,
       string_agg(DISTINCT btrim(parent_org), ' | ') AS all_regions
FROM raw.ae_monthly
WHERE org_code <> 'TOTAL'
GROUP BY 1
HAVING count(DISTINCT btrim(org_name)) > 1 OR count(DISTINCT btrim(parent_org)) > 1
ORDER BY 1;

-- 6. How many months each provider code appears in (codes that start or stop).
SELECT months_present, count(*) AS providers
FROM (
    SELECT btrim(org_code) AS org_code, count(DISTINCT source_period) AS months_present
    FROM raw.ae_monthly
    WHERE org_code <> 'TOTAL'
    GROUP BY 1
) t
GROUP BY 1
ORDER BY 1 DESC;

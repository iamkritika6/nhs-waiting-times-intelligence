-- 7. For renamed codes: each name with the first and last month it appears.
SELECT btrim(org_code) AS org_code, btrim(org_name) AS org_name,
       min(source_period) AS first_month, max(source_period) AS last_month
FROM raw.ae_monthly
WHERE btrim(org_code) IN (
    SELECT btrim(org_code) FROM raw.ae_monthly WHERE org_code <> 'TOTAL'
    GROUP BY 1 HAVING count(DISTINCT btrim(org_name)) > 1
)
GROUP BY 1, 2
ORDER BY 1, 3;

-- 8. Codes not present in all 24 months: when they start and stop.
SELECT btrim(org_code) AS org_code,
       max(btrim(org_name)) AS org_name,
       count(DISTINCT source_period) AS months,
       min(source_period) AS first_month,
       max(source_period) AS last_month,
       max(btrim(parent_org)) AS region
FROM raw.ae_monthly
WHERE org_code <> 'TOTAL'
GROUP BY 1
HAVING count(DISTINCT source_period) < 24
ORDER BY 4, 5, 1;

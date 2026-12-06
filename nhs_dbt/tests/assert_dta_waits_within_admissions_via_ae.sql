{{ config(severity='warn') }}

-- Patients waiting 4+ hours from decision to admit are emergency admissions
-- via A&E, so their number should not exceed admissions via A&E for the same
-- provider and month. Set to warn, not error: the two measures are collected
-- separately and could legitimately differ at the edges (e.g. month ends).

select
    provider_code,
    month_start_date,
    dta_wait_4_12h + dta_wait_12h_plus as dta_waits_over_4h,
    emerg_adm_via_ae
from {{ ref('fact_ae_monthly') }}
where dta_wait_4_12h + dta_wait_12h_plus > emerg_adm_via_ae

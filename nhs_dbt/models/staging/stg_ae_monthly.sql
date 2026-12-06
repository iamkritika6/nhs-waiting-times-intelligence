-- One row per provider per month: typed, trimmed, TOTAL row removed.
-- Column meanings follow the source file headers; see _staging.yml.

with source as (

    select * from {{ source('raw', 'ae_monthly') }}

),

providers_only as (

    -- The TOTAL row is the national total. It must never reach a fact table,
    -- or national figures would be counted twice. It is kept separately in
    -- stg_ae_monthly_totals for reconciliation only.
    select * from source
    where upper(btrim(org_code)) <> 'TOTAL'

)

select
    to_date(source_period, 'YYYY-MM')      as month_start_date,
    upper(btrim(org_code))                 as provider_code,
    btrim(org_name)                        as provider_name,
    btrim(parent_org)                      as region_name,

    {{ to_count('att_type1') }}            as att_type1,
    {{ to_count('att_type2') }}            as att_type2,
    {{ to_count('att_other') }}            as att_other,
    {{ to_count('att_booked_type1') }}     as att_booked_type1,
    {{ to_count('att_booked_type2') }}     as att_booked_type2,
    {{ to_count('att_booked_other') }}     as att_booked_other,

    {{ to_count('over4h_type1') }}         as over4h_type1,
    {{ to_count('over4h_type2') }}         as over4h_type2,
    {{ to_count('over4h_other') }}         as over4h_other,
    {{ to_count('over4h_booked_type1') }}  as over4h_booked_type1,
    {{ to_count('over4h_booked_type2') }}  as over4h_booked_type2,
    {{ to_count('over4h_booked_other') }}  as over4h_booked_other,

    {{ to_count('dta_wait_4_12h') }}       as dta_wait_4_12h,
    {{ to_count('dta_wait_12h_plus') }}    as dta_wait_12h_plus,

    {{ to_count('emerg_adm_ae_type1') }}   as emerg_adm_ae_type1,
    {{ to_count('emerg_adm_ae_type2') }}   as emerg_adm_ae_type2,
    {{ to_count('emerg_adm_ae_other') }}   as emerg_adm_ae_other,
    {{ to_count('emerg_adm_other') }}      as emerg_adm_other,

    source_file,
    file_sha256,
    source_line

from providers_only

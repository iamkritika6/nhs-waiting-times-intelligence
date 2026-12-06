-- The published national TOTAL row of each month, typed.
-- Used ONLY by the reconciliation tests (Step 4); never joined into marts.

select
    to_date(source_period, 'YYYY-MM')      as month_start_date,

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
    {{ to_count('emerg_adm_other') }}      as emerg_adm_other

from {{ source('raw', 'ae_monthly') }}
where upper(btrim(org_code)) = 'TOTAL'

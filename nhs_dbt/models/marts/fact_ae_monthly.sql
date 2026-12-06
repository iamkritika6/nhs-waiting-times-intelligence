-- Grain: one row per provider per month.
-- Only counts are stored. Counts can be added up across providers, regions
-- and months; percentages cannot, so they are calculated in queries from
-- summed counts. Definitions: docs/definitions.md.
--
-- Derived totals are plain sums. If any part is NULL (unknown), the total is
-- NULL too: an unknown part makes the total unknown, not smaller.

select
    provider_code,
    md5(region_name)       as region_key,   -- region at the time of reporting
    month_start_date,

    -- Unplanned attendances (booked appointments excluded by definition)
    att_type1,
    att_type2,
    att_other,
    -- Attended booked appointments
    att_booked_type1,
    att_booked_type2,
    att_booked_other,

    -- Total time in A&E over 4 hours, arrival to admission/transfer/discharge
    over4h_type1,
    over4h_type2,
    over4h_other,
    over4h_booked_type1,
    over4h_booked_type2,
    over4h_booked_other,

    -- Waits from decision to admit to admission
    dta_wait_4_12h,
    dta_wait_12h_plus,

    emerg_adm_ae_type1,
    emerg_adm_ae_type2,
    emerg_adm_ae_other,
    emerg_adm_other,

    -- Derived totals (additive)
    att_type1 + att_type2 + att_other                                   as attendances_unplanned,
    att_booked_type1 + att_booked_type2 + att_booked_other              as attendances_booked,
    att_type1 + att_type2 + att_other
        + att_booked_type1 + att_booked_type2 + att_booked_other        as attendances_all,
    over4h_type1 + over4h_type2 + over4h_other                          as over4h_unplanned,
    over4h_booked_type1 + over4h_booked_type2 + over4h_booked_other     as over4h_booked,
    over4h_type1 + over4h_type2 + over4h_other
        + over4h_booked_type1 + over4h_booked_type2 + over4h_booked_other as over4h_all,
    emerg_adm_ae_type1 + emerg_adm_ae_type2 + emerg_adm_ae_other        as emerg_adm_via_ae,
    emerg_adm_ae_type1 + emerg_adm_ae_type2 + emerg_adm_ae_other
        + emerg_adm_other                                               as emerg_adm_all,

    file_sha256            as source_file_sha256

from {{ ref('stg_ae_monthly') }}

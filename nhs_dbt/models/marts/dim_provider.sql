-- Grain: one row per provider code.
--
-- Profiling found 9 codes whose name changed during the 24 months (same code,
-- same region) and 29 codes that do not report in every month. Codes are NOT
-- merged with each other: no predecessor/successor link has been verified
-- against an official source. Each code keeps its latest published name, and
-- the columns below make the changes visible.

with staged as (

    select * from {{ ref('stg_ae_monthly') }}

),

latest as (

    select distinct on (provider_code)
        provider_code,
        provider_name,
        region_name
    from staged
    order by provider_code, month_start_date desc

),

summary as (

    select
        provider_code,
        min(month_start_date)            as first_month,
        max(month_start_date)            as last_month,
        count(distinct month_start_date) as months_reported,
        count(distinct provider_name)    as names_seen,
        coalesce(bool_or(att_type1 > 0), false) as reported_type1_attendances
    from staged
    group by provider_code

)

select
    latest.provider_code,
    latest.provider_name,
    md5(latest.region_name)        as region_key,
    summary.first_month,
    summary.last_month,
    summary.months_reported,
    summary.names_seen,
    summary.names_seen > 1         as name_changed,
    summary.reported_type1_attendances
from latest
inner join summary using (provider_code)

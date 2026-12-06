-- The share of attendances within 4 hours must be between 0 and 100 at every
-- level we report: provider-month, region-month and England-month.
-- Always calculated from summed counts, never by averaging percentages.

with fact as (
    select * from {{ ref('fact_ae_monthly') }}
),

provider_month as (
    select 'provider' as level, provider_code as unit, month_start_date,
           sum(attendances_all) as attendances, sum(over4h_all) as over4h
    from fact group by provider_code, month_start_date
),

region_month as (
    select 'region', region_key, month_start_date,
           sum(attendances_all), sum(over4h_all)
    from fact group by region_key, month_start_date
),

england_month as (
    select 'england', 'ENGLAND', month_start_date,
           sum(attendances_all), sum(over4h_all)
    from fact group by month_start_date
),

all_levels as (
    select * from provider_month
    union all select * from region_month
    union all select * from england_month
)

select
    level, unit, month_start_date, attendances, over4h,
    100.0 * (attendances - over4h) / attendances as pct_within_4h
from all_levels
where attendances > 0
  and (100.0 * (attendances - over4h) / attendances < 0
       or 100.0 * (attendances - over4h) / attendances > 100)

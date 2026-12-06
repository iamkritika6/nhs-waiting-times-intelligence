-- Proves the rolling-year columns follow the latest month actually in the fact
-- table (nothing hard-coded). Returns a row for each rule that is broken.

with latest as (
    select max(month_start_date) as latest_month, count(distinct month_start_date) as months
    from {{ ref('fact_ae_monthly') }}
),

d as (
    select * from {{ ref('dim_date') }}
),

checks as (

    -- 1. months_before_latest = 0 on exactly one row, and it is the latest fact month
    select 'latest month is not the fact table maximum' as broken_rule
    from latest
    where (select count(*) from d where months_before_latest = 0) <> 1
       or (select month_start_date from d where months_before_latest = 0) <> latest_month

    union all

    -- 2. is_latest_12_months covers exactly min(12, months available)
    select 'is_latest_12_months does not cover the latest 12 months'
    from latest
    where (select count(*) from d where is_latest_12_months) <> least(12, months)
       or exists (
           select 1 from d
           where is_latest_12_months
             and month_start_date <= (latest_month - interval '12 months')::date
       )

    union all

    -- 3. the latest rolling year's label ends with the latest month
    select 'latest rolling_year label does not end with the latest month'
    from latest
    where exists (
        select 1 from d
        where rolling_year_number = 0
          and rolling_year not like '% – ' || to_char(latest_month, 'Mon YYYY')
    )

    union all

    -- 4. one label per rolling year, and rolling_year_number 0 = is_latest_12_months
    select 'rolling_year labels or numbers are inconsistent'
    where exists (
        select rolling_year_number from d
        group by rolling_year_number having count(distinct rolling_year) <> 1
    )
       or exists (select 1 from d where (rolling_year_number = 0) <> is_latest_12_months)
)

select * from checks

-- Reconciliation: rows per month must agree through every layer.
--   file_log.row_count  = data rows in the source file (providers + TOTAL)
--   raw rows            = file_log.row_count
--   fact rows           = file_log.row_count - 1 (the TOTAL row is excluded)
-- Any month where these disagree, or that is missing from a layer, returns a row.

with logged as (
    select to_date(source_period, 'YYYY-MM') as month_start_date, row_count
    from {{ source('raw', 'file_log') }}
    where dataset = 'ae_monthly'
),

raw_rows as (
    select to_date(source_period, 'YYYY-MM') as month_start_date, count(*) as raw_rows
    from {{ source('raw', 'ae_monthly') }}
    group by 1
),

fact_rows as (
    select month_start_date, count(*) as fact_rows
    from {{ ref('fact_ae_monthly') }}
    group by 1
)

select
    coalesce(l.month_start_date, r.month_start_date, f.month_start_date) as month_start_date,
    l.row_count,
    r.raw_rows,
    f.fact_rows
from logged l
full outer join raw_rows r on r.month_start_date = l.month_start_date
full outer join fact_rows f on f.month_start_date = coalesce(l.month_start_date, r.month_start_date)
where l.row_count is null
   or r.raw_rows is distinct from l.row_count
   or f.fact_rows is distinct from l.row_count - 1

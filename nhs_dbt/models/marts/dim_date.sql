-- Grain: one row per calendar month covered by the data.
-- The A&E data is monthly, so a daily date table would only add empty rows.
--
-- Rolling-year columns are calculated relative to the LATEST month in the data,
-- not hard-coded, so they move forward automatically when a new month is loaded:
--   months_before_latest  0 = latest month, 1 = the month before, ...
--   rolling_year_number   0 = latest 12 months, 1 = the 12 months before, ...
--   rolling_year          label such as "Nov 2025 – Oct 2026", built from the dates
--   is_latest_12_months   true for the latest 12 months only

with bounds as (

    select
        min(month_start_date) as first_month,
        max(month_start_date) as last_month
    from {{ ref('stg_ae_monthly') }}

),

months as (

    select generate_series(first_month, last_month, interval '1 month')::date as month_start_date
    from bounds

),

parts as (

    select
        m.month_start_date,
        extract(year from m.month_start_date)::int  as calendar_year,
        extract(month from m.month_start_date)::int as month_number,
        (extract(year from b.last_month)::int * 12 + extract(month from b.last_month)::int)
          - (extract(year from m.month_start_date)::int * 12 + extract(month from m.month_start_date)::int)
                                                    as months_before_latest,
        b.last_month
    from months m
    cross join bounds b

),

rolling as (

    select
        *,
        months_before_latest / 12 as rolling_year_number,   -- integer division
        -- first and last month of this row's rolling year
        (last_month - make_interval(months => (months_before_latest / 12) * 12 + 11))::date
            as rolling_year_start,
        (last_month - make_interval(months => (months_before_latest / 12) * 12))::date
            as rolling_year_end
    from parts

)

select
    month_start_date,
    calendar_year,
    month_number,
    to_char(month_start_date, 'FMMonth')        as month_name,
    to_char(month_start_date, 'Mon YYYY')       as month_label,
    extract(quarter from month_start_date)::int as calendar_quarter,
    -- NHS financial year runs April to March, e.g. "2025-26".
    case
        when month_number >= 4
            then calendar_year::text || '-' || lpad(((calendar_year + 1) % 100)::text, 2, '0')
        else (calendar_year - 1)::text || '-' || lpad((calendar_year % 100)::text, 2, '0')
    end                                         as financial_year,
    -- Q1 = Apr-Jun, Q2 = Jul-Sep, Q3 = Oct-Dec, Q4 = Jan-Mar.
    ((month_number + 8) % 12) / 3 + 1           as financial_quarter,
    months_before_latest,
    rolling_year_number,
    to_char(rolling_year_start, 'Mon YYYY') || ' – ' || to_char(rolling_year_end, 'Mon YYYY')
                                                as rolling_year,
    -- false when the oldest rolling year has fewer than 12 months of data
    count(*) over (partition by rolling_year_number) = 12
                                                as rolling_year_complete,
    months_before_latest < 12                   as is_latest_12_months
from rolling

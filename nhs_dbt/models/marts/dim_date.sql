-- Grain: one row per calendar month covered by the data.
-- The A&E data is monthly, so a daily date table would only add empty rows.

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
        month_start_date,
        extract(year from month_start_date)::int  as calendar_year,
        extract(month from month_start_date)::int as month_number
    from months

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
    ((month_number + 8) % 12) / 3 + 1           as financial_quarter
from parts

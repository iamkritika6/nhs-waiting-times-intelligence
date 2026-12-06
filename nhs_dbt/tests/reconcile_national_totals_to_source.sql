-- Reconciliation: for every month and every one of the 18 count columns,
-- the sum of provider rows in fact_ae_monthly must equal the TOTAL row that
-- NHS England published in the source file. Any difference returns a row.
-- Also catches a month present on one side only (full outer join).

{% set cols = ae_count_columns() %}

with mart_totals as (

    select
        month_start_date,
        {% for c in cols %}sum({{ c }}) as {{ c }}{% if not loop.last %},{% endif %}
        {% endfor %}
    from {{ ref('fact_ae_monthly') }}
    group by month_start_date

),

published as (

    select * from {{ ref('stg_ae_monthly_totals') }}

),

compared as (

    select
        coalesce(p.month_start_date, m.month_start_date) as month_start_date,
        p.month_start_date is null as missing_published,
        m.month_start_date is null as missing_mart,
        {% for c in cols %}
        p.{{ c }} as published_{{ c }},
        m.{{ c }} as mart_{{ c }}{% if not loop.last %},{% endif %}
        {% endfor %}
    from published p
    full outer join mart_totals m on m.month_start_date = p.month_start_date

)

select *
from compared
where missing_published
   or missing_mart
   {% for c in cols %}
   or published_{{ c }} is distinct from mart_{{ c }}
   {% endfor %}

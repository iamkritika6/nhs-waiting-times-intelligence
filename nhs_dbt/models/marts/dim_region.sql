-- Grain: one row per NHS England region.
-- region_key is an MD5 hash of the name: stable across rebuilds (unlike a
-- row number), and the same expression is used in the fact table.

with regions as (

    select distinct region_name
    from {{ ref('stg_ae_monthly') }}

)

select
    md5(region_name)                                     as region_key,
    region_name,
    replace(replace(initcap(replace(region_name, 'NHS ENGLAND ', '')),
        ' And ', ' and '), ' Of ', ' of ')               as region_short_name
from regions

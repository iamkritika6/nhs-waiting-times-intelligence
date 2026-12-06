{#
  Convert a raw text cell to an integer count.
  - Blank, "-", "*", "..", ":", "." and "N/A" become NULL (unknown), never 0.
  - Thousands separators are removed ("1,234" -> 1234).
  - Anything else that is not a whole number makes the cast fail, so the
    build stops instead of silently loading a wrong value.
  Profiling of all 24 files (analysis/profiling/raw_ae_profile.sql) found no
  such markers today; this handles them if NHS England starts using them.
#}
{% macro to_count(column) -%}
    case
        when nullif(btrim({{ column }}), '') is null then null
        when upper(btrim({{ column }})) in ('-', '*', '..', ':', '.', 'N/A', 'NA') then null
        else replace(btrim({{ column }}), ',', '')::integer
    end
{%- endmacro %}

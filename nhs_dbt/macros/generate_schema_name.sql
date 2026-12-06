{#
  By default dbt names custom schemas "<target schema>_<custom>", e.g.
  "analytics_staging". This override uses the custom name as-is, so the
  database has plain "staging" and "marts" schemas next to "raw".
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}

{#
  The 18 count columns published in every A&E monthly file, in file order.
  One list, reused by the reconciliation tests and analysis queries so they
  can never check a different set of columns by mistake.
#}
{% macro ae_count_columns() -%}
    {{ return([
        'att_type1', 'att_type2', 'att_other',
        'att_booked_type1', 'att_booked_type2', 'att_booked_other',
        'over4h_type1', 'over4h_type2', 'over4h_other',
        'over4h_booked_type1', 'over4h_booked_type2', 'over4h_booked_other',
        'dta_wait_4_12h', 'dta_wait_12h_plus',
        'emerg_adm_ae_type1', 'emerg_adm_ae_type2', 'emerg_adm_ae_other',
        'emerg_adm_other'
    ]) }}
{%- endmacro %}

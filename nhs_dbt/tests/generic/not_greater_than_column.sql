{#
  Fails for rows where this column is larger than another column in the same row,
  e.g. more patients over 4 hours than attendances.
#}
{% test not_greater_than_column(model, column_name, other_column) %}
    select *
    from {{ model }}
    where {{ column_name }} > {{ other_column }}
{% endtest %}

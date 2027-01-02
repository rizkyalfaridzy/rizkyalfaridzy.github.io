{#- Tabel sumber pada versi yang dikunci, supaya semua model membaca isi yang sama. -#}
{% macro terkunci(tabel) -%}
  {%- set versi = var('versi', {}).get(tabel) -%}
  {{ source('perunggu', tabel) }}
  {%- if versi and target.type == 'trino' %} FOR VERSION AS OF {{ versi }}{% endif -%}
{%- endmacro %}

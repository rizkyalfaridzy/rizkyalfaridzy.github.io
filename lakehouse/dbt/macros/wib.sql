{#- Jam di Jakarta. Waktu di tabel disimpan dalam UTC, jadi tanpa ini transaksi dini hari masuk ke tanggal kemarin. -#}
{% macro wib(kolom) -%}
  ({{ kolom }} at time zone 'Asia/Jakarta')
{%- endmacro %}

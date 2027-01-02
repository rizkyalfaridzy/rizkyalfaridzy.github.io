{{ config(
    materialized='incremental',
    incremental_strategy='append',
    properties={'partitioning': "ARRAY['day(waktu)']"} if target.type == 'trino' else {}
) }}

-- Cuma yang baru yang ditambahkan. Dimundurkan satu jam untuk menjemput yang datang terlambat,
-- lalu yang sudah ada dilewati, jadi tidak ada yang tercatat dua kali.
{% set batas %}
coalesce((select max(diterima) from {{ this }}), timestamp '2000-01-01 00:00:00 UTC') - interval '1' hour
{% endset %}
select
    p.id,
    p.waktu,
    p.nasabah,
    coalesce(p.kota, 'Tidak diketahui') as kota,
    p.kanal,
    p.arah,
    p.nominal,
    case when p.arah = 'masuk' then p.nominal else -p.nominal end as perubahan,
    p.keterangan,
    p.asal,
    p.diterima
from {{ terkunci('pembayaran') }} as p
{% if is_incremental() %}
where p.diterima > {{ batas }}
  and p.id not in (select id from {{ this }} where diterima > {{ batas }})
{% endif %}

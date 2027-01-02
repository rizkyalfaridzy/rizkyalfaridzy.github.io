{{ config(
    materialized='incremental',
    incremental_strategy='append',
    properties={'partitioning': "ARRAY['day(waktu)']"} if target.type == 'trino' else {}
) }}

-- Cuma yang baru yang ditambahkan. Dimundurkan sepuluh menit untuk menjemput yang datang terlambat,
-- lalu yang sudah ada dilewati, jadi tidak ada yang tercatat dua kali.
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
where p.diterima > (select max(diterima) - interval '10' minute from {{ this }})
  and p.id not in (
      select id from {{ this }}
      where diterima > (select max(diterima) - interval '10' minute from {{ this }})
  )
{% endif %}

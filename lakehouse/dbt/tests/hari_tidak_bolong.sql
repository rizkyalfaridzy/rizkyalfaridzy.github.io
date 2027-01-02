-- Grafik harian tidak boleh bolong: tiap kota harus punya baris di tiap tanggal.
with tanggal as (select distinct tanggal from {{ ref('saldo_harian') }}),
kota as (select distinct kota from {{ ref('saldo_harian') }})

select t.tanggal, k.kota
from tanggal as t
cross join kota as k
left join {{ ref('saldo_harian') }} as s on s.tanggal = t.tanggal and s.kota = k.kota
where s.kota is null
  and t.tanggal < cast({{ wib('current_timestamp') }} as date)

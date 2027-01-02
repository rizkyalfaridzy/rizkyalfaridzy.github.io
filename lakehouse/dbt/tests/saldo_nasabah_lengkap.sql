-- Saldo semua orang dijumlahkan harus sama dengan saldo semua kota di hari terakhir.
with orang as (select sum(saldo) as total from {{ ref('saldo_nasabah') }}),
kota as (select sum(saldo) as total from {{ ref('saldo_harian') }} where terakhir)

select orang.total as per_orang, kota.total as per_kota
from orang
cross join kota
where orang.total <> kota.total

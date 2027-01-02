-- Saldo tiap nasabah pada tutup buku terakhir.
with gerak as (
    select
        nasabah,
        sum(case when arah = 'masuk' then nominal else 0 end) as masuk,
        sum(case when arah = 'keluar' then nominal else 0 end) as keluar,
        count(*) as transaksi,
        max(waktu) as terakhir
    from {{ ref('transaksi') }}
    group by nasabah
),

batas as (
    select max(diterima) as sampai from {{ ref('transaksi') }}
)

select
    n.nomor,
    n.nama,
    n.kota,
    n.dibuka,
    n.saldo_awal,
    cast(coalesce(g.masuk, 0) as bigint) as masuk,
    cast(coalesce(g.keluar, 0) as bigint) as keluar,
    cast(n.saldo_awal + coalesce(g.masuk, 0) - coalesce(g.keluar, 0) as bigint) as saldo,
    coalesce(g.transaksi, 0) as transaksi,
    g.terakhir,
    b.sampai
from {{ ref('nasabah') }} as n
left join gerak as g on g.nasabah = n.nomor
cross join batas as b

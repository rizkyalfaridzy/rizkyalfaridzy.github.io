-- Saldo akhir tiap hari di tiap kota. Inilah yang dibaca dashboard direksi.
with harian as (
    select
        cast({{ wib('waktu') }} as date) as tanggal,
        nasabah,
        sum(perubahan) as perubahan,
        sum(case when arah = 'masuk' then nominal else 0 end) as masuk,
        sum(case when arah = 'keluar' then nominal else 0 end) as keluar,
        count(*) as transaksi
    from {{ ref('transaksi') }}
    group by 1, 2
),

per_kota as (
    select
        h.tanggal,
        n.kota,
        sum(h.perubahan) as perubahan,
        sum(h.masuk) as masuk,
        sum(h.keluar) as keluar,
        sum(h.transaksi) as transaksi,
        count(*) as nasabah_aktif
    from harian as h
    inner join {{ ref('nasabah') }} as n on n.nomor = h.nasabah
    group by 1, 2
),

awal as (
    select kota, sum(saldo_awal) as saldo_awal, count(*) as nasabah
    from {{ ref('nasabah') }}
    group by kota
)

select
    p.tanggal,
    p.kota,
    cast(p.masuk as bigint) as masuk,
    cast(p.keluar as bigint) as keluar,
    cast(a.saldo_awal + sum(p.perubahan) over (
        partition by p.kota order by p.tanggal rows between unbounded preceding and current row
    ) as bigint) as saldo,
    cast(p.transaksi as bigint) as transaksi,
    p.nasabah_aktif,
    a.nasabah,
    p.tanggal = max(p.tanggal) over () as terakhir,
    -- hari ini masih berjalan, jadi jangan dibandingkan dengan hari yang sudah penuh
    p.tanggal < cast({{ wib('current_timestamp') }} as date) as lengkap
from per_kota as p
inner join awal as a on a.kota = p.kota

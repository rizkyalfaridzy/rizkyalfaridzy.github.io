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
),

-- Kota yang sedang sepi tetap punya saldo, jadi tiap kota dapat baris di tiap tanggal.
kalender as (
    select t.tanggal, a.kota, a.saldo_awal, a.nasabah
    from (select distinct tanggal from harian) as t
    cross join awal as a
)

select
    k.tanggal,
    k.kota,
    cast(coalesce(p.masuk, 0) as bigint) as masuk,
    cast(coalesce(p.keluar, 0) as bigint) as keluar,
    cast(k.saldo_awal + sum(coalesce(p.perubahan, 0)) over (
        partition by k.kota order by k.tanggal rows between unbounded preceding and current row
    ) as bigint) as saldo,
    cast(coalesce(p.transaksi, 0) as bigint) as transaksi,
    coalesce(p.nasabah_aktif, 0) as nasabah_aktif,
    k.nasabah,
    k.tanggal = max(k.tanggal) over () as terakhir,
    -- hari ini masih berjalan, jadi jangan dibandingkan dengan hari yang sudah penuh
    k.tanggal < cast({{ wib('current_timestamp') }} as date) as lengkap
from kalender as k
left join per_kota as p on p.tanggal = k.tanggal and p.kota = k.kota

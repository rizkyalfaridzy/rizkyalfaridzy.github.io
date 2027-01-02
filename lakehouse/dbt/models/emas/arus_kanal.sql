-- Uang masuk dan keluar tiap jam, dipisah per kanal.
select
    date_trunc('hour', waktu) as jam,
    kota,
    kanal,
    cast(sum(case when arah = 'masuk' then nominal else 0 end) as bigint) as masuk,
    cast(sum(case when arah = 'keluar' then nominal else 0 end) as bigint) as keluar,
    count(*) as transaksi
from {{ ref('transaksi') }}
group by 1, 2, 3

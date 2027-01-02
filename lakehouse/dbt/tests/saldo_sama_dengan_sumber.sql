-- Jumlah uang setelah dibersihkan harus sama persis dengan hitungan langsung dari data mentah.
-- Dijalankan sebelum laporan dibuat. Kalau selisih satu rupiah saja, laporannya tidak disentuh
-- dan dashboard tetap menampilkan angka terakhir yang benar.
with hasil as (
    select
        (select sum(saldo_awal) from {{ ref('nasabah') }})
        + (select sum(perubahan) from {{ ref('transaksi') }}) as total
),

sumber as (
    select
        (select sum(saldo_awal) from {{ terkunci('nasabah') }})
        + (select sum(case when arah = 'masuk' then nominal else -nominal end)
           from {{ terkunci('pembayaran') }}) as total
)

select sumber.total as sumber, hasil.total as hasil
from sumber
cross join hasil
where sumber.total <> hasil.total
   or sumber.total is null
   or hasil.total is null

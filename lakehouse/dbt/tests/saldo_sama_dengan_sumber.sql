-- Total saldo di laporan harus sama persis dengan hitungan langsung dari data mentah.
-- Kalau query ini mengembalikan satu baris saja, tutup bukunya dianggap gagal.
with laporan as (
    select sum(saldo) as total from {{ ref('saldo_nasabah') }}
),

sumber as (
    select
        (select sum(saldo_awal) from {{ terkunci('nasabah') }})
        + (select sum(case when arah = 'masuk' then nominal else -nominal end)
           from {{ terkunci('pembayaran') }}) as total
)

select sumber.total as sumber, laporan.total as hasil
from sumber
cross join laporan
where sumber.total <> laporan.total
   or sumber.total is null
   or laporan.total is null

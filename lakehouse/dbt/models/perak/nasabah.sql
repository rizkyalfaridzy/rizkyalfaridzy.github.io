-- Satu orang satu baris.
select
    nomor,
    trim(nama) as nama,
    kota,
    dibuka,
    saldo_awal
from {{ terkunci('nasabah') }}

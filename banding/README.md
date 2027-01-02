# Kejadian yang sama di tempat yang berbeda

Di [situsnya](https://rizkyalfaridzy.github.io/#dermaga) ada tujuh kejadian yang biasa menimpa data perusahaan, misalnya listrik mati atau salah hapus. Di sini kejadian yang sama dijalankan sungguhan di PostgreSQL 19, ClickHouse 26.12, DuckDB 2.0, dan tabel Iceberg versi 3 yang ditulis Spark.

Servernya benar-benar dimatikan paksa di tengah pekerjaan, tabelnya benar-benar dihapus, dan semua angkanya diukur. Sesudah itu tabel Iceberg-nya dibaca bersama oleh Spark, DuckDB, dan ClickHouse untuk memastikan totalnya sama.

```bash
./jalan.sh
```

Butuh Docker, Python 3.12 ke atas, dan Java 17 atau 21. Sekali jalan sekitar sepuluh menit.

| Berkas | Isinya |
|---|---|
| `uji.py` | PostgreSQL, ClickHouse, dan DuckDB |
| `lakehouse.py` | Iceberg lewat Spark |
| `hasil.json` | Hasil mentahnya |
| `halaman.py` | Mengubah hasil itu menjadi tabel di situsnya |

Netezza tidak ikut dijalankan karena berbayar. Keterangannya di situs diambil dari dokumentasi IBM, dan tautannya ada di `halaman.py`.

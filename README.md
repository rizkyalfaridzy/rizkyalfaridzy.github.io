# Rumah untuk data

Portofolio Rizky Alfaridzy, data engineer: https://rizkyalfaridzy.github.io

Ceritanya sebuah rumah di tepi danau. Pengunjung menitipkan uang mainan, lalu mencoba menghilangkannya dengan tujuh cara. Tabel yang menyimpan uangnya sungguhan: format Apache Iceberg, hidup di memori browser, dan bisa dibuka alat lain.

Ada tiga cara melihatnya, dari yang paling ringan:

1. **Halaman depannya.** Cukup dibuka.
2. **[Meja kerjanya](https://rizkyalfaridzy.github.io/#meja).** dbt, PySpark, dan DuckDB jalan di browser, tanpa memasang apa pun.
3. **[Rumah lengkapnya](lakehouse/README.md).** Kafka, Flink, Spark, Airflow, Trino, ClickHouse, Superset, Keycloak, dan yang lain menyala bersama.

[![Buka di GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/rizkyalfaridzy/rizkyalfaridzy.github.io?quickstart=1)

| Folder | Isinya |
|---|---|
| `mesin/film.js` | Gambar danau yang cahayanya bisa diubah jam demi jam |
| `mesin/gudang.js` | Tabel Iceberg di browser, memakai pustaka icebird |
| `mesin/lab.js` | Tujuh percobaan, masing-masing dikerjakan di folder biasa dan di Iceberg |
| `mesin/denah.js` | Arsitektur semua alat |
| `meja/` | dbt dan PySpark yang jalan di browser, memakai rumus yang sama dengan `lakehouse/dbt` |
| `ramal/` | Model uang tunai, kartu dicuri, dan panen sawit dalam bentuk yang bisa dihitung browser |
| `lakehouse/` | Rumah lengkapnya |
| `bank/`, `tol/` | Sebelas dashboard |

Semua nama, kota, dan angka di sini karangan.

# Portofolio Rizky Alfaridzy

Data & AI Platform Engineer. Situsnya: https://rizkyalfaridzy.github.io

Di situs itu pengunjung menitipkan uang mainan, lalu mencoba tujuh kejadian yang biasa menimpa data perusahaan: pekerjaan yang gagal di tengah jalan, salah hapus, salah ketik, dan seterusnya. Tabel yang menyimpan uangnya sungguhan. Formatnya Apache Iceberg, jalan di memori browser, dan bisa dibuka alat lain.

Ada tiga cara mencobanya, dari yang paling ringan:

1. **Buka situsnya.** Tidak perlu apa-apa.
2. **[Coba alatnya di browser](https://rizkyalfaridzy.github.io/#meja).** dbt, PySpark, dan DuckDB jalan langsung di halamannya.
3. **[Jalankan sistem lengkapnya](lakehouse/README.md).** Kafka, Flink, Spark, Airflow, Trino, ClickHouse, Superset, Keycloak, dan yang lain, semuanya menyala bersama.

[![Buka di GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/rizkyalfaridzy/rizkyalfaridzy.github.io?quickstart=1)

| Folder | Isinya |
|---|---|
| `lakehouse/` | Sistem lengkapnya |
| `meja/` | dbt dan PySpark yang jalan di browser, dengan rumus yang sama seperti `lakehouse/dbt` |
| `ramal/` | Model uang tunai, kartu curian, dan panen sawit, dalam bentuk yang bisa dihitung browser |
| `mesin/gudang.js` | Tabel Iceberg di browser, memakai pustaka icebird |
| `mesin/lab.js` | Tujuh kejadian tadi, masing-masing dijalankan di folder biasa dan di Iceberg |
| `kamera/` | Video yang dibuat dengan Blender, model AI yang membacanya, dan cara membuat keduanya |
| `banding/` | Kejadian yang sama, dijalankan sungguhan di DuckDB, ClickHouse, PostgreSQL, dan Iceberg |
| `mesin/denah.js` | Gambar dan penjelasan tiap alat |
| `mesin/film.js` | Gambar danau yang cahayanya berubah sesuai jam |
| `bank/`, `tol/` | Sebelas dashboard |

Semua nama, kota, dan angkanya karangan.

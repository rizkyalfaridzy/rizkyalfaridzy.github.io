# Sistem lengkapnya

[![Lakehouse](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/lakehouse.yml/badge.svg?branch=main)](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/lakehouse.yml)
[![Jenkins](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/bengkel.yml/badge.svg?branch=main)](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/bengkel.yml)

Lakehouse lengkap yang bisa dijalankan siapa saja. Satu pembayaran masuk lewat Kafka, diperiksa Flink, disimpan di tabel Iceberg di NAS, dihitung dbt, lalu muncul di dashboard. Semua alatnya asli, sedangkan nama orang, rekening, dan angkanya karangan.

## Cara menjalankannya

**Di browser.** Tidak perlu memasang apa pun, cukup punya akun GitHub.

[![Buka di GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/rizkyalfaridzy/rizkyalfaridzy.github.io?quickstart=1)

Pertama kali butuh sekitar sepuluh menit, karena semua alatnya diunduh dulu. Setelah selesai, terminalnya menampilkan alamat, kata sandi, dan tiga akun untuk masuk. Ini memakai jatah gratis akun GitHub Anda sendiri, kira-kira 30 jam sebulan untuk ukuran mesin yang dipakai (4 inti, 16 GB). Kalau sudah selesai, hapus codespace-nya supaya jatahnya tidak terpakai terus.

**Di laptop.** Butuh Docker dan memori 16 GB.

```bash
git clone --depth 1 https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io rumah
cd rumah/lakehouse
./jalan.sh nyala
```

| Akun | Perannya | Yang bisa dibuka |
|---|---|---|
| budi | teller di Bandung | mencari saldo, menerima setoran, dan dashboard cabangnya sendiri |
| sari | analis | total semua kota dan semua dashboard, tapi nama nasabah disamarkan |
| dewi | admin data | semuanya, termasuk halaman uji coba, Flink, Spark, dan Trino |

Kata sandinya dibuat acak waktu pertama kali dijalankan. Untuk melihatnya lagi, ketik `./jalan.sh akun`.

## Yang bisa dicoba

| Di mana | Apa |
|---|---|
| Loket | Masuk sebagai budi, terima satu setoran, lalu ikuti uangnya dari database sampai masuk laporan |
| Uji coba | Masuk sebagai dewi, hapus isi tabelnya lalu kembalikan, lihat isinya beberapa menit yang lalu, atau baca tabel yang sama dari Trino, Spark, dan ClickHouse |
| Dashboard | Masuk sebagai budi, lalu sebagai sari, dan bandingkan angkanya. Dashboardnya sama, tapi hak aksesnya berbeda |
| `./jalan.sh matikan kafka` | Matikan satu alat, terima setoran lagi, lalu ketik `./jalan.sh hidupkan kafka`. Setorannya tetap sampai |
| `./jalan.sh ganggu` | Mematikan alatnya satu per satu secara otomatis, lalu memeriksa apakah ada transaksi yang hilang atau dobel |
| `./jalan.sh ai` | Asisten yang menjawab pertanyaan tentang isi dashboard, lewat MCP Superset |
| `./jalan.sh belajar` | Melatih tiga model: uang tunai bank, kartu curian, dan panen sawit. Model yang tidak lebih baik dari cara biasa tidak dipakai |
| `./jalan.sh video` | AI membaca dua video di NAS, yaitu drone kebun sawit dan kamera antrean bank. Hasilnya masuk ke tabel Iceberg, dan setiap barisnya bisa dibuka lagi videonya di halaman Video |
| `./jalan.sh bengkel` | Menyalakan Jenkins dan Kubernetes. Pilih satu kesalahan, lalu lihat di tahap mana kesalahannya ketahuan |
| `./jalan.sh terowongan` | Mencoba masuk sebagai admin lewat WireGuard, dan memastikan yang lain tidak bisa |
| `./jalan.sh sql trino` | Menulis SQL langsung. Ada juga `spark`, `clickhouse`, dan `postgres` |

### Model untuk asisten AI

| Perintah | Modelnya | Kapan dipakai |
|---|---|---|
| `./jalan.sh ai lokal` | Gemma 4 E4B, jalan di komputer itu sendiri, 4,6 GB | Kalau datanya tidak boleh dikirim ke luar |
| `./jalan.sh ai gemini` | Gemini Helium dari Google | Kalau mau jawaban yang lebih baik dan lebih cepat |

Gemini gratis, tapi perlu kunci dari [Google AI Studio](https://aistudio.google.com/apikey). Yang dikirim ke sana cuma pertanyaan dan ringkasan angkanya. Google boleh memakai isi kiriman versi gratis untuk memperbaiki produknya, jadi jangan dipakai untuk data sungguhan.

Di kedua pilihan itu, yang menghitung angkanya tetap program biasa. Modelnya cuma menulis kalimatnya, dan setiap angka di jawabannya dicocokkan lagi dengan data.

## Alurnya

```mermaid
flowchart LR
  loket[Loket<br>Vue, FastAPI] --> pg[(PostgreSQL)]
  pg --> kafka
  hp[HP, ATM, QRIS] --> kafka{{Kafka}}
  kafka --> flink[Flink<br>periksa, buang dobel]
  flink --> ice[(Iceberg di NAS)]
  flink --> ch[(ClickHouse)]
  nas[Berkas harian di NAS] --> spark[Spark<br>impor, rapikan] --> ice
  ice --> trino[Trino] <--> dbt[dbt<br>hitung, tes]
  airflow[Airflow] -.menjadwalkan.-> spark & dbt
  trino --> superset[Superset]
  ch --> superset
  superset --> mcp[MCP] --> ai[Asisten AI]
  airflow -.melatih.-> model[LightGBM, MLflow] --> ice
```

| Folder | Isinya |
|---|---|
| `pembayaran/` | Pembuat transaksi contoh dan berkas harian di NAS |
| `flink/` | Pemeriksa transaksi, ditulis dengan Flink SQL |
| `gudang/`, `dbt/` | Bentuk tabel, semua rumus laporan, dan tesnya |
| `airflow/` | Jadwal: impor berkas, tutup buku, perawatan tabel, backup, dan pelatihan model |
| `trino/`, `clickhouse/`, `spark/` | Tiga mesin yang membaca data yang sama |
| `superset/` | Dashboard yang ditulis sebagai kode, termasuk hak aksesnya |
| `loket/` | Aplikasi teller, halaman uji coba, dan asisten AI |
| `model/` | Model bahasa untuk asisten |
| `ml/`, `mlflow/` | Tiga model perkiraan, yang juga dipakai di [situsnya](https://rizkyalfaridzy.github.io/#ramal), dan catatan semua percobaannya |
| `keycloak/`, `penjaga/`, `nginx/`, `sertifikat/`, `jaringan/` | Login, pintu masuk, sertifikat, dan aturan jaringan |
| `jenkins/`, `kubernetes/`, `Jenkinsfile` | Pemeriksaan dan rilis otomatis |
| `cadangan/` | Backup harian, salinan terenkripsi, dan uji pemulihannya |
| `uji/` | Semua pemeriksaan otomatis |

## Keamanannya

| Yang dijaga | Caranya |
|---|---|
| Login | Satu kali untuk semua alat, lewat Keycloak. Bisa disambungkan ke Active Directory |
| Hak akses | Per peran, sampai ke kolom dan baris: peran di token, aturan Trino, RLS di Superset, pemeriksaan di FastAPI |
| Jalur data | Semuanya lewat HTTPS: Nginx, TLS 1.2 ke atas, sertifikat dari CA internal |
| Jaringan | Cuma satu pintu dari luar: tiga jaringan Docker, NetworkPolicy di Kubernetes, nftables di server |
| Admin dari jauh | Lewat WireGuard, dan cuma bisa ke alamat yang didaftarkan |
| Komponen yang dipakai | Diperiksa pip-audit dan Trivy sebelum dipasang |
| Aplikasi yang sudah jadi | Dicoba diserang OWASP ZAP di tempat uji |
| Kata sandi | Dibuat acak waktu pertama dijalankan, tidak ada yang disimpan di Git |
| Backup | Salinan di NAS, salinan terenkripsi untuk disimpan di luar jaringan, dan rutin dicoba dipulihkan |
| Riwayat akses | Siapa membuka data apa selalu tercatat di PostgreSQL |

## Memeriksanya sendiri

```bash
./jalan.sh cek
./jalan.sh ganggu
```

`cek` masuk dengan ketiga akun, memeriksa halaman mana yang boleh dibuka siapa, mengikuti satu setoran sampai ke laporan, dan menjalankan semua percobaan di halaman uji coba. `ganggu` mematikan alatnya satu per satu. Keduanya juga dijalankan GitHub setiap kali kodenya berubah.

## Yang sengaja dibuat kecil

Asisten, pelatihan model, dan Jenkins tidak ikut menyala dari awal. Di mesin 16 GB, nyalakan satu per satu, karena kalau ketiganya sekaligus memorinya tidak cukup.

Supaya muat di satu komputer, Kafka cuma satu broker, Trino dan Kubernetes satu node, dan PostgreSQL tanpa cadangan yang siap menggantikan. Di kantor sungguhan, Kafka paling sedikit tiga, PostgreSQL punya pengganti, NAS-nya perangkat terpisah, dan Jenkins tidak satu mesin dengan aplikasinya. Kodenya tetap sama, yang bertambah cuma jumlah mesinnya.

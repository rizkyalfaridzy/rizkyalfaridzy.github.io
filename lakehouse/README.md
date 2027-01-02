# Rumah data

[![Alurnya](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/lakehouse.yml/badge.svg?branch=main)](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/lakehouse.yml)
[![Bengkelnya](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/bengkel.yml/badge.svg?branch=main)](https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io/actions/workflows/bengkel.yml)

Lakehouse lengkap yang bisa dinyalakan siapa saja. Satu pembayaran masuk lewat Kafka, diperiksa Flink, disimpan di tabel Iceberg di atas NAS, dihitung dbt, lalu muncul di dashboard. Semua alatnya asli. Orang, rekening, dan angkanya karangan.

## Menyalakannya

**Di browser.** Tidak perlu memasang apa pun, cukup punya akun GitHub.

[![Buka di GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/rizkyalfaridzy/rizkyalfaridzy.github.io?quickstart=1)

Yang pertama kali butuh sekitar sepuluh menit karena semua alatnya diambil dulu. Sesudah itu terminalnya menampilkan alamat, kata sandi, dan tiga akun. Mesinnya 4 inti dan 16 GB, memakai jatah gratis akun GitHub Anda sendiri, yaitu 120 jam-inti sebulan atau sekitar 30 jam untuk ukuran ini. Kalau sudah selesai, hapus codespace-nya supaya jatahnya tidak terpakai.

**Di laptop.** Butuh Docker dan memori 16 GB.

```bash
git clone --depth 1 https://github.com/rizkyalfaridzy/rizkyalfaridzy.github.io rumah
cd rumah/lakehouse
./jalan.sh nyala
```

| Akun | Perannya | Yang bisa dibuka |
|---|---|---|
| budi | teller di Bandung | mencari saldo, menerima setoran, dashboard cabangnya sendiri |
| sari | analis | total semua kota, semua dashboard, nama nasabah disamarkan |
| dewi | admin data | semuanya, termasuk ruang coba, Flink, Spark, dan Trino |

Kata sandinya dibuat acak waktu pertama menyala. Lihat lagi dengan `./jalan.sh akun`.

## Yang bisa dicoba

| Di mana | Apa |
|---|---|
| Loket | Masuk sebagai budi, terima satu setoran, lalu ikuti perjalanannya sampai ke laporan |
| Ruang coba | Masuk sebagai dewi: hapus tabelnya lalu kembalikan, lihat isinya jam tadi, coba perubahan di cabang, buka tabel yang sama dari Trino, Spark, dan ClickHouse |
| Dashboard | Masuk sebagai budi lalu sari, dan bandingkan angkanya. Dashboard-nya sama, hak aksesnya yang berbeda |
| `./jalan.sh ganggu` | Mematikan Kafka dan Flink waktu sedang dipakai, lalu menghitung apakah ada uang yang hilang |
| `./jalan.sh ai` | Asisten yang membaca dashboard lewat MCP. Modelnya jalan di sini juga, jadi datanya tidak ke mana-mana |
| `./jalan.sh belajar` | Melatih tiga model: uang tunai bank, kartu yang dicuri, dan panen sawit. Yang kalah dari tebakan sederhana tidak dipasang |
| `./jalan.sh bengkel` | Jenkins dan Kubernetes. Pilih satu kerusakan, lalu lihat tahap mana yang menangkapnya |
| `./jalan.sh terowongan` | Admin masuk lewat WireGuard, yang lain tidak bisa |
| `./jalan.sh sql trino` | Bertanya langsung dengan SQL. Ada juga `spark`, `clickhouse`, dan `postgres` |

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
  airflow[Airflow] -.menyuruh.-> spark & dbt
  trino --> superset[Superset]
  ch --> superset
  superset --> mcp[MCP] --> ai[Asisten AI lokal]
  airflow -.melatih.-> model[LightGBM, MLflow] --> ice
```

| Folder | Isinya |
|---|---|
| `pembayaran/` | Pembuat transaksi karangan dan berkas harian di NAS |
| `flink/` | Pemeriksa transaksi, ditulis dengan Flink SQL |
| `gudang/`, `dbt/` | Bentuk tabel dan semua rumus laporan beserta tesnya |
| `airflow/` | Jadwal: impor berkas, tutup buku, perawatan tabel, cadangan |
| `trino/`, `clickhouse/`, `spark/` | Tiga mesin yang membaca data yang sama |
| `superset/` | Dashboard sebagai kode, termasuk siapa boleh melihat apa |
| `loket/` | Aplikasi teller dan ruang coba |
| `model/` | Model bahasa untuk asisten |
| `ml/`, `mlflow/` | Tiga model peramal, juga dipakai di [halaman depan](https://rizkyalfaridzy.github.io/#ramal), dan catatan semua percobaannya |
| `keycloak/`, `penjaga/`, `nginx/`, `sertifikat/`, `jaringan/` | Pintu, kunci, dan pagarnya |
| `jenkins/`, `kubernetes/`, `Jenkinsfile` | Jalur naik ke produksi |
| `cadangan/` | Salinan harian, salinan terkunci, dan uji pulih |
| `uji/` | Semua pemeriksaan otomatis |

## Pengamannya

| Apa | Dengan apa |
|---|---|
| Satu kali login untuk semua alat | Keycloak, bisa disambungkan ke Active Directory |
| Hak per peran, sampai ke kolom dan baris | Peran di token, aturan Trino, RLS Superset, pemeriksaan di FastAPI |
| Semua lewat HTTPS | Nginx, TLS 1.2 ke atas, sertifikat dari CA internal |
| Dari luar cuma satu pintu | Tiga jaringan Docker, NetworkPolicy di Kubernetes, nftables di server |
| Admin masuk dari jauh | WireGuard, dan cuma ke alamat yang disebut |
| Bahan diperiksa sebelum dipasang | pip-audit, Trivy untuk image, kunci, dan setelan |
| Hasil jadinya diserang dulu | OWASP ZAP di tempat uji |
| Kata sandi tidak ada di Git | Dibuat acak waktu pertama menyala |
| Cadangan yang tidak bisa disandera | Salinan di NAS, salinan terkunci untuk disimpan offline, dan uji pulih |
| Siapa melihat apa selalu tercatat | Catatan akses di PostgreSQL |

## Cara membuktikannya

```bash
./jalan.sh cek
./jalan.sh ganggu
```

`cek` masuk sebagai ketiga akun, memeriksa pintu mana yang terbuka untuk siapa, mengikuti satu setoran sampai ke laporan, dan menjalankan semua percobaan. `ganggu` mematikan alatnya satu per satu. Keduanya juga dijalankan GitHub setiap kali kodenya berubah.

## Yang sengaja dibuat kecil

Asisten, model, dan bengkel tidak ikut menyala dari awal. Di mesin 16 GB nyalakan satu per satu, karena ketiganya sekaligus tidak muat.

Supaya muat di satu komputer, Kafka cuma satu broker, Trino dan Kubernetes satu node, dan PostgreSQL tanpa replika. Di kantor sungguhan Kafka paling sedikit tiga, PostgreSQL punya replika yang siap naik, NAS-nya perangkat terpisah, dan Jenkins tidak menumpang di mesin yang sama dengan aplikasinya. Kodenya tidak berubah, yang bertambah jumlah mesinnya.

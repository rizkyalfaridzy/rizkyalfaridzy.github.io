"""
Tujuh kelebihan lakehouse, masing-masing beberapa langkah SQL yang benar-benar dijalankan.

Tanda {versi} dan {lokasi} diisi waktu dijalankan, dari catatan tabelnya sendiri.

author: Rizky Alfaridzy
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Langkah:
    judul: str
    alat: str
    sql: str
    artinya: str = ""
    harus_gagal: bool = False


@dataclass(frozen=True)
class Percobaan:
    kode: str
    judul: str
    istilah: str
    cerita: str
    langkah: list[Langkah] = field(default_factory=list)


ISI = "SELECT count(*) AS nasabah, sum(saldo) AS total FROM coba.saldo"

PERCOBAAN = [
    Percobaan(
        "waktu", "Kembali ke jam tadi", "time travel",
        "Auditor bertanya isi tabel tiga menit yang lalu. Transaksinya terus bertambah, tapi isi yang lama tetap bisa dibaca persis.",
        [
            Langkah("Isi sekarang", "Trino", "SELECT count(*) AS transaksi, sum(nominal) AS rupiah\nFROM perunggu.pembayaran"),
            Langkah("Isi tiga menit lalu", "Trino",
                    "SELECT count(*) AS transaksi, sum(nominal) AS rupiah\nFROM perunggu.pembayaran\n"
                    "FOR TIMESTAMP AS OF current_timestamp - INTERVAL '3' MINUTE",
                    "Angkanya lebih kecil, dan akan tetap segitu kalau ditanya untuk jam yang sama."),
            Langkah("Versi yang tersimpan", "Trino",
                    "SELECT format_datetime(committed_at AT TIME ZONE 'Asia/Jakarta', 'HH:mm:ss') AS jam,\n"
                    "       element_at(summary, 'engine-name') AS ditulis, element_at(summary, 'added-records') AS baris_baru, snapshot_id AS versi\n"
                    "FROM perunggu.\"pembayaran$snapshots\"\nORDER BY committed_at DESC LIMIT 8",
                    "Flink membuat satu versi baru tiap sepuluh detik."),
        ],
    ),
    Percobaan(
        "balik", "Salah hapus", "rollback",
        "Seseorang menghapus semua nasabah Jakarta. Di database biasa, ini malam yang panjang.",
        [
            Langkah("Siapkan tabelnya", "Trino",
                    "CREATE OR REPLACE TABLE coba.saldo AS\nSELECT nomor, nama, kota, saldo FROM emas.saldo_nasabah"),
            Langkah("Hapus Jakarta", "Trino", "DELETE FROM coba.saldo WHERE kota = 'Jakarta'"),
            Langkah("Yang tersisa", "Trino", ISI, "Seperempat lebih nasabahnya hilang."),
            Langkah("Kembalikan", "Trino", "ALTER TABLE coba.saldo EXECUTE rollback_to_snapshot(snapshot_id => {versi})",
                    "Tidak ada berkas yang disalin. Katalognya cuma diminta menunjuk ke versi sebelumnya."),
            Langkah("Periksa lagi", "Trino", ISI, "Lengkap lagi."),
        ],
    ),
    Percobaan(
        "cabang", "Coba tanpa menyentuh yang asli", "branch",
        "Atasan ingin tahu dampaknya kalau semua saldo naik 10 persen. Hitung di cabang, baru digabung kalau sudah yakin. "
        "Kalau tabelnya belum ada, jalankan dulu langkah pertama di Salah hapus.",
        [
            Langkah("Buat cabang", "Spark", "ALTER TABLE rumah.coba.saldo CREATE OR REPLACE BRANCH uji"),
            Langkah("Naikkan di cabang", "Spark", "UPDATE rumah.coba.saldo.branch_uji SET saldo = saldo + saldo DIV 10"),
            Langkah("Bandingkan", "Trino",
                    "SELECT 'yang dilihat orang' AS tempat, sum(saldo) AS total FROM coba.saldo\nUNION ALL\n"
                    "SELECT 'cabang uji', sum(saldo) FROM coba.saldo FOR VERSION AS OF 'uji'",
                    "Cabangnya ditulis Spark, dibaca Trino. Yang asli belum berubah."),
            Langkah("Gabungkan", "Spark", "CALL rumah.system.fast_forward('coba.saldo', 'main', 'uji')",
                    "Semua orang pindah ke angka baru dalam satu langkah."),
            Langkah("Periksa", "Trino", ISI),
        ],
    ),
    Percobaan(
        "acid", "Gagal di tengah jalan", "transaksi aman (ACID)",
        "Penulisannya sengaja dibuat gagal di baris-baris terakhir, setelah sebagian besar data tertulis.",
        [
            Langkah("Sebelum", "Trino", ISI),
            Langkah("Tulis, lalu gagal", "Trino",
                    "INSERT INTO coba.saldo (nomor, nama, kota, saldo)\n"
                    "SELECT nomor, nama, kota, saldo / CASE WHEN nomor = '1019990' THEN 0 ELSE 1 END\nFROM emas.saldo_nasabah",
                    "Gagal, seperti yang direncanakan.", harus_gagal=True),
            Langkah("Sesudah", "Trino", ISI,
                    "Sama persis dengan sebelumnya. Berkas yang sudah terlanjur tertulis tidak pernah dicatat, jadi tidak pernah ada."),
        ],
    ),
    Percobaan(
        "ubah", "Satu baris salah", "update dan delete",
        "Satu nasabah salah kota. Di kumpulan berkas biasa, satu berkas penuh harus ditulis ulang.",
        [
            Langkah("Betulkan satu orang", "Trino", "UPDATE coba.saldo SET kota = 'Bandung' WHERE nomor = '1000007'"),
            Langkah("Lihat hasilnya", "Trino", "SELECT nomor, nama, kota, saldo FROM coba.saldo WHERE nomor = '1000007'"),
            Langkah("Apa yang ditulis", "Trino",
                    "SELECT CASE content WHEN 0 THEN 'data' ELSE 'catatan hapus' END AS jenis,\n"
                    "       count(*) AS berkas, sum(record_count) AS baris, sum(file_size_in_bytes) AS byte\n"
                    "FROM coba.\"saldo$files\" GROUP BY 1",
                    "Berkas besarnya tidak disentuh. Yang ditambahkan cuma satu baris baru "
                    "dan satu catatan bahwa baris lamanya sudah tidak berlaku."),
        ],
    ),
    Percobaan(
        "kolom", "Tambah kolom di tabel yang sedang dipakai", "schema evolution",
        "Bagian pemasaran minta kolom telepon. Tabelnya jutaan baris dan sedang dibuka banyak orang.",
        [
            Langkah("Tambah kolom", "Trino", "ALTER TABLE coba.saldo ADD COLUMN IF NOT EXISTS telepon varchar"),
            Langkah("Baca baris lama", "Trino", "SELECT nomor, nama, saldo, telepon FROM coba.saldo ORDER BY nomor LIMIT 3",
                    "Baris lama langsung punya kolomnya, isinya kosong."),
            Langkah("Berkas yang ditulis ulang", "Trino",
                    "SELECT operation AS pekerjaan, element_at(summary, 'added-data-files') AS berkas_baru\n"
                    "FROM coba.\"saldo$snapshots\" ORDER BY committed_at DESC LIMIT 1",
                    "Versi terakhirnya masih versi sebelum kolom ditambah. Tidak ada satu pun berkas yang ditulis ulang."),
        ],
    ),
    Percobaan(
        "alat", "Satu data, tiga alat", "format terbuka",
        "Pertanyaan yang sama ditanyakan ke tiga mesin yang berbeda. Mereka membuka berkas yang sama di NAS, tanpa menyalin.",
        [
            Langkah("Trino", "Trino", ISI),
            Langkah("Spark", "Spark", "SELECT count(*) AS nasabah, sum(saldo) AS total FROM rumah.coba.saldo"),
            Langkah("ClickHouse", "ClickHouse", "SELECT count() AS nasabah, sum(saldo) AS total\nFROM icebergLocal('{lokasi}')",
                    "Tiga alat, satu jawaban."),
            Langkah("Siapa saja yang pernah menulis", "Trino",
                    "SELECT element_at(summary, 'engine-name') AS alat, operation AS pekerjaan, count(*) AS kali\n"
                    "FROM perunggu.\"pembayaran$snapshots\" GROUP BY 1, 2 ORDER BY kali DESC",
                    "Flink menambah, Spark mengimpor dan merapikan, Trino membaca."),
        ],
    ),
]
MENURUT_KODE = {p.kode: p for p in PERCOBAAN}

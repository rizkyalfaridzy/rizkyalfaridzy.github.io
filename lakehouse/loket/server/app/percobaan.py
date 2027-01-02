"""
Tujuh kelebihan lakehouse, masing-masing beberapa langkah SQL yang benar-benar dijalankan.

Tanda {versi}, {tadi}, dan {lokasi} diisi waktu dijalankan, dari catatan tabelnya sendiri.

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
        "waktu", "Melihat data yang lalu", "time travel",
        "Auditor menanyakan isi tabel beberapa menit yang lalu. Transaksinya terus bertambah, tapi isi yang lama tetap bisa dibaca.",
        [
            Langkah("Isi sekarang", "Trino", "SELECT count(*) AS transaksi, sum(nominal) AS rupiah\nFROM perunggu.pembayaran"),
            Langkah("Isi beberapa menit lalu", "Trino",
                    "SELECT count(*) AS transaksi, sum(nominal) AS rupiah\nFROM perunggu.pembayaran\n"
                    "FOR TIMESTAMP AS OF {tadi}",
                    "Angkanya lebih kecil, dan tetap sama walaupun ditanyakan lagi nanti."),
            Langkah("Versi yang tersimpan", "Trino",
                    "SELECT format_datetime(committed_at AT TIME ZONE 'Asia/Jakarta', 'HH:mm:ss') AS jam,\n"
                    "       element_at(summary, 'engine-name') AS ditulis, element_at(summary, 'added-records') AS baris_baru, snapshot_id AS versi\n"
                    "FROM perunggu.\"pembayaran$snapshots\"\nORDER BY committed_at DESC LIMIT 8",
                    "Flink membuat satu versi baru tiap sepuluh detik."),
        ],
    ),
    Percobaan(
        "balik", "Salah hapus", "rollback",
        "Ada yang tidak sengaja menghapus semua nasabah Jakarta. Kita lihat bisa dikembalikan atau tidak.",
        [
            Langkah("Siapkan tabelnya", "Trino",
                    "CREATE OR REPLACE TABLE coba.saldo AS\nSELECT nomor, nama, kota, saldo FROM emas.saldo_nasabah"),
            Langkah("Hapus Jakarta", "Trino", "DELETE FROM coba.saldo WHERE kota = 'Jakarta'"),
            Langkah("Yang tersisa", "Trino", ISI, "Seperempat lebih nasabahnya hilang."),
            Langkah("Kembalikan", "Trino", "ALTER TABLE coba.saldo EXECUTE rollback_to_snapshot(snapshot_id => {versi})",
                    "Tidak ada berkas yang disalin. Tabelnya cukup diarahkan ke versi sebelumnya."),
            Langkah("Periksa lagi", "Trino", ISI, "Semua nasabahnya kembali."),
        ],
    ),
    Percobaan(
        "cabang", "Mencoba perubahan dulu", "branch",
        "Biaya admin mau dinaikkan dari Rp10.000 jadi Rp15.000. Kita coba dulu di branch, yaitu salinan untuk percobaan, "
        "lalu digabung kalau sudah yakin. Kalau tabelnya belum ada, jalankan dulu langkah pertama di Salah hapus.",
        [
            Langkah("Buat branch", "Spark", "ALTER TABLE rumah.coba.saldo CREATE OR REPLACE BRANCH uji"),
            Langkah("Potong biayanya di branch", "Spark", "UPDATE rumah.coba.saldo.branch_uji SET saldo = saldo - 15000"),
            Langkah("Bandingkan", "Trino",
                    "SELECT 'data asli' AS tempat, sum(saldo) AS total FROM coba.saldo\nUNION ALL\n"
                    "SELECT 'percobaan', sum(saldo) FROM coba.saldo FOR VERSION AS OF 'uji'",
                    "Branch-nya ditulis Spark dan dibaca Trino. Saldo aslinya belum terpotong."),
            Langkah("Hitung untung ruginya", "Trino",
                    "SELECT count(*) * (15000 - 10000) AS tambahan_pemasukan,\n"
                    "       count_if(saldo < 50000) AS saldo_di_bawah_50_ribu\nFROM coba.saldo FOR VERSION AS OF 'uji'"),
            Langkah("Gabungkan", "Spark", "CALL rumah.system.fast_forward('coba.saldo', 'main', 'uji')",
                    "Sekarang biaya yang baru berlaku, dan semua orang melihat saldo yang sudah terpotong."),
            Langkah("Periksa", "Trino", ISI),
        ],
    ),
    Percobaan(
        "acid", "Gagal di tengah jalan", "transaksi ACID",
        "Penulisannya sengaja dibuat gagal menjelang selesai, setelah sebagian besar datanya tertulis.",
        [
            Langkah("Sebelum", "Trino", ISI),
            Langkah("Tulis, lalu gagal", "Trino",
                    "INSERT INTO coba.saldo (nomor, nama, kota, saldo)\n"
                    "SELECT nomor, nama, kota, saldo / CASE WHEN nomor = '1019990' THEN 0 ELSE 1 END\nFROM emas.saldo_nasabah",
                    "Gagal, sesuai rencana.", harus_gagal=True),
            Langkah("Sesudah", "Trino", ISI,
                    "Sama persis dengan sebelumnya. Berkas yang telanjur tertulis tidak dicatat, jadi tidak ikut terbaca."),
        ],
    ),
    Percobaan(
        "ubah", "Membetulkan satu baris", "update dan delete",
        "Ada satu nasabah yang kotanya salah. Kalau datanya cuma kumpulan berkas biasa, satu berkas penuh harus ditulis ulang.",
        [
            Langkah("Betulkan satu orang", "Trino", "UPDATE coba.saldo SET kota = 'Bandung' WHERE nomor = '1000007'"),
            Langkah("Lihat hasilnya", "Trino", "SELECT nomor, nama, kota, saldo FROM coba.saldo WHERE nomor = '1000007'"),
            Langkah("Apa yang ditulis", "Trino",
                    "SELECT CASE content WHEN 0 THEN 'data' ELSE 'catatan hapus' END AS jenis,\n"
                    "       count(*) AS berkas, sum(record_count) AS baris, sum(file_size_in_bytes) AS byte\n"
                    "FROM coba.\"saldo$files\" GROUP BY 1",
                    "Berkas besarnya tidak ditulis ulang. Yang ditambahkan cuma satu baris baru, "
                    "dan catatan kecil bahwa baris lamanya sudah tidak berlaku. Ini deletion vector, bawaan Iceberg versi 3."),
        ],
    ),
    Percobaan(
        "kolom", "Menambah kolom di tabel yang sedang dipakai", "schema evolution",
        "Bagian pemasaran minta kolom telepon, padahal tabelnya besar dan sedang dibuka banyak orang.",
        [
            Langkah("Tambah kolom", "Trino", "ALTER TABLE coba.saldo ADD COLUMN IF NOT EXISTS telepon varchar"),
            Langkah("Baca baris lama", "Trino", "SELECT nomor, nama, saldo, telepon FROM coba.saldo ORDER BY nomor LIMIT 3",
                    "Data lama langsung punya kolom itu, isinya kosong."),
            Langkah("Berkas yang ditulis ulang", "Trino",
                    "SELECT operation AS pekerjaan, element_at(summary, 'added-data-files') AS berkas_baru\n"
                    "FROM coba.\"saldo$snapshots\" ORDER BY committed_at DESC LIMIT 1",
                    "Tidak ada berkas yang ditulis ulang. Versi terakhirnya masih versi sebelum kolomnya ditambah."),
        ],
    ),
    Percobaan(
        "alat", "Satu data, tiga alat", "format terbuka",
        "Pertanyaan yang sama ditanyakan ke tiga alat yang berbeda. Ketiganya membaca berkas yang sama di NAS, tanpa menyalin.",
        [
            Langkah("Trino", "Trino", ISI),
            Langkah("Spark", "Spark", "SELECT count(*) AS nasabah, sum(saldo) AS total FROM rumah.coba.saldo"),
            Langkah("ClickHouse", "ClickHouse", "SELECT count() AS nasabah, sum(saldo) AS total\nFROM icebergLocal('{lokasi}')",
                    "Jawabannya sama dengan dua alat lainnya."),
            Langkah("Siapa saja yang pernah menulis", "Trino",
                    "SELECT element_at(summary, 'engine-name') AS alat, operation AS pekerjaan, count(*) AS kali\n"
                    "FROM perunggu.\"pembayaran$snapshots\" GROUP BY 1, 2 ORDER BY kali DESC",
                    "Flink menambah, Spark mengimpor dan merapikan, Trino membaca."),
        ],
    ),
]
MENURUT_KODE = {p.kode: p for p in PERCOBAAN}

"""
Mengubah hasil.json menjadi mesin/banding.js, yang dibaca halaman depan.
Semua angkanya diambil dari hasil uji. Yang tentang Netezza diambil dari dokumentasi IBM, karena alatnya berbayar.

author: Rizky Alfaridzy
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
BULAN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()
AMAN, SYARAT, TIDAK = 2, 1, 0
IBM = "https://www.ibm.com/"
DOK = {
    "acid": IBM + "docs/en/SSTNZ3/barracuda/dbuser/r_dbuser_begin.html",
    "waktu": IBM + "docs/SSTNZ3/nps-cpds-20X/dbuser/r_dbuser_set_system_default.html",
    "pulih": "https://community.ibm.com/community/user/blogs/brajesh-pandey1/2024/05/20/netezza-on-cloud-integration-with-tableau",
    "salin": IBM + "docs/SSULQD_7.1.0/com.ibm.nz.dbu.doc/r_dbuser_create_table_as.html",
    "ubah": IBM + "support/knowledgecenter/en/SSULQD_7.2.1/com.ibm.nz.adm.doc/c_sysadm_grooming_tables.html",
    "kolom": IBM + "support/pages/node/279839",
    "iceberg": IBM + "new/announcements/unify-and-share-data-across-netezza-and-watsonx-data-for-new-generative-ai-applications",
}


def koma(n: float, pecahan: int = 1) -> str:
    teks = f"{n:,.{pecahan}f}".translate(str.maketrans(",.", ".,"))
    return teks.rstrip("0").rstrip(",") if "," in teks else teks


def ukuran(byte: float) -> str:
    if byte < 1024:
        return f"{koma(byte, 0)} byte"
    return f"{koma(byte / 1024, 1 if byte < 10240 else 0)} KB" if byte < 1024**2 else f"{koma(byte / 1024**2)} MB"


def lama(ms: float) -> str:
    return f"{koma(ms / 1000)} detik" if ms >= 1000 else f"{koma(ms, 1 if ms < 10 else 0)} milidetik"


def kejadian(nilai: int, judul: str, isi: str, sql: str = "", jawab: str = "", dok: str = "", **lain) -> dict:
    hasil = {"nilai": nilai, "judul": judul, "isi": isi, "sql": sql, "jawab": jawab, "dok": DOK.get(dok, "")}
    return {k: v for k, v in hasil.items() if v != ""} | lain


def kelompok(orang: int) -> int:
    """Satu kota 10.000 orang, dan titipan pengunjung dihitung satu kelompok sendiri."""
    return orang // 10_000 + (1 if orang % 10_000 else 0)


def susun(h: dict) -> dict:
    pg, ch, dk, lk = h["postgres"], h["clickhouse"], h["duckdb"], h["lakehouse"]
    setengah = ch["listrik"]["cara_lama_waktu_mati"]["sekali"]
    juta = h["transaksi"] // 1_000_000
    versi = h["versi"]
    ubah_semua = "UPDATE tabungan SET saldo = saldo + 50000"
    ubah_satu = "UPDATE tabungan SET saldo = 7777000\nWHERE nomor = 150123"
    lalu = "SELECT sum(saldo) FROM tabungan\nFOR SYSTEM_TIME AS OF '2026-12-31 10:00'"
    kolom = "ALTER TABLE tabungan ADD COLUMN perangkat"
    ulang = "Perubahan yang terputus tadi dibatalkan sendiri, jadi tinggal diulang. Semua dapat, masing-masing sekali."

    isi = {
        "folder": [
            kejadian(TIDAK, "Bisa setengah jadi", "Berkas yang sudah ditulis tidak bisa dibatalkan. Kalau diulang dari awal, sebagian orang dapat dua kali."),
            kejadian(TIDAK, "Sudah tertimpa", "Yang ada cuma isi yang terakhir. Isi jam 10 sudah tertimpa."),
            kejadian(TIDAK, "Hilang", "Berkasnya sudah tidak ada. Yang kembali cuma yang sempat ikut backup."),
            kejadian(SYARAT, "Disalin dulu", "Semua berkasnya disalin dulu ke folder lain, dan salinannya gampang tertukar."),
            kejadian(TIDAK, "Ditulis ulang", "Satu berkas berisi 10.000 orang harus ditulis ulang demi satu baris."),
            kejadian(TIDAK, "Kolomnya beda", "Berkas lama punya 4 kolom, yang baru punya 5. Supaya sama, semuanya harus ditulis ulang."),
            kejadian(SYARAT, "Banyak salinan", "Parquet bisa dibaca hampir semua alat. Masalahnya, tidak ada yang menjaga kalau berkasnya dibaca waktu sedang ditulis, "
                     "jadi tiap tim biasanya menyimpan salinan sendiri."),
        ],
        "duckdb": [
            kejadian(AMAN, "Batal semua", "Programnya dimatikan paksa sebelum selesai. Begitu dibuka lagi, tidak ada satu orang pun yang telanjur dapat bonus.",
                     f"BEGIN;\n{ubah_semua}", padam=0, ulang=ulang),
            kejadian(TIDAK, "Tidak disimpan", "Tabel aslinya tidak menyimpan versi lama. Bisa kalau DuckDB dipakai untuk membaca tabel Iceberg atau DuckLake.",
                     "SELECT sum(saldo) FROM tabungan\nAT (TIMESTAMP => '2026-12-31 10:00')", dk["kemarin"]["galat"]),
            kejadian(TIDAK, "Hilang", "Begitu tersimpan, tidak bisa dibatalkan. Yang kembali cuma yang sempat ikut backup.",
                     "DELETE FROM tabungan;\nROLLBACK", dk["hapus"]["galat"]),
            kejadian(SYARAT, "Disalin dulu", f"Seluruh isinya disalin ke berkas baru, {ukuran(dk['cabang']['byte'])}. Cepat untuk data kecil, "
                     "tapi kalau setuju, hasilnya harus ditulis sekali lagi ke tabel aslinya.", "COPY FROM DATABASE bank TO uji"),
            kejadian(AMAN, ukuran(dk["satu"]["byte"]), f"Yang dicatat cuma baris itu. Selesai dalam {lama(dk['satu']['ms'])}.", ubah_satu),
            kejadian(AMAN, "Langsung jadi", f"Selesai dalam {lama(dk['kolom']['ms'])}. Di data lama, kolom barunya kosong.", f"{kolom} VARCHAR"),
            kejadian(SYARAT, "Satu program", "Selama ada yang membukanya untuk menulis, program lain ditolak, termasuk yang cuma mau membaca. "
                     "Sejak versi 2.0, DuckDB bisa dijadikan server supaya dipakai bersama.", "", re.sub(r"/\S*/(python[\d.]*)", r"\1", dk["alat"]["galat"])),
        ],
        "clickhouse": [
            kejadian(SYARAT, "Diteruskan sendiri", f"Perubahan untuk seluruh tabel dikerjakan sebagian demi sebagian. Waktu dimatikan, {koma(setengah, 0)} orang "
                     "sudah dapat bonus dan sisanya belum. Setelah menyala, sisanya diteruskan sendiri sampai semua dapat. "
                     "Jadi perintahnya jangan diulang, nanti dobel.", "ALTER TABLE tabungan\nUPDATE saldo = saldo + 50000 WHERE 1", padam=kelompok(setengah)),
            kejadian(TIDAK, "Tidak disimpan", "Tabel aslinya tidak menyimpan versi lama. Bisa kalau ClickHouse dipakai untuk membaca tabel Iceberg.",
                     lalu, ch["kemarin"]["galat"].split(" (line")[0]),
            kejadian(SYARAT, "Masih sempat diambil", "Menghapus tanpa WHERE langsung ditolak. Kalau tetap dipaksa dengan WHERE 1, datanya cuma disembunyikan dan masih bisa "
                     "dibaca, sampai ClickHouse merapikan tabelnya. Sesudah itu hilang betulan.",
                     "DELETE FROM tabungan", "Syntax error ... Expected one of: ON, IN PARTITION, WHERE", hapus="Ditolak"),
            kejadian(AMAN, "Tanpa menyalin", f"Salinannya menumpang berkas yang sama, jadi siap dalam {lama(ch['cabang']['ms'])} dan cuma menambah "
                     f"{ukuran(ch['cabang']['byte'])}. Kalau setuju, kedua tabelnya tinggal ditukar.",
                     "CREATE TABLE uji CLONE AS tabungan;\nEXCHANGE TABLES tabungan AND uji"),
            kejadian(SYARAT, ukuran(ch["satu"]["byte"]), f"Perintah UPDATE yang baru cuma menulis tambalan kecil, selesai dalam {lama(ch['satu']['ms'])}. "
                     "Statusnya masih beta. Cara lamanya menulis ulang satu kolom penuh.", ubah_satu),
            kejadian(AMAN, "Langsung jadi", f"Selesai dalam {lama(ch['kolom']['ms'])}, tanpa menulis ulang data lama.", f"{kolom} Nullable(String)"),
            kejadian(SYARAT, "Lewat servernya", "Tabel aslinya cuma bisa dibaca lewat ClickHouse. Kelebihannya, ClickHouse juga bisa membaca tabel Iceberg langsung, "
                     "jadi bisa dipasangkan dengan lakehouse."),
        ],
        "postgres": [
            kejadian(AMAN, "Batal semua", "Servernya dimatikan paksa sebelum perubahannya disimpan. Setelah menyala lagi, tidak ada yang berubah.",
                     f"BEGIN;\n{ubah_semua}", padam=0, ulang=ulang),
            kejadian(SYARAT, "Lewat backup", "Tidak bisa ditanyakan langsung. Backup-nya harus dipulihkan dulu ke server lain sampai jam yang dicari, "
                     "dan itu cuma bisa kalau catatan transaksinya disimpan dari awal.", lalu, pg["kemarin"]["galat"]),
            kejadian(SYARAT, "Lewat backup", "Sebelum COMMIT masih bisa dibatalkan. Sesudahnya, backup dan catatan transaksinya dipulihkan ke server lain "
                     "sampai sesaat sebelum terhapus, baru datanya diambil.", "DELETE FROM tabungan", f"DELETE {h['orang'] + 1}"),
            kejadian(SYARAT, "Disalin dulu", f"Tabelnya disalin utuh, {ukuran(pg['cabang']['byte'])}. Menyalin satu database sekaligus ditolak selama masih ada "
                     "aplikasi yang tersambung.", "CREATE DATABASE uji TEMPLATE bank", pg["cabang"]["galat"]),
            kejadian(AMAN, ukuran(pg["satu"]["byte_berikutnya"]), f"Ini memang keahliannya. Selesai dalam {lama(pg['satu']['ms'])}. Perubahan pertama mencatat "
                     f"{ukuran(pg['satu']['byte'])}, berikutnya cuma {ukuran(pg['satu']['byte_berikutnya'])}.", ubah_satu),
            kejadian(AMAN, "Langsung jadi", f"Selesai dalam {lama(pg['kolom']['ms'])}. Di data lama, kolom barunya kosong.", f"{kolom} text"),
            kejadian(SYARAT, "Lewat servernya", "Semua alat bisa tersambung, tapi harus lewat server yang sama dengan yang sedang melayani teller."),
        ],
        "netezza": [
            kejadian(AMAN, "Batal semua", "Transaksinya mengikuti aturan ACID: semua perubahannya jadi, atau tidak satu pun.", dok="acid", padam=0, ulang=ulang),
            kejadian(SYARAT, "Kalau dinyalakan", "Punya time travel, tapi bawaannya mati. Harus dinyalakan sebelum kejadian, dan versi lamanya disimpan "
                     "paling lama 92 hari.", dok="waktu"),
            kejadian(SYARAT, "Kalau dinyalakan", "Data yang terhapus bisa diambil lagi lewat time travel, asalkan sudah dinyalakan sebelumnya.", dok="pulih"),
            kejadian(SYARAT, "Disalin dulu", "Tabel percobaannya dibuat dengan CREATE TABLE AS, jadi datanya ditulis lagi.", dok="salin"),
            kejadian(AMAN, "Satu baris", "Baris lama ditandai tidak berlaku, lalu baris baru ditambahkan. Ruang bekasnya baru kembali setelah GROOM TABLE dijalankan.",
                     dok="ubah"),
            kejadian(SYARAT, "Lalu dirapikan", "Bisa, tapi tabelnya jadi tersimpan dalam dua versi. IBM menyarankan GROOM TABLE VERSIONS secepatnya supaya "
                     "tidak melambat.", dok="kolom"),
            kejadian(SYARAT, "Lewat servernya", "Tabel aslinya cuma bisa dibaca lewat Netezza. Versi barunya juga bisa membaca dan menulis tabel Iceberg.", dok="iceberg"),
        ],
        "lakehouse": [
            kejadian(AMAN, "Batal semua", f"Spark dimatikan paksa setelah menulis {lk['listrik']['berkas_tidak_dipakai']} berkas baru. Karena belum dicatat resmi, "
                     "tidak satu pun berkas itu dipakai.", "UPDATE bank.tabungan SET saldo = saldo + 50000"),
            kejadian(AMAN, "Sebut saja jamnya", "Setiap perubahan disimpan sebagai versi baru, jadi isi jam berapa pun bisa dibaca seperti tabel biasa.",
                     "SELECT sum(saldo) FROM bank.tabungan\nTIMESTAMP AS OF '2026-12-31 10:00'"),
            kejadian(AMAN, "Bisa dikembalikan", f"Tabelnya diarahkan lagi ke versi sebelum terhapus. Selesai dalam {lama(lk['hapus']['ms'])}, tanpa menyalin apa pun.",
                     "CALL system.rollback_to_snapshot('bank.tabungan', ...)"),
            kejadian(AMAN, "Tanpa menyalin", f"Branch-nya dibuat dalam {lama(lk['cabang']['ms'])} tanpa menyalin data, lalu digabung dengan satu perintah.",
                     "ALTER TABLE bank.tabungan CREATE BRANCH uji"),
            kejadian(AMAN, ukuran(lk["satu"]["byte"]), f"Cuma satu baris baru dan satu catatan kecil. Tapi lewat Spark butuh {lama(lk['satu']['ms'])}, "
                     "jadi tidak cocok untuk melayani teller satu per satu.", ubah_satu.replace("tabungan", "bank.tabungan")),
            kejadian(AMAN, "Langsung jadi", f"Selesai dalam {lama(lk['kolom']['ms'])}. Tidak ada data lama yang ditulis ulang.",
                     "ALTER TABLE bank.tabungan ADD COLUMN perangkat STRING"),
            kejadian(AMAN, "Dibaca bersama", "Spark, DuckDB, dan ClickHouse membaca berkas yang sama persis, dan totalnya sama sampai ke rupiahnya."),
        ],
    }
    cepat = lk["besar"]["hitung_ms"]
    ukur = [
        {"judul": "Mengubah satu baris", "satuan": "milidetik", "isi": [
            ["PostgreSQL", pg["satu"]["ms"]], ["DuckDB", dk["satu"]["ms"]], ["ClickHouse", ch["satu"]["ms"]], ["Lakehouse lewat Spark", lk["satu"]["ms"], 1]]},
        {"judul": f"Menjumlah {juta} juta transaksi", "satuan": "milidetik", "isi": [
            ["ClickHouse", ch["besar"]["hitung_ms"]], ["DuckDB", dk["besar"]["hitung_ms"]],
            ["Folder Parquet lewat DuckDB", h["folder"]["besar"]["hitung_ms"]],
            *[[f"Lakehouse lewat {n}", cepat[k], 1] for k, n in (("duckdb", "DuckDB"), ("clickhouse", "ClickHouse"), ("spark", "Spark")) if not isinstance(cepat[k], dict)],
            ["PostgreSQL", pg["besar"]["hitung_ms"]]]},
        {"judul": f"Tempat untuk {juta} juta transaksi", "satuan": "MB", "isi": [
            [n, a["besar"]["byte"] / 1024**2, *t] for n, a, t in
            (("ClickHouse", ch, []), ("Folder Parquet", h["folder"], []), ("Lakehouse", lk, [1]), ("DuckDB", dk, []), ("PostgreSQL", pg, []))]},
    ]
    for u in ukur:
        u["isi"].sort(key=lambda b: b[1])
        u["isi"] = [[b[0], round(b[1], 1), *b[2:]] for b in u["isi"]]
    w = datetime.fromisoformat(h["kapan"])
    return {
        "kapan": f"{w.day} {BULAN[w.month - 1]} {w.year}", "mesin": f"{h['mesin']['inti']} inti dan memori {h['mesin']['memori_gb']} GB",
        "tempat": {
            "folder": {"nama": "Folder biasa", "versi": "Parquet"},
            "duckdb": {"nama": "DuckDB", "versi": versi["duckdb"]},
            "clickhouse": {"nama": "ClickHouse", "versi": ".".join(versi["clickhouse"].split(".")[:2])},
            "postgres": {"nama": "PostgreSQL", "versi": versi["postgres"].removesuffix(".0")},
            "netezza": {"nama": "Netezza", "versi": "dari dokumentasi"},
            "lakehouse": {"nama": "Lakehouse", "versi": f"Iceberg {versi['iceberg'].removesuffix('.0')}"},
        },
        "isi": isi, "ukur": ukur,
    }


def main() -> None:
    hasil = json.loads((DI_SINI / "hasil.json").read_text())
    tujuan = Path(sys.argv[1]) if len(sys.argv) > 1 else DI_SINI.parent / "mesin" / "banding.js"
    tujuan.write_text("/*\n * banding.js - dibuat oleh banding/halaman.py dari banding/hasil.json, jangan diubah dengan tangan.\n *\n"
                      " * author: Rizky Alfaridzy\n */\n"
                      f"const Banding = {json.dumps(susun(hasil), ensure_ascii=False, separators=(',', ':'))};\n")
    print(tujuan, tujuan.stat().st_size, "byte")


if __name__ == "__main__":
    main()

"""
Tujuh kejadian yang sama, dijalankan di empat tempat: PostgreSQL, ClickHouse, DuckDB, dan Iceberg lewat Spark.
Datanya sama dengan yang dipakai di halaman depan, 120.001 nasabah di 12 kota. Hasilnya disimpan di hasil.json.

  docker compose up --wait, lalu python uji.py

author: Rizky Alfaridzy
"""

import json
import os
import platform
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import clickhouse_connect
import duckdb
import psycopg
import pyarrow.parquet as pq

DI_SINI = Path(__file__).resolve().parent
KERJA = Path(os.environ.get("KERJA", DI_SINI / "kerja"))
BENIH = DI_SINI.parent / "mesin" / "benih"
BONUS, SALAH_KETIK, TITIPAN = 50_000, 150_123, (220_001, "Anda", "Jakarta", 1_000_000)
ORANG = 120_001
JUTA = int(os.environ.get("JUTA", "10"))
HITUNG = "SELECT kota, kanal, count(*) AS n, sum(nominal) AS jumlah FROM {} WHERE arah = 'keluar' GROUP BY kota, kanal"


def perintah(nama: str, bawaan: str) -> str:
    return subprocess.run(os.environ.get(nama, bawaan), shell=True, check=True, stdout=subprocess.PIPE, text=True).stdout


def lama(kerjakan) -> float:
    """Berapa milidetik satu pekerjaan."""
    mulai = time.perf_counter()
    kerjakan()
    return round((time.perf_counter() - mulai) * 1000, 2)


def median(kerjakan, kali: int = 7) -> float:
    return round(statistics.median(lama(kerjakan) for _ in range(kali)), 1)


def satu_satu(ubah) -> float:
    """Tujuh orang dibetulkan satu per satu, lalu diambil mediannya."""
    return round(statistics.median(lama(lambda i=i: ubah(SALAH_KETIK + i)) for i in range(1, 8)), 2)


def galat(kerjakan) -> str | None:
    """Kalimat pertama dari pesan galatnya, persis seperti yang dikeluarkan alatnya."""
    try:
        kerjakan()
    except Exception as g:
        return re.sub(r"^.*DB::Exception: ", "", str(g).strip().split("\n")[0])[:300]
    return None


def ukuran(folder: Path) -> int:
    return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())


def siapkan_data() -> tuple[Path, Path]:
    """Berkas Parquet nasabah diambil dari halaman depan, transaksinya dibuat baru dengan benih acak yang tetap."""
    nasabah, transaksi = KERJA / "nasabah", KERJA / "transaksi"
    # isinya saja yang dikosongkan, karena foldernya sedang dipakai container ClickHouse
    KERJA.mkdir(parents=True, exist_ok=True)
    for sisa in KERJA.iterdir():
        shutil.rmtree(sisa) if sisa.is_dir() else sisa.unlink()
    nasabah.mkdir()
    transaksi.mkdir()
    letak, isi = json.loads((BENIH / "benih.json").read_text())["folder"], (BENIH / "benih.bin").read_bytes()
    for nama, (mulai, panjang) in letak.items():
        (nasabah / nama).write_bytes(isi[mulai : mulai + panjang])
    db = duckdb.connect()
    db.execute("SET threads = 1")
    db.execute("SELECT setseed(0.7)")
    db.execute(f"""
        CREATE TABLE t AS
        SELECT i AS id, TIMESTAMP '2026-12-01' + to_microseconds(CAST(i * (31 * 86400e6 / {JUTA * 1_000_000}) AS BIGINT)) AS waktu,
               100001 + CAST(floor(random() * 120000) AS INTEGER) AS nomor,
               ['Balikpapan','Bandung','Banjarmasin','Denpasar','Jakarta','Makassar','Malang','Medan','Palembang','Semarang',
                'Surabaya','Yogyakarta'][1 + CAST(floor(random() * 12) AS INTEGER)] AS kota,
               ['mobile','qris','atm','teller','transfer'][1 + CAST(floor(random() * random() * 5) AS INTEGER)] AS kanal,
               CASE WHEN random() < 0.55 THEN 'keluar' ELSE 'masuk' END AS arah,
               CAST(1000 * (1 + floor(-ln(1 - random()) * 350)) AS BIGINT) AS nominal
        FROM range({JUTA * 1_000_000}) r(i)""")
    for hari in range(31):
        sehari = f"SELECT * FROM t WHERE waktu::DATE = DATE '2026-12-01' + {hari}"
        db.execute(f"COPY ({sehari}) TO '{transaksi}/{hari + 1:02d}.parquet' (COMPRESSION zstd)")
    return nasabah, transaksi


class Postgres:
    nama = "postgres"

    def sambung(self, **pilihan) -> psycopg.Connection:
        return psycopg.connect("host=127.0.0.1 port=5491 user=postgres dbname=bank", autocommit=pilihan.get("autocommit", True))

    def nyalakan(self) -> None:
        perintah("PG_NYALA", "docker start banding-postgres")
        for _ in range(120):
            try:
                self.db = self.sambung()
                return
            except psycopg.OperationalError:
                time.sleep(0.25)
        raise RuntimeError("PostgreSQL tidak menyala")

    def isi(self, nasabah: Path) -> None:
        with psycopg.connect("host=127.0.0.1 port=5491 user=postgres dbname=postgres", autocommit=True) as awal:
            self.versi = awal.execute("SHOW server_version").fetchone()[0].split()[0]
            awal.execute("DROP DATABASE IF EXISTS uji WITH (FORCE)")
            awal.execute("DROP DATABASE IF EXISTS bank WITH (FORCE)")
            awal.execute("CREATE DATABASE bank")
        self.db = self.sambung()
        self.db.execute("CREATE TABLE tabungan (nomor bigint PRIMARY KEY, nama text, kota text, saldo bigint)")
        with self.db.cursor().copy("COPY tabungan FROM STDIN") as salin:
            for berkas in sorted(nasabah.glob("*.parquet")):
                kolom = pq.read_table(berkas, columns=["nomor", "nama", "kota", "saldo"])
                for baris in zip(*(k.to_pylist() for k in kolom.columns), strict=True):
                    salin.write_row(baris)
            salin.write_row(TITIPAN)
        self.db.execute("CREATE TABLE awal AS SELECT nomor, saldo FROM tabungan")
        self.db.execute("VACUUM ANALYZE")
        self.db.execute("CHECKPOINT")

    def dapat(self) -> dict:
        """Berapa orang yang dapat bonus sekali, dan berapa yang dobel."""
        sekali, dobel = self.db.execute("SELECT count(*) FILTER (WHERE t.saldo = a.saldo + %s), count(*) FILTER (WHERE t.saldo = a.saldo + %s) "
                                        "FROM tabungan t JOIN awal a USING (nomor)", (BONUS, 2 * BONUS)).fetchone()
        return {"sekali": sekali, "dobel": dobel}

    def listrik(self) -> dict:
        penulis = self.sambung(autocommit=False)
        penulis.execute("UPDATE tabungan SET saldo = saldo + %s", (BONUS,))
        terlihat = self.dapat()
        perintah("PG_MATI", "docker kill --signal KILL banding-postgres")
        self.nyalakan()
        sesudah = self.dapat()
        self.db.execute("UPDATE tabungan SET saldo = saldo + %s", (BONUS,))
        return {"waktu_ditulis": terlihat, "sesudah_mati": sesudah, "diulang": self.dapat()}

    def kemarin(self) -> dict:
        return {"galat": galat(lambda: self.db.execute("SELECT sum(saldo) FROM tabungan FOR SYSTEM_TIME AS OF '2026-12-31 10:00'"))}

    def satu(self) -> dict:
        """Yang pertama sesudah checkpoint lebih besar, karena PostgreSQL ikut mencatat satu halaman utuh."""
        self.db.execute("CHECKPOINT")
        byte = []
        for saldo in (7_777_000, 7_778_000, 7_779_000):
            sebelum = self.db.execute("SELECT pg_current_wal_insert_lsn()").fetchone()[0]
            self.db.execute("UPDATE tabungan SET saldo = %s WHERE nomor = %s", (saldo, SALAH_KETIK))
            byte.append(int(self.db.execute("SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", (sebelum,)).fetchone()[0]))
        ms = satu_satu(lambda n: self.db.execute("UPDATE tabungan SET saldo = saldo + 1000 WHERE nomor = %s", (n,)))
        return {"ms": ms, "byte": byte[0], "byte_berikutnya": byte[-1]}

    def kolom(self) -> dict:
        letak = "SELECT pg_relation_filepath('tabungan')"
        sebelum = self.db.execute(letak).fetchone()[0]
        ms = lama(lambda: self.db.execute("ALTER TABLE tabungan ADD COLUMN perangkat text"))
        self.db.execute("INSERT INTO tabungan VALUES (220002, 'Anda', 'Jakarta', 50000, 'HP')")
        baris = self.db.execute("SELECT nomor, perangkat FROM tabungan WHERE nomor >= 220001 ORDER BY nomor").fetchall()
        return {"ms": ms, "ditulis_ulang": self.db.execute(letak).fetchone()[0] != sebelum, "baris": baris}

    def cabang(self) -> dict:
        # selama masih ada aplikasi yang tersambung, databasenya tidak bisa dijadikan contoh
        aplikasi = self.sambung()
        aplikasi.execute("SELECT 1")
        pesan = galat(lambda: self.db.execute("CREATE DATABASE uji TEMPLATE bank"))
        aplikasi.close()
        ms = lama(lambda: self.db.execute("CREATE TABLE uji AS TABLE tabungan"))
        byte = self.db.execute("SELECT pg_total_relation_size('uji')").fetchone()[0]
        return {"ms": ms, "byte": byte, "galat": pesan}

    def hapus(self) -> dict:
        percobaan = self.sambung(autocommit=False)
        percobaan.execute("DELETE FROM tabungan")
        percobaan.rollback()
        belum = percobaan.execute("SELECT count(*) FROM tabungan").fetchone()[0]
        percobaan.close()
        self.db.execute("DELETE FROM tabungan")
        return {"dibatalkan_sebelum_commit": belum, "sesudah_commit": self.db.execute("SELECT count(*) FROM tabungan").fetchone()[0]}

    def besar(self, transaksi: Path) -> dict:
        self.db.execute("CREATE TABLE transaksi (id bigint, waktu timestamp, nomor int, kota text, kanal text, arah text, nominal bigint)")
        baca = duckdb.connect()

        def muat() -> None:
            for berkas in sorted(transaksi.glob("*.parquet")):
                baca.execute(f"COPY (SELECT * FROM '{berkas}') TO '{KERJA}/lewat.csv' (HEADER false)")
                with (KERJA / "lewat.csv").open("rb") as isi, self.db.cursor().copy("COPY transaksi FROM STDIN (FORMAT csv)") as salin:
                    while potong := isi.read(1 << 20):
                        salin.write(potong)
            (KERJA / "lewat.csv").unlink()

        muat_ms = lama(muat)
        self.db.execute("VACUUM ANALYZE transaksi")
        return {"muat_ms": muat_ms, "byte": self.db.execute("SELECT pg_total_relation_size('transaksi')").fetchone()[0],
                "hitung_ms": median(lambda: self.db.execute(HITUNG.format("transaksi")).fetchall()),
                "jumlah": int(self.db.execute("SELECT sum(nominal) FROM transaksi").fetchone()[0])}


class ClickHouse:
    nama = "clickhouse"

    def nyalakan(self) -> None:
        perintah("CH_NYALA", "docker start banding-clickhouse")
        for _ in range(240):
            try:
                self.db = clickhouse_connect.get_client(host="127.0.0.1", port=18491, autogenerate_session_id=False)
                return
            except Exception:
                time.sleep(0.25)
        raise RuntimeError("ClickHouse tidak menyala")

    def di_disk(self) -> int:
        """Berkas yang dipakai bersama cuma dihitung sekali."""
        ukur = "docker run --rm --volumes-from banding-clickhouse alpine:3.25 du -sk /var/lib/clickhouse/store"
        return int(perintah("CH_UKUR", ukur).split()[0]) * 1024

    def satu_nilai(self, sql: str):
        return self.db.query(sql).result_rows[0][0]

    def isi(self, nasabah: Path) -> None:
        self.nyalakan()
        self.versi = self.satu_nilai("SELECT version()")
        for tabel in ("tabungan", "awal", "uji", "transaksi"):
            self.db.command(f"DROP TABLE IF EXISTS {tabel} SYNC")
        # dua setelan ini syarat resmi supaya perintah UPDATE biasa bisa dipakai
        self.db.command("CREATE TABLE tabungan (nomor UInt32, nama String, kota LowCardinality(String), saldo Int64) ENGINE = MergeTree "
                        "PARTITION BY kota ORDER BY nomor SETTINGS enable_block_number_column = 1, enable_block_offset_column = 1")
        for berkas in sorted(nasabah.glob("*.parquet")):
            self.db.insert_arrow("tabungan", pq.read_table(berkas, columns=["nomor", "nama", "kota", "saldo"]))
        self.db.insert("tabungan", [TITIPAN], column_names=["nomor", "nama", "kota", "saldo"])
        self.db.command("OPTIMIZE TABLE tabungan FINAL")
        self.db.command("CREATE TABLE awal ENGINE = MergeTree ORDER BY nomor AS SELECT nomor, saldo FROM tabungan")

    def dapat(self) -> dict:
        baris = self.db.query(f"SELECT countIf(t.saldo = a.saldo + {BONUS}), countIf(t.saldo = a.saldo + {2 * BONUS}) "
                              "FROM tabungan t JOIN awal a USING (nomor)").result_rows[0]
        return {"sekali": baris[0], "dobel": baris[1]}

    def listrik(self) -> dict:
        # diperlambat sedikit, karena aslinya selesai sebelum sempat dimatikan
        pelan = "toInt64(0 * sleepEachRow(0.0001))"
        alamat = "http://127.0.0.1:18491/"
        isi = f"UPDATE tabungan SET saldo = saldo + {BONUS} + {pelan} WHERE 1 SETTINGS max_threads = 1"
        penulis = subprocess.Popen(["curl", "-sS", alamat, "--data-binary", isi], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(4)
        jalan = penulis.poll() is None
        terlihat = self.dapat()
        perintah("CH_MATI", "docker kill --signal KILL banding-clickhouse")
        penulis.wait()
        self.nyalakan()
        sesudah = self.dapat()
        # cara lamanya: diterapkan sebagian demi sebagian, lalu diteruskan sendiri sesudah menyala
        self.db.command("ALTER TABLE tabungan MODIFY SETTING number_of_free_entries_in_pool_to_execute_mutation = 31")
        self.db.command(f"ALTER TABLE tabungan UPDATE saldo = saldo + {BONUS} + {pelan} WHERE 1 SETTINGS mutations_sync = 0")
        for _ in range(300):
            lama_terlihat = self.dapat()
            if 0 < lama_terlihat["sekali"] < ORANG * 0.7:
                break
            time.sleep(0.1)
        perintah("CH_MATI", "docker kill --signal KILL banding-clickhouse")
        self.nyalakan()
        for _ in range(240):
            if not self.satu_nilai("SELECT count() FROM system.mutations WHERE table = 'tabungan' AND NOT is_done"):
                break
            time.sleep(0.25)
        return {"sempat_dimatikan": jalan, "waktu_ditulis": terlihat, "sesudah_mati": sesudah, "cara_lama_waktu_mati": lama_terlihat,
                "cara_lama_akhirnya": self.dapat()}

    def kemarin(self) -> dict:
        return {"galat": galat(lambda: self.db.query("SELECT sum(saldo) FROM tabungan FOR SYSTEM_TIME AS OF '2026-12-31 10:00'"))}

    def satu(self) -> dict:
        self.db.command(f"UPDATE tabungan SET saldo = 7777000 WHERE nomor = {SALAH_KETIK}")
        byte = self.satu_nilai("SELECT sum(bytes_on_disk) FROM system.parts WHERE table = 'tabungan' AND active AND name LIKE 'patch%' AND rows = 1")
        ms = satu_satu(lambda n: self.db.command(f"UPDATE tabungan SET saldo = saldo + 1000 WHERE nomor = {n}"))
        return {"ms": ms, "byte": byte}

    def kolom(self) -> dict:
        daftar = ("SELECT groupArray((name, modification_time)) FROM "
                  "(SELECT * FROM system.parts WHERE table = 'tabungan' AND active ORDER BY name)")
        sebelum = self.satu_nilai(daftar)
        ms = lama(lambda: self.db.command("ALTER TABLE tabungan ADD COLUMN perangkat Nullable(String)"))
        ditulis_ulang = self.satu_nilai(daftar) != sebelum
        self.db.command("INSERT INTO tabungan VALUES (220002, 'Anda', 'Jakarta', 50000, 'HP')")
        baris = self.db.query("SELECT nomor, perangkat FROM tabungan WHERE nomor >= 220001 ORDER BY nomor").result_rows
        return {"ms": ms, "ditulis_ulang": ditulis_ulang, "baris": [list(b) for b in baris]}

    def cabang(self) -> dict:
        # hasil UPDATE yang belum menyatu harus diterapkan dulu, kalau tidak, CLONE ditolak
        self.db.command("ALTER TABLE tabungan APPLY PATCHES SETTINGS mutations_sync = 1")
        sebelum = self.di_disk()
        ms = lama(lambda: self.db.command("CREATE TABLE uji CLONE AS tabungan"))
        byte = self.di_disk() - sebelum
        self.db.command("UPDATE uji SET saldo = intDiv(saldo * 110, 100) WHERE 1")
        utama, uji = self.satu_nilai("SELECT sum(saldo) FROM tabungan"), self.satu_nilai("SELECT sum(saldo) FROM uji")
        tukar = lama(lambda: self.db.command("EXCHANGE TABLES tabungan AND uji"))
        hasil = self.satu_nilai("SELECT sum(saldo) FROM tabungan") == uji
        self.db.command("EXCHANGE TABLES tabungan AND uji")
        return {"ms": ms, "byte": byte, "utama_tidak_berubah": utama != uji, "tukar_ms": tukar, "tertukar": hasil}

    def hapus(self) -> dict:
        ditolak = galat(lambda: self.db.command("DELETE FROM tabungan"))
        self.db.command("DELETE FROM tabungan WHERE 1")
        sisa = self.satu_nilai("SELECT count() FROM tabungan")
        bayangan = self.satu_nilai("SELECT count() FROM tabungan SETTINGS apply_deleted_mask = 0")
        self.db.command("OPTIMIZE TABLE tabungan FINAL")
        return {"tanpa_syarat": ditolak, "sesudah": sisa, "masih_terbaca": bayangan,
                "sesudah_dirapikan": self.satu_nilai("SELECT count() FROM tabungan SETTINGS apply_deleted_mask = 0")}

    def besar(self, transaksi: Path) -> dict:
        self.db.command("CREATE TABLE transaksi (id UInt32, waktu DateTime64(6), nomor UInt32, kota LowCardinality(String), "
                        "kanal LowCardinality(String), arah LowCardinality(String), nominal UInt32) "
                        "ENGINE = MergeTree ORDER BY (kota, kanal, waktu)")
        muat_ms = lama(lambda: [self.db.insert_arrow("transaksi", pq.read_table(f)) for f in sorted(transaksi.glob("*.parquet"))])
        self.db.command("OPTIMIZE TABLE transaksi FINAL")
        return {"muat_ms": muat_ms, "byte": self.satu_nilai("SELECT sum(bytes_on_disk) FROM system.parts WHERE table = 'transaksi' AND active"),
                "hitung_ms": median(lambda: self.db.query(HITUNG.format("transaksi"))),
                "jumlah": self.satu_nilai("SELECT sum(nominal) FROM transaksi")}


class DuckDB:
    nama = "duckdb"

    def isi(self, nasabah: Path) -> None:
        self.berkas = KERJA / "bank.duckdb"
        for sisa in KERJA.glob("*.duckdb*"):
            sisa.unlink()
        self.db = duckdb.connect(self.berkas)
        self.versi = duckdb.__version__
        self.db.execute(f"CREATE TABLE tabungan AS SELECT nomor, nama, kota, saldo FROM '{nasabah}/*.parquet'")
        self.db.execute("INSERT INTO tabungan VALUES (?, ?, ?, ?)", TITIPAN)
        self.db.execute("CREATE TABLE awal AS SELECT nomor, saldo FROM tabungan")
        self.db.execute("CHECKPOINT")

    def nilai(self, sql: str):
        return self.db.execute(sql).fetchall()[0][0]

    def dapat(self) -> dict:
        sekali, dobel = self.db.execute(
            f"SELECT count(*) FILTER (t.saldo = a.saldo + {BONUS}), count(*) FILTER (t.saldo = a.saldo + {2 * BONUS}) "
            "FROM tabungan t JOIN awal a USING (nomor)").fetchall()[0]
        return {"sekali": sekali, "dobel": dobel}

    def listrik(self) -> dict:
        self.db.close()
        naskah = (f"import duckdb, time; d = duckdb.connect('{self.berkas}'); d.execute('BEGIN'); "
                  f"d.execute('UPDATE tabungan SET saldo = saldo + {BONUS}'); print('ditulis', flush=True); time.sleep(60)")
        penulis = subprocess.Popen([sys.executable, "-c", naskah], stdout=subprocess.PIPE, text=True)
        penulis.stdout.readline()
        penulis.send_signal(signal.SIGKILL)
        penulis.wait()
        self.db = duckdb.connect(self.berkas)
        sesudah = self.dapat()
        self.db.execute(f"UPDATE tabungan SET saldo = saldo + {BONUS}")
        return {"sesudah_mati": sesudah, "diulang": self.dapat()}

    def kemarin(self) -> dict:
        return {"galat": galat(lambda: self.db.execute("SELECT sum(saldo) FROM tabungan AT (TIMESTAMP => TIMESTAMP '2026-12-31 10:00')"))}

    def satu(self) -> dict:
        self.db.execute("CHECKPOINT")
        self.db.execute(f"UPDATE tabungan SET saldo = 7777000 WHERE nomor = {SALAH_KETIK}")
        byte = Path(f"{self.berkas}.wal").stat().st_size
        ms = satu_satu(lambda n: self.db.execute(f"UPDATE tabungan SET saldo = saldo + 1000 WHERE nomor = {n}"))
        return {"ms": ms, "byte": byte}

    def kolom(self) -> dict:
        ms = lama(lambda: self.db.execute("ALTER TABLE tabungan ADD COLUMN perangkat VARCHAR"))
        self.db.execute("INSERT INTO tabungan VALUES (220002, 'Anda', 'Jakarta', 50000, 'HP')")
        baris = self.db.execute("SELECT nomor, perangkat FROM tabungan WHERE nomor >= 220001 ORDER BY nomor").fetchall()
        return {"ms": ms, "ditulis_ulang": False, "baris": [list(b) for b in baris]}

    def cabang(self) -> dict:
        self.db.execute("CHECKPOINT")
        salinan = KERJA / "uji.duckdb"
        self.db.execute(f"ATTACH '{salinan}' AS uji")
        ms = lama(lambda: self.db.execute("COPY FROM DATABASE bank TO uji"))
        self.db.execute("CHECKPOINT uji")
        byte = salinan.stat().st_size
        self.db.execute("DETACH uji")
        return {"ms": ms, "byte": byte}

    def hapus(self) -> dict:
        self.db.execute("DELETE FROM tabungan")
        return {"sesudah_commit": self.nilai("SELECT count(*) FROM tabungan"), "galat": galat(lambda: self.db.execute("ROLLBACK"))}

    def alat(self) -> dict:
        """Program lain mencoba membuka berkas yang sama, padahal cuma mau membaca."""
        naskah = f"import duckdb; duckdb.connect('{self.berkas}', read_only=True)"
        lain = subprocess.run([sys.executable, "-c", naskah], capture_output=True, text=True)
        pesan = lain.stderr.strip().split("\n")[-1] if lain.returncode else None
        return {"galat": pesan and pesan.split(": ", 1)[-1].replace(str(KERJA), "").split(". See")[0]}

    def besar(self, transaksi: Path) -> dict:
        berkas = KERJA / "besar.duckdb"
        db = duckdb.connect(berkas)
        muat_ms = lama(lambda: (db.execute(f"CREATE TABLE transaksi AS SELECT * FROM '{transaksi}/*.parquet'"), db.execute("CHECKPOINT")))
        return {"muat_ms": muat_ms, "byte": berkas.stat().st_size, "hitung_ms": median(lambda: db.execute(HITUNG.format("transaksi")).fetchall()),
                "jumlah": int(db.execute("SELECT sum(nominal) FROM transaksi").fetchall()[0][0])}


def folder_biasa(transaksi: Path) -> dict:
    """Folder Parquet tanpa lakehouse, dibaca DuckDB. Kejadian lainnya sudah dijalankan langsung di halaman depan."""
    db = duckdb.connect()
    return {"besar": {"byte": ukuran(transaksi), "hitung_ms": median(lambda: db.execute(HITUNG.format(f"'{transaksi}/*.parquet'")).fetchall()),
                      "jumlah": int(db.execute(f"SELECT sum(nominal) FROM '{transaksi}/*.parquet'").fetchall()[0][0])}}


def main() -> int:
    nasabah, transaksi = siapkan_data()
    inti, memori = os.cpu_count(), round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30)
    hasil = {"kapan": datetime.now().astimezone().isoformat(timespec="minutes"),
             "mesin": {"inti": inti, "memori_gb": memori, "cpu": platform.machine()},
             "orang": ORANG, "transaksi": JUTA * 1_000_000, "versi": {}, "folder": folder_biasa(transaksi)}
    alat = [Postgres(), ClickHouse(), DuckDB()]
    for a in alat:
        print(f"\n{a.nama}", flush=True)
        a.isi(nasabah)
        hasil["versi"][a.nama] = a.versi
        hasil[a.nama] = {}
        for kejadian in ("listrik", "kemarin", "satu", "kolom", "cabang", "alat", "hapus", "besar"):
            if kerjakan := getattr(a, kejadian, None):
                hasil[a.nama][kejadian] = kerjakan(transaksi) if kejadian == "besar" else kerjakan()
                print(f"  {kejadian:8} {json.dumps(hasil[a.nama][kejadian], ensure_ascii=False, default=str)}", flush=True)
    if os.environ.get("SPARK", "1") == "1":
        from lakehouse import Lakehouse

        print("\nlakehouse", flush=True)
        rumah = Lakehouse(KERJA)
        hasil["lakehouse"] = rumah.semua(nasabah, transaksi)
        hasil["versi"] |= rumah.versi
    (DI_SINI / "hasil.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1, default=str) + "\n")
    print("\n" + json.dumps(hasil, ensure_ascii=False, default=str))
    jumlah = {hasil[n]["besar"]["jumlah"] for n in ("folder", *(a.nama for a in alat))}
    print("totalnya sama di semua tempat" if len(jumlah) == 1 else f"TOTALNYA BERBEDA: {jumlah}")
    return 0 if len(jumlah) == 1 else 1


if __name__ == "__main__":
    sys.exit(main())

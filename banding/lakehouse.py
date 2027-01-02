"""
Tujuh kejadian yang sama di tabel Iceberg versi 3, ditulis Spark ke folder biasa.
Sesudah itu tabelnya dibaca langsung oleh DuckDB dan ClickHouse, tanpa disalin.

author: Rizky Alfaridzy
"""

import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import clickhouse_connect
import duckdb
from pyspark.sql import SparkSession

from uji import BONUS, HITUNG, SALAH_KETIK, TITIPAN, galat, lama, median, satu_satu, ukuran

ICEBERG = "1.12.0"
JAR = f"org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:{ICEBERG}"


def spark(gudang: str, inti: str = "*") -> SparkSession:
    return (
        SparkSession.builder.master(f"local[{inti}]").appName("banding")
        .config("spark.jars.packages", JAR)
        .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
        .config("spark.sql.catalog.rumah", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.rumah.type", "hadoop")
        .config("spark.sql.catalog.rumah.warehouse", gudang)
        .config("spark.sql.defaultCatalog", "rumah")
        .config("spark.sql.session.timeZone", "Asia/Jakarta")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.driver.memory", "3g")
        .config("spark.ui.enabled", "false")
        .config("spark.log.level", "ERROR")
        .getOrCreate()
    )


class Lakehouse:
    def __init__(self, kerja: Path) -> None:
        self.gudang = kerja / "iceberg"
        self.tabel = self.gudang / "bank" / "tabungan"
        self.s = spark(str(self.gudang))
        self.versi = {"spark": self.s.version, "iceberg": ICEBERG}

    def nilai(self, sql: str):
        return self.s.sql(sql).first()[0]

    def berkas(self) -> set[Path]:
        return {f for f in (self.tabel / "data").rglob("*") if f.is_file() and not f.name.startswith(".")}

    def dapat(self) -> dict:
        sekali, dobel = self.s.sql(f"SELECT count_if(t.saldo = a.saldo + {BONUS}), count_if(t.saldo = a.saldo + {2 * BONUS}) "
                                   "FROM bank.tabungan t JOIN bank.awal a USING (nomor)").first()
        return {"sekali": sekali, "dobel": dobel}

    def semua(self, nasabah: Path, transaksi: Path) -> dict:
        self.isi(nasabah)
        hasil = {}
        for kejadian in ("listrik", "kemarin", "satu", "kolom", "cabang", "hapus", "alat"):
            hasil[kejadian] = getattr(self, kejadian)()
            print(f"  {kejadian:8} {hasil[kejadian]}", flush=True)
        hasil["besar"] = self.besar(transaksi)
        print(f"  besar    {hasil['besar']}", flush=True)
        return hasil

    def isi(self, nasabah: Path) -> None:
        self.s.sql("CREATE NAMESPACE IF NOT EXISTS bank")
        self.s.sql("""CREATE TABLE bank.tabungan (nomor BIGINT, nama STRING, kota STRING, saldo BIGINT) USING iceberg PARTITIONED BY (kota)
                      TBLPROPERTIES ('format-version' = '3', 'write.update.mode' = 'merge-on-read', 'write.delete.mode' = 'merge-on-read')""")
        self.s.read.parquet(str(nasabah)).select("nomor", "nama", "kota", "saldo").writeTo("bank.tabungan").append()
        self.s.sql("INSERT INTO bank.tabungan VALUES ({}, '{}', '{}', {})".format(*TITIPAN))
        self.s.sql("CREATE TABLE bank.awal USING iceberg AS SELECT nomor, saldo FROM bank.tabungan")
        self.saat_awal, self.total_awal = datetime.now(), self.nilai("SELECT sum(saldo) FROM bank.tabungan")
        time.sleep(1.2)

    def listrik(self) -> dict:
        """Penulisnya proses tersendiri, dimatikan paksa begitu beberapa berkas barunya sudah jadi."""
        sebelum = self.berkas()
        naskah = f"from lakehouse import spark; spark({str(self.gudang)!r}, '1').sql('UPDATE bank.tabungan SET saldo = saldo + {BONUS}')"
        penulis = subprocess.Popen([sys.executable, "-c", naskah], cwd=Path(__file__).parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)
        while penulis.poll() is None and len(self.berkas() - sebelum) < 4:
            time.sleep(0.005)
        mati = penulis.poll() is None
        os.killpg(penulis.pid, 9)
        penulis.wait()
        self.s.catalog.refreshTable("bank.tabungan")
        yatim, sesudah = len(self.berkas() - sebelum), self.dapat()
        self.s.sql(f"UPDATE bank.tabungan SET saldo = saldo + {BONUS}")
        return {"sempat_dimatikan": mati, "berkas_tidak_dipakai": yatim, "sesudah_mati": sesudah, "diulang": self.dapat()}

    def kemarin(self) -> dict:
        jam = self.saat_awal.astimezone().isoformat(sep=" ", timespec="milliseconds")
        baca = f"SELECT sum(saldo) FROM bank.tabungan TIMESTAMP AS OF '{jam}'"
        return {"ms": median(lambda: self.nilai(baca), 5), "sama_dengan_waktu_itu": self.nilai(baca) == self.total_awal}

    def satu(self) -> dict:
        sebelum = self.berkas()
        self.s.sql(f"UPDATE bank.tabungan SET saldo = 7777000 WHERE nomor = {SALAH_KETIK}")
        baru = self.berkas() - sebelum
        ms = satu_satu(lambda n: self.s.sql(f"UPDATE bank.tabungan SET saldo = saldo + 1000 WHERE nomor = {n}"))
        return {"ms": ms, "byte": sum(f.stat().st_size for f in baru), "berkas": sorted(f.suffix for f in baru)}

    def kolom(self) -> dict:
        sebelum = self.berkas()
        ms = lama(lambda: self.s.sql("ALTER TABLE bank.tabungan ADD COLUMN perangkat STRING"))
        ditulis = len(self.berkas() - sebelum)
        self.s.sql("INSERT INTO bank.tabungan VALUES (220002, 'Anda', 'Jakarta', 50000, 'HP')")
        baris = self.s.sql("SELECT nomor, perangkat FROM bank.tabungan WHERE nomor >= 220001 ORDER BY nomor").collect()
        return {"ms": ms, "ditulis_ulang": ditulis > 0, "baris": [list(b) for b in baris]}

    def cabang(self) -> dict:
        sebelum, utama = ukuran(self.tabel / "data"), self.nilai("SELECT sum(saldo) FROM bank.tabungan")
        ms = lama(lambda: self.s.sql("ALTER TABLE bank.tabungan CREATE BRANCH uji"))
        byte = ukuran(self.tabel / "data") - sebelum
        self.s.sql("UPDATE bank.tabungan.branch_uji SET saldo = saldo * 110 DIV 100")
        uji = self.nilai("SELECT sum(saldo) FROM bank.tabungan.branch_uji")
        aman = self.nilai("SELECT sum(saldo) FROM bank.tabungan") == utama
        self.s.sql("ALTER TABLE bank.tabungan DROP BRANCH uji")
        return {"ms": ms, "byte": byte, "utama_tidak_berubah": aman and uji != utama}

    def hapus(self) -> dict:
        sebelum = self.nilai("SELECT snapshot_id FROM bank.tabungan.refs WHERE name = 'main'")
        orang = self.nilai("SELECT count(*) FROM bank.tabungan")
        self.s.sql("DELETE FROM bank.tabungan")
        sisa = self.nilai("SELECT count(*) FROM bank.tabungan")
        ms = lama(lambda: self.s.sql(f"CALL rumah.system.rollback_to_snapshot('bank.tabungan', {sebelum})"))
        return {"sesudah": sisa, "kembali": self.nilai("SELECT count(*) FROM bank.tabungan") == orang, "ms": ms}

    def duckdb(self) -> duckdb.DuckDBPyConnection:
        db = duckdb.connect()
        db.execute("INSTALL iceberg; LOAD iceberg; SET unsafe_enable_version_guessing = true")
        return db

    def alat(self) -> dict:
        """Tiga mesin yang berbeda membaca tabel yang sama. Versi format 3 dipakai supaya kelihatan siapa yang sudah bisa."""
        sql, hasil = "SELECT sum(saldo) FROM {}", {"spark": str(self.nilai("SELECT sum(saldo) FROM bank.tabungan"))}
        ch = clickhouse_connect.get_client(host="127.0.0.1", port=18491, autogenerate_session_id=False)
        cara = {"duckdb": lambda: self.duckdb().execute(sql.format(f"iceberg_scan('{self.tabel}')")).fetchall()[0][0],
                "clickhouse": lambda: ch.query(sql.format(f"icebergLocal('{self.tabel}')")).result_rows[0][0]}
        for nama, baca in cara.items():
            isi = []
            pesan = galat(lambda baca=baca, isi=isi: isi.append(baca()))
            hasil[nama] = str(isi[0]) if isi else {"galat": pesan}
        return hasil

    def besar(self, transaksi: Path) -> dict:
        self.s.sql("""CREATE TABLE bank.transaksi
                      (id BIGINT, waktu TIMESTAMP_NTZ, nomor INT, kota STRING, kanal STRING, arah STRING, nominal BIGINT) USING iceberg
                      PARTITIONED BY (days(waktu)) TBLPROPERTIES ('format-version' = '3', 'write.parquet.compression-codec' = 'zstd')""")
        muat_ms = lama(lambda: self.s.read.parquet(str(transaksi)).writeTo("bank.transaksi").append())
        letak, db = self.gudang / "bank" / "transaksi", self.duckdb()
        ch = clickhouse_connect.get_client(host="127.0.0.1", port=18491, autogenerate_session_id=False)
        hitung = {"spark": lambda: self.s.sql(HITUNG.format("bank.transaksi")).collect(),
                  "duckdb": lambda: db.execute(HITUNG.format(f"iceberg_scan('{letak}')")).fetchall(),
                  "clickhouse": lambda: ch.query(HITUNG.format(f"icebergLocal('{letak}')"))}
        hasil = {"muat_ms": muat_ms, "byte": ukuran(letak), "hitung_ms": {}, "jumlah": int(self.nilai("SELECT sum(nominal) FROM bank.transaksi"))}
        for nama, kerjakan in hitung.items():
            hasil["hitung_ms"][nama] = {"galat": pesan} if (pesan := galat(kerjakan)) else median(kerjakan)
        return hasil

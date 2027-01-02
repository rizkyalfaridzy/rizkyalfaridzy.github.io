"""
Database kecil untuk menguji rumus dbt tanpa menyentuh rumah aslinya.
Bentuk tabelnya sama dengan tabel perunggu di Iceberg.

author: Rizky Alfaridzy
"""

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pembayaran"))
from nasabah import AWAL, nasabah  # noqa: E402
from transaksi import WIB, transaksi  # noqa: E402


def main() -> int:
    acak, sekarang = random.Random(1), datetime.now(WIB).replace(microsecond=0)
    orang = [nasabah(AWAL + i) for i in range(20_000)]
    isi = [transaksi(sekarang - timedelta(minutes=acak.uniform(1, 20 * 1440)), acak, "riwayat") for _ in range(8_000)]
    db = duckdb.connect(sys.argv[1])
    db.execute("SET TimeZone = 'Asia/Jakarta'")
    db.execute("CREATE SCHEMA perunggu")
    db.execute("CREATE TABLE perunggu.nasabah (nomor varchar, nama varchar, kota varchar, dibuka date, saldo_awal bigint, berkas varchar)")
    db.executemany("INSERT INTO perunggu.nasabah VALUES (?, ?, ?, ?, ?, 'contoh')",
                   [(o["nomor"], o["nama"], o["kota"], o["dibuka"], o["saldo_awal"]) for o in orang])
    db.execute("""CREATE TABLE perunggu.pembayaran (id varchar, waktu timestamptz, nasabah varchar, kota varchar, kanal varchar, arah varchar,
                  nominal bigint, keterangan varchar, asal varchar, partisi integer, urutan bigint, diterima timestamptz)""")
    db.executemany("INSERT INTO perunggu.pembayaran VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, now())",
                   [(t["id"], t["waktu"] + "+07", t["nasabah"], t["kota"], t["kanal"], t["arah"],
                     t["nominal"], t["keterangan"], t["asal"]) for t in isi])
    print(f"{len(orang)} nasabah dan {len(isi)} transaksi contoh")
    return 0


if __name__ == "__main__":
    sys.exit(main())

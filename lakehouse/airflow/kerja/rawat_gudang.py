"""
Merapikan rak: berkas kecil digabung, versi yang terlalu lama dibuang,
dan berkas yang tidak dipakai versi mana pun dihapus.

author: Rizky Alfaridzy
"""

import os
import sys
from datetime import datetime, timedelta, timezone

from gudang import log, spark

WIB = timezone(timedelta(hours=7))
SIMPAN_JAM = int(os.environ.get("SIMPAN_VERSI_JAM", "24"))
TABEL = ["perunggu.pembayaran", "perunggu.karantina", "perak.transaksi"]


def ukuran(sesi, tabel: str) -> tuple[int, int]:
    b = sesi.sql(f"SELECT count(*) AS n, coalesce(sum(file_size_in_bytes), 0) AS besar FROM rumah.{tabel}.files").first()
    return b.n, b.besar


def rawat(sesi, tabel: str) -> None:
    sebelum = ukuran(sesi, tabel)
    sesi.sql(f"""
        CALL rumah.system.rewrite_data_files(
          table => '{tabel}',
          options => map(
            'min-input-files', '5',
            'target-file-size-bytes', '67108864',
            'partial-progress.enabled', 'true',
            'max-concurrent-file-group-rewrites', '2'
          )
        )""").collect()
    sesi.sql(f"CALL rumah.system.rewrite_manifests('{tabel}')").collect()

    batas = (datetime.now(WIB) - timedelta(hours=SIMPAN_JAM)).strftime("%Y-%m-%d %H:%M:%S")
    sesi.sql(f"""
        CALL rumah.system.expire_snapshots(
          table => '{tabel}', older_than => TIMESTAMP '{batas}', retain_last => 20
        )""").collect()

    # tiga hari, supaya berkas yang sedang ditulis pekerjaan lain tidak ikut terhapus
    lama = (datetime.now(WIB) - timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")
    sesi.sql(f"CALL rumah.system.remove_orphan_files(table => '{tabel}', older_than => TIMESTAMP '{lama}')").collect()

    sesudah = ukuran(sesi, tabel)
    log.info("%s: %s berkas jadi %s berkas, %.1f MB jadi %.1f MB", tabel, sebelum[0], sesudah[0],
             sebelum[1] / 1e6, sesudah[1] / 1e6)


def main() -> int:
    sesi = spark("rawat_gudang")
    for tabel in TABEL:
        if sesi.catalog.tableExists(f"rumah.{tabel}"):
            rawat(sesi, tabel)
    return 0


if __name__ == "__main__":
    sys.exit(main())

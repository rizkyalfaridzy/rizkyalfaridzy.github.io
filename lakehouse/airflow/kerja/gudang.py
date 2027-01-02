"""
Sambungan ke Spark dan Trino yang dipakai semua pekerjaan Airflow.

author: Rizky Alfaridzy
"""

import logging
import os
import sys

logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
log = logging.getLogger("pekerjaan")


def spark(nama: str):
    """Spark-nya tidak jalan di Airflow. Di sini cuma kliennya, yang bekerja server Spark."""
    from pyspark.sql import SparkSession

    sesi = SparkSession.builder.remote(os.environ.get("SPARK", "sc://spark:15002")).getOrCreate()
    sesi.addTag(nama)
    return sesi


def trino(pengguna: str = "dbt"):
    from urllib.parse import urlparse

    from trino.dbapi import connect

    alamat = urlparse(os.environ.get("TRINO", "http://trino:8080"))
    return connect(host=alamat.hostname, port=alamat.port, user=pengguna, catalog="rumah", source="airflow")


def tulis(tabel: str, d, jenis: dict[str, str], skema: str = "ramalan") -> None:
    """Isi lama diganti sekaligus. Yang sedang membuka dashboard tidak pernah melihat tabel kosong."""
    import numpy as np
    import pandas as pd

    def nilai(v, j: str) -> str:
        if v is None or v is pd.NaT or (isinstance(v, float) and np.isnan(v)):
            return "NULL"
        if j in ("double", "integer", "bigint"):
            return repr(float(v)) if j == "double" else str(int(v))
        if j == "boolean":
            return "true" if v else "false"
        teks = (v.strftime("%Y-%m-%d") if j == "date" else str(v)).replace("'", "''")
        return f"'{teks}'"

    baris = [f"({', '.join(nilai(v, j) for v, j in zip(b, jenis.values(), strict=True))})" for b in d[list(jenis)].itertuples(index=False)]
    kolom = ", ".join(f"CAST({k} AS {'timestamp(6)' if j == 'timestamp' else j}) AS {k}" for k, j in jenis.items())
    kepala = f"SELECT {kolom}, current_timestamp AS dibuat FROM (VALUES "
    ekor = f") AS t ({', '.join(jenis)})"
    # satu perintah Trino paling panjang sejuta huruf, jadi yang besar ditulis dalam beberapa potong
    potong, muat = [[]], 0
    for b in baris:
        if muat + len(b) > 800_000:
            potong.append([])
            muat = 0
        potong[-1].append(b)
        muat += len(b) + 2
    with trino("ml") as db:
        kursor = db.cursor()
        for i, p in enumerate(potong):
            awal = f"CREATE OR REPLACE TABLE {skema}.{tabel} AS " if i == 0 else f"INSERT INTO {skema}.{tabel} "
            kursor.execute(awal + kepala + ", ".join(p) + ekor)
            kursor.fetchall()
    log.info("%s.%s: %s baris", skema, tabel, len(d))


def rupiah(angka: int) -> str:
    return "Rp" + f"{int(angka):,}".replace(",", ".")

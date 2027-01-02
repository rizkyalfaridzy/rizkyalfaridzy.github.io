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


def rupiah(angka: int) -> str:
    return "Rp" + f"{int(angka):,}".replace(",", ".")

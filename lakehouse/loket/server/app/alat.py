"""
Menanyai tiap alat: hidup atau tidak, dan sedang apa.

author: Rizky Alfaridzy
"""

import socket
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

import httpx

from .antrean import pengirim
from .gudang import clickhouse, postgres

_klien = httpx.Client(timeout=3)


def _kafka() -> str:
    if not pengirim.hidup():
        raise ConnectionError
    return "siap menerima transaksi"


def _flink() -> str:
    pekerjaan = _klien.get("http://flink-jobmanager:8081/jobs/overview").raise_for_status().json()["jobs"]
    jalan = [p for p in pekerjaan if p["state"] == "RUNNING"]
    if not jalan:
        return "menyala, tapi belum ada pekerjaan yang jalan"
    mesin = _klien.get("http://flink-jobmanager:8081/overview").json()["taskmanagers"]
    return f"{mesin} pekerja, sudah jalan {jalan[0]['duration'] // 60000} menit"


def _http(alamat: str, keterangan: str) -> Callable[[], str]:
    def tanya() -> str:
        _klien.get(alamat).raise_for_status()
        return keterangan

    return tanya


def _spark() -> str:
    with socket.create_connection(("spark", 15002), timeout=2):
        return "siap menerima pekerjaan"


def _postgres() -> str:
    with postgres() as db:
        ukuran = db.execute("SELECT pg_size_pretty(pg_database_size(current_database())) AS u").fetchone()
    return f"database loket {ukuran['u']}"


def _clickhouse() -> str:
    n = clickhouse("SELECT count() AS n FROM etalase.pembayaran")[0]["n"]
    return f"{n:,} transaksi tersimpan".replace(",", ".")


ALAT: dict[str, tuple[str, Callable[[], str]]] = {
    "Kafka": ("", _kafka),
    "Flink": ("/flink/", _flink),
    "Iceberg": ("", _http("http://katalog:8181/v1/config", "katalog tabel siap")),
    "Spark": ("/spark/jobs/", _spark),
    "Trino": ("/ui/", _http("http://trino:8080/v1/info", "siap menjalankan SQL")),
    "ClickHouse": ("", _clickhouse),
    "Airflow": ("/airflow/", _http("http://airflow-api:8080/airflow/api/v2/version", "jadwalnya jalan")),
    "Superset": ("/dasbor/", _http("http://superset:8088/health", "dashboardnya siap")),
    "PostgreSQL": ("", _postgres),
    "Keycloak": ("/masuk/realms/rumah/account/", _http("http://keycloak:8080/masuk/realms/rumah", "login siap")),
}


def periksa_semua() -> list[dict]:
    def satu(nama: str) -> dict:
        tautan, tanya = ALAT[nama]
        try:
            return {"nama": nama, "hidup": True, "keterangan": tanya(), "tautan": tautan}
        except Exception:
            return {"nama": nama, "hidup": False, "keterangan": "tidak menjawab", "tautan": tautan}

    with ThreadPoolExecutor(len(ALAT)) as kerja:
        return list(kerja.map(satu, ALAT))

"""
Semua setelan dari luar dikumpulkan di satu tempat.

author: Rizky Alfaridzy
"""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Setelan:
    alamat: str = os.environ.get("ALAMAT", "https://localhost:8443")
    keycloak: str = os.environ.get("KEYCLOAK", "http://keycloak:8080/masuk")
    postgres: str = os.environ.get("POSTGRES", "postgresql://loket@postgres:5432/loket")
    kafka: str = os.environ.get("KAFKA", "kafka:9092")
    topik: str = os.environ.get("TOPIK", "pembayaran")
    trino: str = os.environ.get("TRINO", "http://trino:8080")
    clickhouse: str = os.environ.get("CLICKHOUSE", "http://clickhouse:8123")
    clickhouse_sandi: str = os.environ.get("SANDI_CH_LOKET", "")

    @property
    def penerbit(self) -> str:
        return f"{self.alamat}/masuk/realms/rumah"

    @property
    def kunci_publik(self) -> str:
        return f"{self.keycloak}/realms/rumah/protocol/openid-connect/certs"


setelan = Setelan()

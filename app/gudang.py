"""
Sambungan ke PostgreSQL, Trino, dan ClickHouse.

author: Rizky Alfaridzy
"""

from contextlib import contextmanager
from urllib.parse import urlparse

import httpx
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from trino.dbapi import connect

from .setelan import setelan

TABEL = """
CREATE TABLE IF NOT EXISTS pembayaran (
    id uuid PRIMARY KEY,
    waktu timestamptz NOT NULL,
    nasabah text NOT NULL,
    kota text NOT NULL,
    arah text NOT NULL CHECK (arah IN ('masuk', 'keluar')),
    nominal bigint NOT NULL CHECK (nominal > 0),
    keterangan text NOT NULL,
    petugas text NOT NULL,
    dikirim timestamptz,
    partisi int,
    urutan bigint
);
CREATE INDEX IF NOT EXISTS pembayaran_belum_dikirim ON pembayaran (waktu) WHERE dikirim IS NULL;

CREATE TABLE IF NOT EXISTS catatan_akses (
    nomor bigserial PRIMARY KEY,
    waktu timestamptz NOT NULL DEFAULT now(),
    akun text NOT NULL,
    peran text NOT NULL,
    tindakan text NOT NULL,
    sasaran text NOT NULL DEFAULT ''
);
CREATE OR REPLACE FUNCTION tolak_perubahan() RETURNS trigger LANGUAGE plpgsql AS
$$ BEGIN RAISE EXCEPTION 'catatan akses tidak boleh diubah atau dihapus'; END $$;
CREATE OR REPLACE TRIGGER catatan_akses_tetap BEFORE UPDATE OR DELETE OR TRUNCATE ON catatan_akses
    FOR EACH STATEMENT EXECUTE FUNCTION tolak_perubahan();
"""

kolam = ConnectionPool(
    setelan.postgres, min_size=1, max_size=8, open=False, kwargs={"row_factory": dict_row}, timeout=10
)


@contextmanager
def postgres():
    with kolam.connection() as sambungan:
        yield sambungan


def trino(perintah: str, isi: tuple = (), pengguna: str = "teller", orang: str = "") -> list[dict]:
    """Nilainya dikirim terpisah dari perintahnya, jadi tidak bisa dipakai menyisipkan SQL lain."""
    alamat = urlparse(setelan.trino)
    with connect(
        host=alamat.hostname, port=alamat.port, user=pengguna, catalog="rumah", source="loket",
        client_tags=[orang] if orang else None, timezone="Asia/Jakarta", request_timeout=60,
    ) as sambungan:
        baca = sambungan.cursor()
        baca.execute(perintah, isi or None)
        kolom = [k[0] for k in baca.description]
        return [dict(zip(kolom, baris, strict=True)) for baris in baca.fetchall()]


_klien = httpx.Client(timeout=10)


def clickhouse(perintah: str, **isi) -> list[dict]:
    jawab = _klien.post(
        setelan.clickhouse,
        params={"default_format": "JSON", "output_format_json_quote_64bit_integers": "0",
                **{f"param_{k}": v for k, v in isi.items()}},
        content=perintah,
        headers={"X-ClickHouse-User": "loket", "X-ClickHouse-Key": setelan.clickhouse_sandi},
    )
    jawab.raise_for_status()
    return jawab.json()["data"]

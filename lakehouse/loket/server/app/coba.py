"""
Halaman uji coba: menjalankan percobaan lakehouse di Trino, Spark, dan ClickHouse yang asli.
Cuma untuk admin data, dan cuma bisa mengubah tabel di skema coba.

author: Rizky Alfaridzy
"""

import logging
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated
from urllib.parse import urlparse

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from trino.dbapi import connect
from trino.exceptions import TrinoUserError

from .akses import Orang, boleh
from .gudang import kolam, postgres
from .percobaan import MENURUT_KODE, PERCOBAAN
from .setelan import setelan

log = logging.getLogger("coba")
WIB = timezone(timedelta(hours=7))
SPARK = os.environ.get("SPARK", "sc://spark:15002")
MAKS = 50


class Salah(Exception):
    """Kesalahan dari SQL-nya, aman ditampilkan ke orangnya."""


@asynccontextmanager
async def hidup(_: FastAPI):
    kolam.open(wait=True, timeout=60)
    yield
    kolam.close()


app = FastAPI(title="Uji coba", lifespan=hidup, docs_url=None, redoc_url=None, openapi_url=None)
Admin = Annotated[Orang, Depends(boleh("admin-data"))]


@app.exception_handler(HTTPException)
async def tolak(_: Request, galat: HTTPException):
    return JSONResponse({"pesan": galat.detail}, galat.status_code)


@app.exception_handler(Exception)
async def rusak(_: Request, galat: Exception):
    log.exception("permintaan gagal", exc_info=galat)
    return JSONResponse({"pesan": "Ada alat yang belum bisa dihubungi. Coba lagi sebentar."}, 503)


def rapi(nilai):
    if isinstance(nilai, datetime | date):
        return nilai.isoformat(sep=" ", timespec="seconds") if isinstance(nilai, datetime) else nilai.isoformat()
    if isinstance(nilai, Decimal):
        return int(nilai) if nilai == nilai.to_integral_value() else float(nilai)
    # angka di atas 2^53 dibulatkan browser, jadi dikirim sebagai teks
    if isinstance(nilai, int) and not isinstance(nilai, bool) and abs(nilai) > 2**53:
        return str(nilai)
    return nilai if isinstance(nilai, str | int | float | bool | None) else str(nilai)


def lewat_trino(sql: str):
    alamat = urlparse(setelan.trino)
    with connect(host=alamat.hostname, port=alamat.port, user="admin-data", catalog="rumah", source="ruang-coba",
                 timezone="Asia/Jakarta", request_timeout=90) as s:
        baca = s.cursor()
        try:
            baca.execute(sql)
            baris = baca.fetchmany(MAKS + 1)
        except TrinoUserError as galat:
            raise Salah(galat.message) from galat
        kolom = [k[0] for k in baca.description or []]
    if kolom == ["rows"]:
        return ["baris berubah"], baris
    return ([] if kolom == ["result"] else kolom), ([] if kolom == ["result"] else baris)


def lewat_spark(sql: str):
    from pyspark.errors import PySparkException
    from pyspark.sql import SparkSession

    sesi = SparkSession.builder.remote(SPARK).getOrCreate()
    try:
        data = sesi.sql(sql)
        return data.columns, [tuple(b) for b in data.limit(MAKS + 1).collect()] if data.columns else []
    except PySparkException as galat:
        raise Salah(str(galat).split("\n")[0][:300]) from galat


def lewat_clickhouse(sql: str):
    jawab = httpx.post(
        setelan.clickhouse, content=sql, timeout=60,
        params={"default_format": "JSONCompact", "output_format_json_quote_64bit_integers": "0"},
        headers={"X-ClickHouse-User": "coba", "X-ClickHouse-Key": os.environ.get("SANDI_CH_COBA", "")},
    )
    if jawab.status_code >= 400:
        raise Salah(jawab.text.split("\n")[0][:300])
    data = jawab.json()
    return [k["name"] for k in data["meta"]], data["data"][: MAKS + 1]


ALAT = {"Trino": lewat_trino, "Spark": lewat_spark, "ClickHouse": lewat_clickhouse}


def lengkapi(sql: str) -> str:
    """Versi sebelumnya dan letak berkasnya dibaca dari catatan tabelnya sendiri."""
    if "{versi}" in sql:
        _, baris = lewat_trino('SELECT snapshot_id FROM coba."saldo$history" ORDER BY made_current_at DESC LIMIT 2')
        if len(baris) < 2:
            raise Salah("Belum ada versi sebelumnya. Jalankan dulu langkah di atasnya.")
        sql = sql.replace("{versi}", str(baris[1][0]))
    if "{tadi}" in sql:
        # tiga menit lalu, atau sejak versi pertamanya kalau tabelnya lebih muda dari itu
        _, baris = lewat_trino(
            "SELECT date_trunc('second', greatest(min(made_current_at), current_timestamp - INTERVAL '3' MINUTE)) + INTERVAL '1' SECOND "
            'FROM perunggu."pembayaran$history"')
        if not baris or not baris[0][0]:
            raise Salah("Belum ada transaksi yang tercatat. Tunggu sebentar.")
        sql = sql.replace("{tadi}", f"TIMESTAMP '{baris[0][0].astimezone(WIB):%Y-%m-%d %H:%M:%S} Asia/Jakarta'")
    if "{lokasi}" in sql:
        _, baris = lewat_trino('SELECT file_path FROM coba."saldo$files" LIMIT 1')
        if not baris:
            raise Salah("Tabelnya belum ada. Jalankan dulu langkah pertama di Salah hapus.")
        sql = sql.replace("{lokasi}", re.sub("^file:/+", "/", baris[0][0]).split("/data/")[0])
    return sql


def kerjakan(alat: str, sql: str) -> dict:
    mulai = time.perf_counter()
    sql = lengkapi(sql)
    kolom, baris = ALAT[alat](sql)
    return {
        "sql": sql, "ms": round((time.perf_counter() - mulai) * 1000), "kolom": kolom,
        "baris": [[rapi(v) for v in b] for b in baris[:MAKS]], "terpotong": len(baris) > MAKS,
    }


def catat(orang: Orang, sasaran: str) -> None:
    with postgres() as db:
        db.execute("INSERT INTO catatan_akses (akun, peran, tindakan, sasaran) VALUES (%s, %s, 'uji coba', %s)",
                   (orang.akun, ", ".join(sorted(orang.peran)), sasaran[:200]))


@app.get("/sehat")
def sehat():
    return {"sehat": True}


@app.get("/coba-api/percobaan")
def daftar(_: Admin):
    return PERCOBAAN


@app.post("/coba-api/percobaan/{kode}/{urutan}")
def jalankan(kode: str, urutan: int, orang: Admin):
    percobaan = MENURUT_KODE.get(kode)
    if not percobaan or not 0 <= urutan < len(percobaan.langkah):
        raise HTTPException(404, "Percobaannya tidak ada.")
    langkah = percobaan.langkah[urutan]
    catat(orang, f"{kode}: {langkah.judul}")
    try:
        hasil = kerjakan(langkah.alat, langkah.sql)
    except Salah as galat:
        if langkah.harus_gagal:
            return {"sql": langkah.sql, "ms": 0, "kolom": ["jawaban Trino"], "baris": [[str(galat)]],
                    "terpotong": False, "artinya": langkah.artinya}
        raise HTTPException(422, str(galat)) from galat
    return {**hasil, "artinya": langkah.artinya}


class Bebas(BaseModel):
    sql: str = Field(min_length=1, max_length=4000)


@app.post("/coba-api/sql")
def bebas(isi: Bebas, orang: Admin):
    """SQL bebas tetap dibatasi aturan akses Trino: di luar skema coba cuma boleh membaca."""
    catat(orang, isi.sql)
    try:
        return kerjakan("Trino", isi.sql.strip().rstrip(";"))
    except Salah as galat:
        raise HTTPException(422, str(galat)) from galat

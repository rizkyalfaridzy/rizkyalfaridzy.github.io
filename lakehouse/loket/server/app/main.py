"""
Loket: mencari saldo nasabah, menerima setoran, dan mengikuti perjalanan uangnya
dari PostgreSQL, Kafka, ClickHouse, Iceberg, sampai laporan.

author: Rizky Alfaridzy
"""

import logging
import random
import re
import uuid
from contextlib import asynccontextmanager
from datetime import timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from trino.exceptions import TrinoUserError

from . import alat
from .akses import Orang, boleh, siapa
from .antrean import pengirim
from .gudang import TABEL, clickhouse, kolam, postgres, trino

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
WIB = timezone(timedelta(hours=7))
NOMOR = re.compile(r"^\d{7}$")
VIDEO = Path("/video")


@asynccontextmanager
async def hidup(_: FastAPI):
    kolam.open(wait=True, timeout=60)
    with postgres() as db:
        db.execute(TABEL)
    pengirim.start()
    yield
    pengirim.selesai = True
    pengirim.bangun.set()
    pengirim.join(timeout=15)
    kolam.close()


app = FastAPI(title="Loket", lifespan=hidup, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(HTTPException)
async def tolak(_: Request, galat: HTTPException):
    return JSONResponse({"pesan": galat.detail}, galat.status_code)


@app.exception_handler(Exception)
async def rusak(_: Request, galat: Exception):
    # rinciannya cuma masuk catatan server, tidak dikirim ke browser
    logging.getLogger("loket").exception("permintaan gagal", exc_info=galat)
    return JSONResponse({"pesan": "Ada alat yang belum bisa dihubungi. Coba lagi sebentar."}, 503)


def catat(orang: Orang, tindakan: str, sasaran: str = "") -> None:
    with postgres() as db:
        db.execute(
            "INSERT INTO catatan_akses (akun, peran, tindakan, sasaran) VALUES (%s, %s, %s, %s)",
            (orang.akun, ", ".join(sorted(orang.peran)), tindakan, sasaran),
        )


Teller = Annotated[Orang, Depends(boleh("teller", "admin-data"))]
Analis = Annotated[Orang, Depends(boleh("analis", "admin-data"))]
Admin = Annotated[Orang, Depends(boleh("admin-data"))]


@app.get("/sehat")
def sehat():
    with postgres() as db:
        db.execute("SELECT 1")
    return {"sehat": True}


@app.get("/api/saya")
def saya(orang: Annotated[Orang, Depends(siapa)]):
    return {"nama": orang.nama, "akun": orang.akun, "peran": sorted(orang.peran)}


@app.get("/api/alat")
def semua_alat(_: Annotated[Orang, Depends(siapa)]):
    return alat.periksa_semua()


# ---------------------------------------------------------------- loket
def cari_nasabah(nomor: str) -> dict:
    if not NOMOR.match(nomor):
        raise HTTPException(422, "Nomor nasabah terdiri dari tujuh angka.")
    baris = trino("SELECT nomor, nama, kota, saldo, sampai FROM emas.saldo_nasabah WHERE nomor = ?", (nomor,))
    if not baris:
        raise HTTPException(404, "Nomor itu tidak ada di daftar nasabah.")
    return baris[0]


@app.get("/api/contoh-nomor")
def contoh_nomor(_: Teller):
    return {"nomor": str(random.randint(1_000_001, 1_000_400))}


@app.get("/api/nasabah/{nomor}")
def nasabah(nomor: str, orang: Teller):
    """Saldo tutup buku dari Iceberg, ditambah transaksi sesudahnya dari ClickHouse."""
    data = cari_nasabah(nomor)
    catat(orang, "melihat saldo", nomor)
    sampai = data.pop("sampai")
    batas = sampai.astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S") if sampai else "2000-01-01 00:00:00"
    baru = clickhouse(
        """SELECT sumIf(nominal, arah = 'masuk') AS masuk, sumIf(nominal, arah = 'keluar') AS keluar, count() AS jumlah
           FROM etalase.pembayaran WHERE nasabah = {n:String} AND tiba > {b:DateTime('Asia/Jakarta')}""",
        n=nomor, b=batas,
    )[0]
    terakhir = clickhouse(
        """SELECT id, formatDateTime(waktu, '%d/%m %H:%i:%S') AS waktu, kanal, arah, nominal, keterangan
           FROM etalase.pembayaran WHERE nasabah = {n:String} ORDER BY etalase.pembayaran.waktu DESC LIMIT 8""",
        n=nomor,
    )
    return {
        **data,
        "sampai": sampai and sampai.astimezone(WIB).isoformat(),
        "sesudahnya": baru,
        "saldo_sekarang": data["saldo"] + baru["masuk"] - baru["keluar"],
        "terakhir": terakhir,
    }


class Pembayaran(BaseModel):
    nasabah: str = Field(pattern=r"^\d{7}$")
    arah: Literal["masuk", "keluar"]
    nominal: int = Field(gt=0, le=50_000_000)
    keterangan: str = Field(default="Setor tunai di cabang", max_length=60)


@app.post("/api/pembayaran", status_code=201)
def bayar(isi: Pembayaran, orang: Teller):
    data = cari_nasabah(isi.nasabah)
    kode = uuid.uuid4()
    with postgres() as db:
        db.execute(
            """INSERT INTO pembayaran (id, waktu, nasabah, kota, arah, nominal, keterangan, petugas)
               VALUES (%s, now(), %s, %s, %s, %s, %s, %s)""",
            (kode, isi.nasabah, data["kota"], isi.arah, isi.nominal, isi.keterangan.strip() or "Tanpa keterangan", orang.akun),
        )
    pengirim.bangun.set()
    catat(orang, "setoran" if isi.arah == "masuk" else "penarikan", isi.nasabah)
    return {"id": str(kode)}


@app.get("/api/pembayaran/{kode}/jejak")
def jejak(kode: uuid.UUID, _: Teller):
    """Sudah sampai mana uangnya. Tiap tempat ditanya langsung ke alatnya."""
    with postgres() as db:
        b = db.execute("SELECT * FROM pembayaran WHERE id = %s", (kode,)).fetchone()
    if not b:
        raise HTTPException(404, "Pembayarannya tidak ditemukan.")
    jam = lambda w: w.astimezone(WIB).strftime("%H:%M:%S.%f")[:-4] if w else None  # noqa: E731
    hasil = {
        "postgres": {"jam": jam(b["waktu"]), "isi": "Dicatat di database loket"},
        "kafka": None, "clickhouse": None, "iceberg": None, "laporan": None,
    }
    if b["dikirim"]:
        hasil["kafka"] = {"jam": jam(b["dikirim"]), "isi": f"Partisi {b['partisi']}, antrean nomor {b['urutan']}"}
    etalase = clickhouse(
        "SELECT formatDateTime(tiba, '%H:%i:%S.%f') AS jam FROM etalase.pembayaran WHERE id = {k:String} LIMIT 1", k=str(kode)
    )
    if etalase:
        hasil["clickhouse"] = {"jam": etalase[0]["jam"][:11], "isi": "Sudah terlihat di dashboard langsung"}
    hari = b["waktu"].astimezone(WIB)
    rak = trino(
        """SELECT p."$path" AS berkas, p.diterima FROM perunggu.pembayaran p
           WHERE p.id = ? AND p.waktu BETWEEN ? AND ?""",
        (str(kode), hari - timedelta(minutes=1), hari + timedelta(minutes=1)), pengguna="admin-data",
    )
    if rak:
        versi = trino(
            """SELECT snapshot_id, committed_at FROM perunggu."pembayaran$snapshots"
               WHERE committed_at >= ? ORDER BY committed_at LIMIT 1""",
            (rak[0]["diterima"],), pengguna="admin-data",
        )
        hasil["iceberg"] = {
            "jam": jam(versi[0]["committed_at"]) if versi else None,
            "isi": f"Versi {versi[0]['snapshot_id'] if versi else '-'}",
            "berkas": rak[0]["berkas"].split("/lakehouse/")[-1],
        }
        laporan = trino("SELECT sampai FROM emas.saldo_nasabah WHERE nomor = ?", (b["nasabah"],))
        if laporan and laporan[0]["sampai"] and laporan[0]["sampai"] >= rak[0]["diterima"]:
            hasil["laporan"] = {"jam": jam(laporan[0]["sampai"]), "isi": "Ikut dihitung di tutup buku"}
    return {"nominal": b["nominal"], "arah": b["arah"], "nasabah": b["nasabah"], "tempat": hasil}


# ---------------------------------------------------------------- analis
@app.get("/api/total")
def total(orang: Analis):
    catat(orang, "melihat total per kota")
    kota = trino(
        """SELECT kota, saldo, masuk, keluar, transaksi, nasabah FROM emas.saldo_harian
           WHERE tanggal = (SELECT max(tanggal) FROM emas.saldo_harian) ORDER BY saldo DESC""",
        pengguna="analis", orang=orang.akun,
    )
    harian = trino(
        """SELECT CAST(tanggal AS varchar) AS tanggal, sum(saldo) AS saldo, sum(masuk) AS masuk, sum(keluar) AS keluar
           FROM emas.saldo_harian GROUP BY tanggal ORDER BY tanggal""",
        pengguna="analis", orang=orang.akun,
    )
    return {"kota": kota, "harian": harian}


@app.get("/api/langsung")
def langsung(_: Analis):
    """Lima belas menit terakhir, langsung dari ClickHouse."""
    return clickhouse(
        """SELECT formatDateTime(menit, '%H:%i') AS jam, sumIf(nominal, arah = 'masuk') AS masuk,
                  sumIf(nominal, arah = 'keluar') AS keluar, sum(jumlah) AS transaksi
           FROM etalase.per_menit WHERE per_menit.menit >= now() - INTERVAL 15 MINUTE
           GROUP BY per_menit.menit ORDER BY per_menit.menit"""
    )


# ---------------------------------------------------------------- video
def dari_video(perintah: str, orang: Orang) -> list[dict]:
    try:
        return trino(perintah, pengguna="analis", orang=orang.akun)
    except TrinoUserError as galat:
        if galat.error_name in ("TABLE_NOT_FOUND", "SCHEMA_NOT_FOUND"):
            raise HTTPException(404, "Videonya belum dibaca. Ketik ./jalan.sh video di terminal.") from galat
        raise


@app.get("/api/video/{nama}")
def video(nama: Literal["kebun.mp4", "antrean.mp4"], _: Analis):
    """Videonya tetap di NAS. Browser boleh minta sepotong saja, jadi bisa langsung lompat ke detik mana pun."""
    berkas = VIDEO / nama
    if not berkas.exists():
        raise HTTPException(404, "Videonya belum ada di NAS.")
    return FileResponse(berkas, media_type="video/mp4", headers={"Cache-Control": "private, max-age=3600"})


@app.get("/api/kebun")
def kebun(orang: Analis):
    hilang = dari_video("SELECT baris, nomor, detik, u, v FROM kamera.pohon_hilang ORDER BY detik", orang)
    catat(orang, "melihat video kebun")
    jumlah = dari_video("SELECT (SELECT count(*) FROM kamera.tanam) AS tercatat, (SELECT count(*) FROM kamera.pohon) AS terlihat", orang)
    return {**jumlah[0], "hilang": hilang}


@app.get("/api/antrean")
def antrean(orang: Analis):
    semua = dari_video("SELECT jam * 60 + menit AS menit, orang, detik FROM kamera.antrean ORDER BY detik", orang)
    catat(orang, "melihat video antrean")
    jam = dari_video(
        """SELECT jam, avg(CAST(orang AS double)) AS rata, max(orang) AS paling_panjang, max_by(menit, orang) AS menit, max_by(detik, orang) AS detik
           FROM kamera.antrean GROUP BY jam ORDER BY jam""", orang)
    return {"menit": semua, "jam": jam}


# ---------------------------------------------------------------- admin data
@app.get("/api/nasabah")
def daftar_nasabah(cari: str, orang: Admin):
    catat(orang, "mencari nama", cari[:60])
    return trino(
        "SELECT nomor, nama, kota, saldo FROM emas.saldo_nasabah WHERE lower(nama) LIKE ? ESCAPE '!' ORDER BY saldo DESC LIMIT 20",
        ("%" + re.sub(r"([!%_])", r"!\1", cari.lower()) + "%",), pengguna="admin-data", orang=orang.akun,
    )


@app.get("/api/catatan-akses")
def catatan(_: Admin):
    with postgres() as db:
        return db.execute(
            """SELECT nomor, to_char(waktu AT TIME ZONE 'Asia/Jakarta', 'DD/MM HH24:MI:SS') AS waktu, akun, peran, tindakan, sasaran
               FROM catatan_akses ORDER BY nomor DESC LIMIT 60"""
        ).fetchall()

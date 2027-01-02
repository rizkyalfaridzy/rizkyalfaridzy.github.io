"""
Asisten yang membaca dashboard. Modelnya bisa dipilih: yang jalan di komputer ini sendiri,
atau yang lebih pintar di luar lewat kunci gratis. Cara kerjanya sama:
  1. Model memilih grafik mana yang bisa menjawab pertanyaannya.
  2. Datanya diambil lewat MCP Superset, memakai token orang yang bertanya.
  3. Semua angka dihitung Python, bukan model. Model bahasa pandai menulis, tapi sering salah hitung.
  4. Model menuliskan jawabannya dalam beberapa kalimat.
  5. Tiap angka di jawabannya dicocokkan lagi. Kalau ada satu saja yang tidak berasal dari data, jawabannya dibuang.

author: Rizky Alfaridzy
"""

import json
import logging
import os
import re
import time
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastmcp import Client
from pydantic import BaseModel, Field

from .akses import Orang, siapa
from .fakta import angka_asing, rangkum

log = logging.getLogger("asisten")
MODEL = os.environ.get("MODEL") or "http://model:8080"
# nama model di luar, misalnya gemini-helium. Kosong berarti memakai yang lokal
MODEL_LUAR = os.environ.get("MODEL_LUAR", "")
MCP = os.environ.get("MCP", "http://superset-mcp:5008/mcp")
MAKS_GRAFIK = 3
# makin panjang yang dibaca model, makin lama ia menjawab
MAKS_FAKTA = 14


@asynccontextmanager
async def hidup(app: FastAPI):
    async with httpx.AsyncClient(base_url=MODEL, timeout=httpx.Timeout(180, connect=5)) as klien:
        app.state.model = klien
        yield


app = FastAPI(title="Asisten", lifespan=hidup, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(HTTPException)
async def tolak(_: Request, galat: HTTPException):
    return JSONResponse({"pesan": galat.detail}, galat.status_code)


async def tulis(klien: httpx.AsyncClient, perintah: str, isi: str, maks: int, tata: str = "", jalur: int = 0) -> str:
    """
    Satu permintaan ke model, dengan bentuk yang dipakai hampir semua penyedia.

    Jalurnya dipisah supaya daftar grafik yang panjang tetap diingat model lokal, jadi pertanyaan berikutnya lebih cepat.
    """
    badan = {"messages": [{"role": "system", "content": perintah}, {"role": "user", "content": isi}], "temperature": 0.2}
    if MODEL_LUAR:
        # model di luar berpikir dulu sebelum menulis, dan itu ikut dihitung dalam batas panjangnya
        badan |= {"model": MODEL_LUAR, "max_tokens": 4000, "reasoning_effort": "low"}
    else:
        badan |= {"max_tokens": maks, "top_p": 0.9, "seed": 7, "cache_prompt": True, "id_slot": jalur,
                  "chat_template_kwargs": {"enable_thinking": False}}
        if tata:
            badan["grammar"] = tata
    jawab = await klien.post("/v1/chat/completions", json=badan)
    jawab.raise_for_status()
    return (jawab.json()["choices"][0]["message"]["content"] or "").strip()


PERINTAH_PILIH = """Anda memilih grafik yang bisa menjawab pertanyaan.
Jawab dengan nomornya saja, satu sampai tiga nomor dipisah koma, yang paling tepat di depan.
Kalau pertanyaannya tidak ada hubungannya dengan grafik mana pun, jawab 0.
Uang yang ditarik, dibelanjakan, atau dikirim itu uang keluar. Uang yang disetor atau diterima itu uang masuk."""


async def pilih_grafik(klien: httpx.AsyncClient, tanya: str, daftar: list[dict]) -> list[dict]:
    menu = "\n".join(f"{i}. {g['slice_name']}. {g.get('description') or ''}".strip() for i, g in enumerate(daftar, 1))
    nomor = " | ".join(f'"{i}"' for i in range(1, len(daftar) + 1))
    # model lokal dipaksa menulis nomor saja, jadi tidak bisa menjawab di luar daftar
    tata = 'root ::= "0" | nomor' + ' (", " nomor)?' * (MAKS_GRAFIK - 1) + f"\nnomor ::= {nomor}"
    jawab = await tulis(klien, PERINTAH_PILIH, f"Grafik yang tersedia:\n{menu}\n\nPertanyaan: {tanya}", 20, tata, jalur=1)
    dipilih = dict.fromkeys(int(n) for n in re.findall(r"\d+", jawab) if 0 < int(n) <= len(daftar))
    return [daftar[n - 1] for n in list(dipilih)[:MAKS_GRAFIK]]


def bagi_rata(per_grafik: list[list[str]]) -> list[str]:
    """Tiap grafik mendapat tempat, supaya yang pertama tidak menghabiskan semuanya."""
    jatah, sisa = MAKS_FAKTA // max(len(per_grafik), 1), []
    hasil = []
    for fakta in per_grafik:
        hasil += fakta[:jatah]
        sisa += fakta[jatah:]
    return hasil + sisa[:MAKS_FAKTA - len(hasil)]


PERINTAH_TULIS = """Anda menjelaskan data ke orang yang tidak mengerti data, dalam bahasa Indonesia sehari-hari.
Aturannya:
- Jawab pertanyaannya langsung di kalimat pertama. Pakai fakta yang paling cocok dengan pertanyaannya saja.
- Paling banyak empat kalimat pendek. Tanpa judul, tanpa daftar, tanpa tebal.
- Pakai cuma angka yang ada di FAKTA, tulis persis seperti di sana. Jangan menghitung apa pun sendiri.
- Jangan menebak penyebabnya. Kalau faktanya tidak cukup untuk menjawab, katakan tidak cukup.
Artinya: uang keluar itu yang ditarik, dibelanjakan, atau dikirim nasabah. Uang masuk itu yang disetor atau diterima. Simpanan itu jumlah saldo."""


async def ambil_fakta(superset: Client, dipilih: list[dict]) -> list[str]:
    per_grafik = []
    for g in dipilih:
        jawab = await superset.call_tool("get_chart_data", {"request": {"identifier": g["id"], "limit": 1000, "format": "json"}})
        try:
            per_grafik.append(rangkum(g["slice_name"], json.loads(jawab.content[0].text)))
        except ValueError:
            # satu grafik bermasalah tidak boleh menggagalkan yang lain
            log.warning("%s tidak bisa dibaca: %s", g["slice_name"], jawab.content[0].text[:200])
    return bagi_rata(per_grafik)


async def jalankan(app: FastAPI, tanya: str, token: str, orang: Orang):
    """Tiap langkah dikirim begitu selesai, supaya orangnya melihat apa yang sedang dikerjakan."""
    mulai = time.perf_counter()

    def kirim(langkah: str, **isi) -> str:
        return json.dumps({"langkah": langkah, "detik": round(time.perf_counter() - mulai, 1), **isi}, ensure_ascii=False) + "\n"

    klien: httpx.AsyncClient = app.state.model
    try:
        async with Client(MCP, auth=token) as superset:
            kolom = ["id", "slice_name", "description"]
            jawab = await superset.call_tool("list_charts", {"request": {"page": 1, "page_size": 50, "select_columns": kolom}})
            daftar = json.loads(jawab.content[0].text)["charts"]
            if not daftar:
                yield kirim("gagal", pesan="Tidak ada grafik yang boleh Anda lihat.")
                return
            yield kirim("daftar", isi=f"{len(daftar)} grafik boleh dilihat {orang.akun}")
            dipilih = await pilih_grafik(klien, tanya, daftar)
            if not dipilih:
                yield kirim("gagal", pesan="Itu tidak ada di dashboard ini. "
                            "Coba tanya soal simpanan, uang masuk dan keluar, uang tunai, atau panen sawit.")
                return
            yield kirim("pilih", isi=[g["slice_name"] for g in dipilih])
            fakta = await ambil_fakta(superset, dipilih)
            yield kirim("hitung", isi=fakta)
    except httpx.HTTPStatusError as galat:
        yield kirim("gagal", pesan=alasan(galat))
        return
    except Exception as galat:
        log.warning("gagal mengambil data: %s", galat)
        yield kirim("gagal", pesan="Superset atau modelnya belum menjawab. Coba lagi sebentar.")
        return

    isi = "FAKTA:\n" + "\n".join(f"- {f}" for f in fakta) + f"\n\nPERTANYAAN: {tanya}"
    for putaran in range(2):
        try:
            tulisan = await tulis(klien, PERINTAH_TULIS, isi, 260)
        except httpx.HTTPError as galat:
            log.warning("model tidak menjawab: %s", galat)
            break
        asing = angka_asing(tulisan, [tanya, *fakta])
        if tulisan and not asing:
            yield kirim("jawab", isi=tulisan, putaran=putaran + 1)
            return
        yield kirim("buang", isi=tulisan, asing=asing)
        isi += f"\n\nJawaban sebelumnya ditolak karena menyebut angka yang tidak ada di FAKTA: {', '.join(asing)}. Tulis ulang tanpa angka itu."
    yield kirim("polos", isi=fakta[:5])


def alasan(galat: httpx.HTTPStatusError) -> str:
    kode = galat.response.status_code
    log.warning("model menjawab %s: %s", kode, galat.response.text[:300])
    if kode == 429:
        return "Jatah gratis modelnya sedang habis. Coba lagi beberapa saat, atau ketik ./jalan.sh ai lokal di terminal."
    if kode in (400, 401, 403) and MODEL_LUAR:
        return "Kuncinya ditolak. Periksa lagi kuncinya, atau ketik ./jalan.sh ai lokal di terminal."
    return "Modelnya sedang bermasalah. Coba lagi sebentar."


class Pertanyaan(BaseModel):
    tanya: str = Field(min_length=4, max_length=300)


@app.get("/sehat")
def sehat():
    return {"sehat": True}


@app.get("/asisten-api/model")
async def model(_: Annotated[Orang, Depends(siapa)]):
    try:
        if MODEL_LUAR:
            jawab = await app.state.model.get("/sehat", timeout=4)
            jawab.raise_for_status()
            return {"siap": True, "luar": True, "nama": MODEL_LUAR.split("/")[-1].replace("-", " ").title()}
        jawab = await app.state.model.get("/v1/models", timeout=4)
        jawab.raise_for_status()
        return {"siap": True, "luar": False, "nama": jawab.json()["data"][0]["id"].split("/")[-1]}
    except httpx.HTTPError:
        return {"siap": False, "luar": bool(MODEL_LUAR), "nama": None}


@app.post("/asisten-api/tanya")
async def tanya(isi: Pertanyaan, orang: Annotated[Orang, Depends(siapa)], authorization: Annotated[str, Header()]):
    return StreamingResponse(
        jalankan(app, isi.tanya, authorization.split(" ", 1)[1], orang), media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )

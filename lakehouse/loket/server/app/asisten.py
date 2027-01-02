"""
Asisten yang membaca dashboard, memakai model bahasa yang jalan di komputer ini sendiri.

Pembagian tugasnya sengaja dibuat begini, karena model kecil pandai menulis tapi tidak pandai berhitung:
  1. Model memilih grafik mana yang bisa menjawab pertanyaannya.
  2. Datanya diambil lewat MCP Superset, memakai token orang yang bertanya.
  3. Semua angka dihitung Python, bukan model.
  4. Model menuliskan artinya dalam beberapa kalimat.
  5. Tiap angka di tulisannya dicocokkan lagi. Kalau ada satu saja yang tidak berasal dari data, tulisannya dibuang.

author: Rizky Alfaridzy
"""

import json
import logging
import os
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
MODEL = os.environ.get("MODEL", "http://model:8080")
MCP = os.environ.get("MCP", "http://superset-mcp:5008/mcp")
MAKS_GRAFIK = 3


@asynccontextmanager
async def hidup(app: FastAPI):
    async with httpx.AsyncClient(base_url=MODEL, timeout=httpx.Timeout(180, connect=5)) as klien:
        app.state.model = klien
        yield


app = FastAPI(title="Asisten", lifespan=hidup, docs_url=None, redoc_url=None, openapi_url=None)


@app.exception_handler(HTTPException)
async def tolak(_: Request, galat: HTTPException):
    return JSONResponse({"pesan": galat.detail}, galat.status_code)


async def tulis(klien: httpx.AsyncClient, perintah: str, isi: str, maks: int, bentuk: dict | None = None) -> tuple[str, dict]:
    """Satu permintaan ke model lokal. Kalau bentuknya ditentukan, model tidak bisa menjawab di luar bentuk itu."""
    badan = {
        "messages": [{"role": "system", "content": perintah}, {"role": "user", "content": isi}],
        "max_tokens": maks, "temperature": 0.2, "top_p": 0.9, "seed": 7, "cache_prompt": True,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if bentuk:
        badan["response_format"] = {"type": "json_schema", "json_schema": {"name": "jawaban", "strict": True, "schema": bentuk}}
    jawab = await klien.post("/v1/chat/completions", json=badan)
    jawab.raise_for_status()
    data = jawab.json()
    return data["choices"][0]["message"]["content"].strip(), data.get("timings", {})


async def pilih_grafik(klien: httpx.AsyncClient, tanya: str, daftar: list[dict]) -> list[dict]:
    menu = "\n".join(f"{g['id']}. {g['slice_name']}" for g in daftar)
    nomor = [g["id"] for g in daftar]
    jawab, _ = await tulis(
        klien,
        "Anda memilih grafik yang bisa menjawab pertanyaan. Pilih satu sampai tiga nomor, yang paling tepat di depan.",
        f"Grafik yang tersedia:\n{menu}\n\nPertanyaan: {tanya}",
        60,
        {"type": "object", "required": ["nomor"], "additionalProperties": False,
         "properties": {"nomor": {"type": "array", "minItems": 1, "maxItems": MAKS_GRAFIK, "items": {"enum": nomor}}}},
    )
    dipilih = list(dict.fromkeys(json.loads(jawab)["nomor"]))
    return [g for n in dipilih for g in daftar if g["id"] == n]


PERINTAH_TULIS = """Anda menjelaskan data ke orang yang tidak mengerti data, dalam bahasa Indonesia sehari-hari.
Aturannya:
- Jawab pertanyaannya langsung di kalimat pertama.
- Paling banyak empat kalimat pendek. Tanpa judul, tanpa daftar, tanpa tebal.
- Pakai cuma angka yang ada di FAKTA, tulis persis seperti di sana. Jangan menghitung apa pun sendiri.
- Jangan menebak penyebabnya. Kalau faktanya tidak cukup untuk menjawab, katakan tidak cukup."""


async def jalankan(app: FastAPI, tanya: str, token: str, orang: Orang):
    """Tiap langkah dikirim begitu selesai, supaya orangnya melihat apa yang sedang dikerjakan."""
    mulai = time.perf_counter()

    def kirim(langkah: str, **isi) -> str:
        return json.dumps({"langkah": langkah, "detik": round(time.perf_counter() - mulai, 1), **isi}, ensure_ascii=False) + "\n"

    klien: httpx.AsyncClient = app.state.model
    try:
        async with Client(MCP, auth=token) as superset:
            jawab = await superset.call_tool("list_charts", {"request": {"page": 1, "page_size": 50, "select_columns": ["id", "slice_name"]}})
            daftar = json.loads(jawab.content[0].text)["charts"]
            if not daftar:
                yield kirim("gagal", pesan="Tidak ada grafik yang boleh Anda lihat.")
                return
            yield kirim("daftar", isi=f"{len(daftar)} grafik boleh dilihat {orang.akun}")

            dipilih = await pilih_grafik(klien, tanya, daftar)
            yield kirim("pilih", isi=[g["slice_name"] for g in dipilih])

            fakta = []
            for g in dipilih:
                jawab = await superset.call_tool("get_chart_data", {"request": {"identifier": g["id"], "limit": 1000, "format": "json"}})
                fakta += rangkum(g["slice_name"], json.loads(jawab.content[0].text))
            yield kirim("hitung", isi=fakta)
    except Exception as galat:
        log.warning("gagal mengambil data: %s", galat)
        yield kirim("gagal", pesan="Superset atau modelnya belum menjawab. Coba lagi sebentar.")
        return

    isi = "FAKTA:\n" + "\n".join(f"- {f}" for f in fakta) + f"\n\nPERTANYAAN: {tanya}"
    for putaran in range(2):
        try:
            tulisan, laju = await tulis(klien, PERINTAH_TULIS, isi, 260)
        except httpx.HTTPError as galat:
            log.warning("model tidak menjawab: %s", galat)
            break
        asing = angka_asing(tulisan, [tanya, *fakta])
        if not asing:
            yield kirim("jawab", isi=tulisan, laju=round(laju.get("predicted_per_second", 0), 1), putaran=putaran + 1)
            return
        yield kirim("buang", isi=tulisan, asing=asing)
        isi += f"\n\nJawaban sebelumnya ditolak karena menyebut angka yang tidak ada di FAKTA: {', '.join(asing)}. Tulis ulang tanpa angka itu."
    yield kirim("polos", isi=fakta[:5])


class Pertanyaan(BaseModel):
    tanya: str = Field(min_length=4, max_length=300)


@app.get("/sehat")
def sehat():
    return {"sehat": True}


@app.get("/asisten-api/model")
async def model(_: Annotated[Orang, Depends(siapa)]):
    try:
        jawab = await app.state.model.get("/v1/models", timeout=4)
        jawab.raise_for_status()
        return {"siap": True, "nama": jawab.json()["data"][0]["id"].split("/")[-1]}
    except httpx.HTTPError:
        return {"siap": False, "nama": None}


@app.post("/asisten-api/tanya")
async def tanya(isi: Pertanyaan, orang: Annotated[Orang, Depends(siapa)], authorization: Annotated[str, Header()]):
    return StreamingResponse(
        jalankan(app, isi.tanya, authorization.split(" ", 1)[1], orang), media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )

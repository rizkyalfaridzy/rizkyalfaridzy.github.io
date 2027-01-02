"""
Masuk sebagai ketiga akun lewat Keycloak, memeriksa pintu mana yang terbuka untuk siapa,
mengikuti satu setoran dari PostgreSQL sampai laporan, lalu menjalankan semua percobaan.

Cuma memakai pustaka bawaan Python, jadi bisa jalan di mana saja.

author: Rizky Alfaridzy
"""

import html
import http.cookiejar
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent.parent


def setelan() -> dict:
    berkas = DI_SINI / ".env"
    isi = dict(b.split("=", 1) for b in berkas.read_text().splitlines() if "=" in b) if berkas.exists() else {}
    return {**isi, **os.environ}


S = setelan()
ALAMAT = S.get("ALAMAT_UJI", S["ALAMAT"])
hitung = {"lulus": 0, "gagal": 0}


def hasil(benar: bool, kalimat: str) -> bool:
    hitung["lulus" if benar else "gagal"] += 1
    warna, kata = ("32", "lulus") if benar else ("31", "gagal")
    print(f"  \033[{warna}m{kata}\033[0m  {kalimat}", flush=True)
    return benar


class TidakIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_, **__):
        return None


class Tamu:
    """Satu browser kecil dengan cookie-nya sendiri."""

    def __init__(self) -> None:
        ca = S.get("CA_UJI")
        aman = ssl.create_default_context(cafile=ca) if ca else ssl._create_unverified_context()
        kue = urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        pintu = urllib.request.HTTPSHandler(context=aman)
        tanpa_perantara = urllib.request.ProxyHandler({})
        self.ikut = urllib.request.build_opener(tanpa_perantara, pintu, kue)
        self.diam = urllib.request.build_opener(tanpa_perantara, pintu, kue, TidakIkut())

    def buka(self, jalur: str, isi: dict | None = None, *, ikut: bool = True, form: bool = False):
        alamat = jalur if jalur.startswith("http") else ALAMAT + jalur
        data, kepala = None, {"Accept": "application/json, text/html"}
        if isi is not None:
            data = urllib.parse.urlencode(isi).encode() if form else json.dumps(isi).encode()
            kepala["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
        permintaan = urllib.request.Request(alamat, data=data, headers=kepala)
        try:
            jawab = (self.ikut if ikut else self.diam).open(permintaan, timeout=120)
            return jawab.status, jawab.read().decode("utf-8", "replace"), jawab.geturl()
        except urllib.error.HTTPError as galat:
            return galat.code, galat.read().decode("utf-8", "replace"), galat.headers.get("Location") or alamat

    def masuk(self, akun: str, lewat: str = "/oauth2/start?rd=/") -> bool:
        _, halaman, alamat = self.buka(lewat)
        formulir = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', halaman)
        if not formulir:
            # sudah pernah masuk di aplikasi lain, jadi tidak ditanya lagi
            return alamat.startswith(ALAMAT) and "/masuk/" not in alamat
        kode, _, alamat = self.buka(
            html.unescape(formulir[1]), {"username": akun, "password": S["SANDI_DEMO"], "credentialId": ""}, form=True
        )
        return kode == 200 and "/masuk/" not in alamat

    def data(self, jalur: str, isi: dict | None = None):
        kode, teks, _ = self.buka(jalur, isi)
        return kode, json.loads(teks) if teks[:1] in "[{" else teks


def pintu(tamu: dict[str, Tamu]) -> None:
    print("Pintu")
    asing = Tamu()
    hasil(asing.buka("/api/saya")[0] == 401, "tanpa login, data tidak keluar sama sekali")
    kode, _, tujuan = asing.buka("/flink/", ikut=False)
    hasil(kode == 302 and "/oauth2/start" in tujuan, "tanpa login, layar Flink mengantar ke halaman masuk")
    for akun, t in tamu.items():
        hasil(t.masuk(akun), f"{akun} masuk lewat Keycloak")

    daftar = {
        "/api/nasabah/1000123": (200, 403, 200),
        "/api/total": (403, 200, 200),
        "/api/catatan-akses": (403, 403, 200),
        "/coba-api/percobaan": (403, 403, 200),
        "/flink/overview": (403, 403, 200),
        "/spark/jobs/": (403, 403, 200),
        "/ui/": (403, 403, 200),
    }
    for jalur, harusnya in daftar.items():
        nyatanya = tuple(t.buka(jalur)[0] for t in tamu.values())
        hasil(nyatanya == harusnya, f"{jalur}: teller, analis, admin dijawab {nyatanya}")


def setoran(budi: Tamu) -> None:
    print("Perjalanan satu setoran")
    nomor = "1000123"
    _, sebelum = budi.data(f"/api/nasabah/{nomor}")
    kode, jawab = budi.data("/api/pembayaran", {"nasabah": nomor, "arah": "masuk", "nominal": 125_000, "keterangan": "Uji <b>setoran</b>"})
    if not hasil(kode == 201, "teller menerima setoran Rp125.000"):
        print(jawab)
        return
    mulai, sampai = time.time(), {}
    batas = {"kafka": 15, "clickhouse": 40, "iceberg": 60}
    while time.time() - mulai < 75 and not {"kafka", "clickhouse", "iceberg"} <= sampai.keys():
        _, jejak = budi.data(f"/api/pembayaran/{jawab['id']}/jejak")
        if isinstance(jejak, dict) and "tempat" in jejak:
            for tempat, isi in jejak["tempat"].items():
                if isi and tempat not in sampai:
                    sampai[tempat] = time.time() - mulai
        time.sleep(0.7)
    for tempat, maks in batas.items():
        hasil(tempat in sampai and sampai[tempat] < maks, f"sampai di {tempat} dalam {sampai.get(tempat, 0):.1f} detik")
    time.sleep(2)
    _, sesudah = budi.data(f"/api/nasabah/{nomor}")
    hasil(any(t["id"] == jawab["id"] for t in sesudah["terakhir"]), "setorannya muncul di riwayat nasabah")
    naik = sesudah["saldo_sekarang"] - sebelum["saldo_sekarang"]
    hasil(naik >= 125_000 - 2_000_000, f"saldonya ikut berubah, selisih Rp{naik:,}".replace(",", "."))


def percobaan(dewi: Tamu) -> None:
    print("Ruang coba")
    _, semua = dewi.data("/coba-api/percobaan")
    urut = sorted(semua, key=lambda p: 0 if p["kode"] == "balik" else 1)
    isi = {}
    for p in urut:
        for i, langkah in enumerate(p["langkah"]):
            kode, jawab = dewi.data(f"/coba-api/percobaan/{p['kode']}/{i}", {})
            isi[p["kode"], i] = jawab
            if kode != 200:
                hasil(False, f"{p['judul']}, {langkah['judul']} ({langkah['alat']}): {jawab}")
                break
        else:
            hasil(True, f"{p['judul']}: {len(p['langkah'])} langkah jalan")
    try:
        hasil(isi["balik", 2]["baris"] != isi["balik", 4]["baris"] and isi["balik", 4]["baris"][0][0] == 20_000,
              f"yang terhapus kembali lengkap: {isi['balik', 2]['baris'][0][0]} jadi {isi['balik', 4]['baris'][0][0]} nasabah")
        hasil(isi["acid", 0]["baris"] == isi["acid", 2]["baris"], "penulisan yang gagal tidak meninggalkan bekas")
        total = dict(isi["cabang", 2]["baris"])
        hasil(total["percobaan"] < total["data asli"],
              "di branch {percobaan:,}, sedangkan yang dilihat orang tetap {asli:,}".format(asli=total["data asli"], **total).replace(",", "."))
        hasil(isi["alat", 0]["baris"] == isi["alat", 1]["baris"] == isi["alat", 2]["baris"],
              f"Trino, Spark, dan ClickHouse menjawab sama: {isi['alat', 0]['baris'][0]}")
    except (KeyError, IndexError, TypeError) as galat:
        hasil(False, f"jawabannya tidak lengkap: {galat!r}")
    kode, jawab = dewi.data("/coba-api/sql", {"sql": "DROP TABLE emas.saldo_nasabah"})
    hasil(kode == 422 and "Access Denied" in jawab["pesan"], "menghapus tabel laporan ditolak")


def aplikasi(tamu: dict[str, Tamu]) -> None:
    print("Airflow dan Superset")
    for akun in ("sari", "dewi"):
        hasil(tamu[akun].masuk(akun, "/airflow/auth/login/keycloak"), f"{akun} masuk ke Airflow tanpa mengetik sandi lagi")
    total = {}
    for akun, t in tamu.items():
        hasil(t.masuk(akun, "/dasbor/login/keycloak"), f"{akun} masuk ke Superset tanpa mengetik sandi lagi")
        kode, papan = t.data("/dasbor/api/v1/dashboard/")
        hasil(kode == 200 and papan["count"] >= 2, f"{akun} melihat {papan.get('count') if kode == 200 else kode} dashboard")
        grafik = {}
        for alamat in ("ringkasan", "langsung"):
            kode, papan = t.data(f"/dasbor/api/v1/dashboard/{alamat}/charts")
            grafik |= {g["slice_name"]: g["id"] for g in papan["result"]} if kode == 200 else {}
        rusak = []
        for nama, nomor in grafik.items():
            kode, isi = t.data(f"/dasbor/api/v1/chart/{nomor}/data/?force=true")
            baris = isi["result"][0]["data"] if kode == 200 else []
            if not baris:
                rusak.append(nama)
            if nama == "Semua kota, hari terakhir":
                total[akun] = {b["kota"] for b in baris}
        hasil(bool(grafik) and not rusak, f"{len(grafik)} grafik terisi untuk {akun}" + (f", kosong: {rusak}" if rusak else ""))
    hasil(total.get("budi") == {"Bandung"} and len(total.get("sari", ())) == 10,
          f"petugas cabang melihat {len(total.get('budi', ()))} kota, analis melihat {len(total.get('sari', ()))} kota")


def main() -> int:
    tamu = {"budi": Tamu(), "sari": Tamu(), "dewi": Tamu()}
    pintu(tamu)
    setoran(tamu["budi"])
    percobaan(tamu["dewi"])
    aplikasi(tamu)
    print(f"\n{hitung['lulus']} lulus, {hitung['gagal']} gagal")
    return 1 if hitung["gagal"] else 0


if __name__ == "__main__":
    sys.exit(main())

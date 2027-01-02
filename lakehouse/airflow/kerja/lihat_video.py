"""
Membaca video di NAS dengan model penglihatan, lalu menulis yang terlihat ke lakehouse.
Videonya tetap di tempatnya. Yang disimpan cuma letak dan detiknya, jadi setiap baris bisa dibuka lagi videonya.

pakai: python lihat_video.py kebun|antrean

author: Rizky Alfaridzy
"""

import json
import math
import os
import sys
import time
from pathlib import Path

import av
import numpy as np
import onnxruntime as ort
import pandas as pd

from gudang import log, trino, tulis

VIDEO = Path(os.environ.get("NAS", "/nas")) / "masuk" / "video"
MODEL = Path(os.environ.get("KAMERA", "/opt/airflow/kamera"))
# tinggi kepala orang dewasa dari lantai, dan jarak terjauh dari titik tanam yang masih dianggap pohon yang sama, dalam meter
KEPALA, SEPOHON = 1.63, 3.3


class Mata:
    """Model yang sama dengan yang dipakai di halaman web."""

    def __init__(self, nama: str):
        setelan = ort.SessionOptions()
        setelan.intra_op_num_threads = 2
        self.sesi = ort.InferenceSession(str(MODEL / f"{nama}.onnx"), setelan, providers=["CPUExecutionProvider"])
        self.tinggi, self.lebar = self.sesi.get_inputs()[0].shape[2:]
        self.batas = json.loads((MODEL / "model.json").read_text())[nama]["batas"]

    def lihat(self, gambar: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Letak tiap benda yang ketemu, dari 0 sampai 1."""
        b = self.sesi.run(None, {"gambar": gambar.transpose(2, 0, 1)[None].astype(np.float32) / 255})[0]
        b = b[b[:, 3] >= self.batas]
        return b[:, 0] / self.lebar, b[:, 1] / self.tinggi


def bingkai(nama: str, mata: Mata, tiap: int):
    """Satu gambar tiap sekian bingkai, beserta detiknya."""
    with av.open(str(VIDEO / f"{nama}.mp4")) as video:
        for i, b in enumerate(video.decode(video=0)):
            if i % tiap == 0:
                yield float(b.time), b.to_ndarray(format="rgb24", width=mata.lebar, height=mata.tinggi)


def kebun() -> None:
    """Pohon yang terlihat dari drone dicocokkan dengan catatan tanam, memakai catatan terbangnya."""
    mata, d = Mata("sawit"), json.loads((VIDEO / "kebun.json").read_text())
    titik = pd.DataFrame(d["tanam"]).assign(lihat=0, lewat=0, detik=0.0, u=0.0, v=0.0, tengah=9.0)
    for detik, gambar in bingkai("kebun", mata, 6):
        p = d["terbang"][min(round(detik / d["tiap"]), len(d["terbang"]) - 1)]
        # lebar tanah yang terlihat di ketinggian tajuk, dalam meter
        lebar = (p["tinggi"] - d["tajuk"]) / d["lensa"]
        c, s = math.cos(p["putaran"]), math.sin(p["putaran"])
        u, v = mata.lihat(gambar)
        a, b = (u - 0.5) * lebar, (0.5 - v) * lebar * 9 / 16
        x, y = p["x"] + a * c - b * s, p["y"] + a * s + b * c
        jarak = np.hypot(titik["x"].to_numpy()[:, None] - x, titik["y"].to_numpy()[:, None] - y)
        a, b = titik["x"] - p["x"], titik["y"] - p["y"]
        tu, tv = 0.5 + (a * c + b * s) / lebar, 0.5 - (b * c - a * s) / lebar * 16 / 9
        tampak = tu.between(0.05, 0.95) & tv.between(0.03, 0.97)
        if len(u):
            dekat = np.zeros(len(titik), bool)
            pilih = jarak.argmin(axis=0)
            dekat[pilih[jarak.min(axis=0) < SEPOHON]] = True
            titik["lihat"] += (tampak & dekat).astype(int)
        titik["lewat"] += tampak.astype(int)
        tengah = (tu - 0.5).abs()
        ganti = tampak & (tengah < titik["tengah"])
        titik.loc[ganti, "tengah"], titik.loc[ganti, "detik"] = tengah[ganti], round(detik, 2)
        titik.loc[ganti, "u"], titik.loc[ganti, "v"] = tu[ganti], tv[ganti]
    titik["video"] = "kebun.mp4"
    ada = titik["lihat"] >= np.maximum(1, titik["lewat"] * 0.35)
    tulis("tanam", titik, {"baris": "integer", "nomor": "integer", "x": "double", "y": "double", "detik": "double",
                           "u": "double", "v": "double", "video": "varchar"}, "kamera")
    tulis("pohon", titik[ada], {"baris": "integer", "nomor": "integer", "detik": "double", "lihat": "integer", "video": "varchar"}, "kamera")
    with trino("ml") as db:
        kursor = db.cursor()
        kursor.execute("""CREATE OR REPLACE TABLE kamera.pohon_hilang AS
            SELECT t.baris, t.nomor, 'Baris ' || CAST(t.baris AS varchar) || ', pohon ke-' || CAST(t.nomor AS varchar) AS letak,
                   t.detik, t.u, t.v, t.video
            FROM kamera.tanam t LEFT JOIN kamera.pohon p ON p.baris = t.baris AND p.nomor = t.nomor
            WHERE p.detik IS NULL""")
        kursor.fetchall()
    log.info("Terlihat %s dari %s pohon", int(ada.sum()), len(titik))


def antrean() -> None:
    """Kepala yang terlihat dijadikan letak berdiri di lantai, lalu dihitung yang ada di jalur antrean."""
    mata, d = Mata("kepala"), json.loads((VIDEO / "antrean.json").read_text())
    k, lensa = d["kamera"]["matriks"], d["kamera"]["lensa"] / 36
    (kiri, bawah), (kanan, _), (_, atas), _ = d["daerah"]
    hasil = []
    for i, (detik, gambar) in enumerate(bingkai("antrean", mata, 1)):
        u, v = mata.lihat(gambar)
        a, b = (u - 0.5) / lensa, (0.5 - v) * 9 / 16 / lensa
        dx, dy, dz = (k[n] * a + k[n + 1] * b - k[n + 2] for n in (0, 4, 8))
        jauh = (KEPALA - k[11]) / dz
        x, y = k[3] + dx * jauh, k[7] + dy * jauh
        menit = d["buka"] + i
        orang = int(((x > kiri) & (x < kanan) & (y > bawah) & (y < atas)).sum())
        hasil.append({"pukul": f"{menit // 60:02d}.00", "jam": menit // 60, "menit": menit % 60, "orang": orang,
                      "detik": round(detik, 3), "video": "antrean.mp4"})
    tulis("antrean", pd.DataFrame(hasil), {"pukul": "varchar", "jam": "integer", "menit": "integer", "orang": "integer",
                                           "detik": "double", "video": "varchar"}, "kamera")
    puncak = max(hasil, key=lambda h: h["orang"])
    log.info("Paling panjang %s orang, jam %02d.%02d", puncak["orang"], puncak["jam"], puncak["menit"])


if __name__ == "__main__":
    mulai = time.perf_counter()
    {"kebun": kebun, "antrean": antrean}[sys.argv[1]]()
    log.info("Selesai dalam %.0f detik", time.perf_counter() - mulai)

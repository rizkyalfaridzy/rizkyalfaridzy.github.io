"""
Menjalankan modelnya ke video yang sudah jadi, lalu menyimpan yang dilihatnya untuk halaman web.

    python hasil.py kebun   --video kebun.mp4   --model sawit.onnx  --nilai sawit.json  --data kebun.json   --ke kamera
    python hasil.py antrean --video antrean.mp4 --model kepala.onnx --nilai kepala.json --data antrean.json --ke kamera

author: Rizky Alfaridzy
"""

import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image


def bingkai(video, lebar, tinggi, tiap):
    """Gambar ke-0, ke-tiap, ke-2 tiap, dan seterusnya, dibaca langsung dari videonya."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"select='not(mod(n,{tiap}))',scale={lebar}:{tinggi}:flags=bilinear", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, tinggi, lebar, 3)


class Mata:
    def __init__(self, model, batas):
        self.s = ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])
        _, _, self.tinggi, self.lebar = self.s.get_inputs()[0].shape
        self.batas = batas

    def lihat(self, gambar):
        b = self.s.run(None, {"gambar": gambar.transpose(2, 0, 1)[None].astype(np.float32) / 255})[0]
        b = b[b[:, 3] >= self.batas]
        return b[:, 0] / self.lebar, b[:, 1] / self.tinggi, b[:, 2] / self.lebar, b[:, 3]


def kebun(a, mata, d):
    tiap = 6
    hasil = []
    for g in bingkai(a.video, mata.lebar, mata.tinggi, tiap):
        u, v, *_ = mata.lihat(g)
        hasil.append(np.column_stack([u, v]))
    # dicocokkan dengan catatan tanam, cara yang sama seperti di halaman web
    T = [{**t, "lihat": 0, "lewat": 0} for t in d["tanam"]]
    XY = np.array([[t["x"], t["y"]] for t in T])
    for i, h in enumerate(hasil):
        p = d["terbang"][min(i, len(d["terbang"]) - 1)]
        W, c, s = (p["tinggi"] - d["tajuk"]) / d["lensa"], math.cos(p["putaran"]), math.sin(p["putaran"])
        ada = set()
        for u, v in h:
            x, y = (u - 0.5) * W, (0.5 - v) * W * 9 / 16
            j = np.hypot(XY[:, 0] - (p["x"] + x * c - y * s), XY[:, 1] - (p["y"] + x * s + y * c))
            if j.min() < 3.3:
                ada.add(int(j.argmin()))
        for k, t in enumerate(T):
            x, y = t["x"] - p["x"], t["y"] - p["y"]
            u, v = 0.5 + (x * c + y * s) / W, 0.5 - (y * c - x * s) / W * 16 / 9
            if 0.05 <= u <= 0.95 and 0.03 <= v <= 0.97:
                t["lewat"] += 1
                t["lihat"] += k in ada
    for t in T:
        t["ada"] = t["lihat"] >= max(1, t["lewat"] * 0.35)
    salah = [(t["baris"], t["nomor"], t["keadaan"], t["lihat"], t["lewat"]) for t in T if t["ada"] != (t["keadaan"] == "hidup")]
    print("terlihat", sum(t["ada"] for t in T), "dari", len(T), "| seharusnya", sum(t["keadaan"] == "hidup" for t in T), "| keliru", salah)
    print("paling ragu", sorted((round(t["lihat"] / max(t["lewat"], 1), 2), t["keadaan"]) for t in T if t["keadaan"] == "hidup")[:5],
          sorted((-round(t["lihat"] / max(t["lewat"], 1), 2), t["keadaan"]) for t in T if t["keadaan"] != "hidup")[:5])
    return {"tanam": [{k: t[k] for k in ("baris", "nomor", "x", "y")} for t in d["tanam"]], **{k: d[k] for k in ("terbang", "tiap", "lensa", "tajuk", "detik")},
            "hasil": [np.round(h * 1e4).astype(int).ravel().tolist() for h in hasil]}


def antrean(a, mata, d):
    K, f = d["kamera"]["matriks"], d["kamera"]["lensa"] / 36
    (x0, y0), (x1, _), (_, y1), _ = d["daerah"]
    hasil, orang = [], []
    for g in bingkai(a.video, mata.lebar, mata.tinggi, 1):
        u, v, *_ = mata.lihat(g)
        p, q = (u - 0.5) / f, (0.5 - v) * 9 / 16 / f
        dx, dy, dz = K[0] * p + K[1] * q - K[2], K[4] * p + K[5] * q - K[6], K[8] * p + K[9] * q - K[10]
        s = (1.63 - K[11]) / dz
        x, y = K[3] + dx * s, K[7] + dy * s
        antre = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        hasil.append(np.column_stack([np.round(u * 1e4), np.round(v * 1e4), antre]).astype(int).ravel().tolist())
        orang.append(int(antre.sum()))
    asli = np.array([m["di_jalur"] for m in d["menit"]])
    beda = np.array(orang) - asli
    print("meleset rata-rata", np.abs(beda).mean().round(3), "| persis", (beda == 0).mean().round(3), "| paling banyak satu", (np.abs(beda) <= 1).mean().round(3), "| condong", beda.mean().round(3),
          "| terpanjang", max(orang), "menit", int(np.argmax(orang)), "asli", asli.max(), int(asli.argmax()))
    for k in np.argsort(-np.abs(beda))[:6]:
        print("  menit", k, "dihitung", orang[k], "sebenarnya", asli[k])
    return {"buka": d["buka"], "fps": 15, "layanan": 3.25, "kamera": {"matriks": K, "lensa": d["kamera"]["lensa"]}, "daerah": d["daerah"], "daerah_gambar": d["daerah_gambar"],
            "orang": orang, "hasil": hasil, "uji": {"persis": round(float((beda == 0).mean()), 4), "satu": round(float((np.abs(beda) <= 1).mean()), 4), "meleset": round(float(np.abs(beda).mean()), 3)}}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("apa", choices=["kebun", "antrean"])
    for n in ("video", "model", "nilai", "data", "ke"):
        p.add_argument(f"--{n}", type=Path, required=True)
    a = p.parse_args()
    nilai = json.loads(a.nilai.read_text())
    mata = Mata(a.model, nilai["batas"])
    isi = {"kebun": kebun, "antrean": antrean}[a.apa](a, mata, json.loads(a.data.read_text()))
    isi["nilai"] = {k: nilai[k] for k in ("benar", "salah", "luput", "tepat", "dapat", "gambar_latihan", "gambar_ujian", "kumpulan_latihan", "kumpulan_ujian", "parameter") if k in nilai} | {"byte": a.model.stat().st_size} | isi.pop("uji", {})
    isi |= {"video": a.video.name, "sampul": a.video.with_suffix(".webp").name, "model": a.model.stem, "ukuran": [mata.lebar, mata.tinggi], "batas": nilai["batas"]}
    a.ke.mkdir(parents=True, exist_ok=True)
    (a.ke / f"{a.apa}.json").write_text(json.dumps(isi, separators=(",", ":")))
    print((a.ke / f"{a.apa}.json").stat().st_size, "byte")
    Image.fromarray(bingkai(a.video, 1280, 720, 24 * 3 if a.apa == "kebun" else 219)[1]).save(a.ke / f"{a.video.stem}.webp", quality=78, method=6)

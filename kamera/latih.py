"""
Melatih model kecil yang mencari satu jenis benda di gambar, lalu mengujinya di gambar yang belum pernah dilihatnya.
Dipakai dua kali: untuk pohon sawit dari drone, dan untuk kepala orang dari kamera di bank.

Modelnya menjawab tiga hal untuk tiap petak 8x8 piksel: ada pusat bendanya atau tidak, letak persisnya,
dan seberapa besar bendanya.

    python latih.py --gambar data --ke hasil --nama sawit --ukuran 512 288
    python latih.py --gambar data --ke hasil --nama kepala --ukuran 800 448 --toleransi 1

author: Rizky Alfaridzy
"""

import argparse
import io
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageEnhance, ImageFilter
from torch import nn
from torch.utils.data import DataLoader, Dataset

PETAK = 8


class Lapis(nn.Module):
    """Konvolusi yang dipecah dua supaya ringan, dengan jalan pintas kalau ukurannya sama."""

    def __init__(self, masuk, keluar, langkah=1, inti=3):
        super().__init__()
        self.isi = nn.Sequential(
            nn.Conv2d(masuk, masuk, inti, langkah, inti // 2, groups=masuk, bias=False), nn.BatchNorm2d(masuk), nn.ReLU(inplace=True),
            nn.Conv2d(masuk, keluar, 1, bias=False), nn.BatchNorm2d(keluar))
        self.sama = masuk == keluar and langkah == 1

    def forward(self, x):
        y = self.isi(x)
        return F.relu(x + y if self.sama else y)


class Mata(nn.Module):
    def __init__(self):
        super().__init__()
        self.a = nn.Sequential(nn.Conv2d(3, 16, 3, 2, 1, bias=False), nn.BatchNorm2d(16), nn.ReLU(inplace=True), Lapis(16, 24, 2), Lapis(24, 24))
        self.b = nn.Sequential(Lapis(24, 48, 2, 5), Lapis(48, 48), Lapis(48, 48))
        self.c = nn.Sequential(Lapis(48, 96, 2, 5), Lapis(96, 96), Lapis(96, 96, 1, 5))
        self.d = nn.Sequential(Lapis(96, 128, 2, 5), Lapis(128, 128, 1, 5), Lapis(128, 128))
        self.dc, self.cb = nn.Conv2d(128, 96, 1), nn.Conv2d(96, 48, 1)
        self.lc, self.lb = Lapis(96, 96), Lapis(48, 64)
        self.ujung = nn.Sequential(Lapis(64, 64, 1, 5), nn.Conv2d(64, 4, 1))
        nn.init.constant_(self.ujung[-1].bias, 0)
        self.ujung[-1].bias.data[0] = -3.5

    def forward(self, x):
        b = self.b(self.a((x - 0.35) * 4))
        c = self.c(b)
        c = self.lc(c + F.interpolate(self.dc(self.d(c)), scale_factor=2.0, mode="nearest"))
        return self.ujung(self.lb(b + F.interpolate(self.cb(c), scale_factor=2.0, mode="nearest")))


class Siap(nn.Module):
    """Yang dipakai di browser: cuma puncaknya yang tersisa, satu baris untuk satu pohon."""

    def __init__(self, mata, lebar, tinggi, banyak=96):
        super().__init__()
        self.mata, self.banyak = mata, banyak
        y, x = torch.meshgrid(torch.arange(tinggi // PETAK), torch.arange(lebar // PETAK), indexing="ij")
        self.register_buffer("kisi", torch.stack([x, y]).float().reshape(2, -1))

    def forward(self, gambar):
        o = self.mata(gambar)
        yakin = torch.sigmoid(o[:, 0:1])
        puncak = (F.max_pool2d(yakin, 3, 1, 1) == yakin).float() * yakin
        nilai, ke = puncak.reshape(1, -1).topk(self.banyak, dim=1)
        titik = (o[:, 1:3].reshape(1, 2, -1) + self.kisi + 0.5) * PETAK
        jari = o[:, 3:4].reshape(1, 1, -1).exp() * 32
        semua = torch.cat([titik, jari], 1)
        return torch.cat([semua.gather(2, ke[:, None].expand(-1, 3, -1)), nilai[:, None]], 1).transpose(1, 2)[0]


class Gambar(Dataset):
    def __init__(self, folder, daftar, lebar, tinggi, acak):
        self.isi = []
        for n, t in daftar:
            # yang tertutup sebagian tidak dipakai untuk menilai, tapi juga tidak dianggap kosong
            ada, samar = (t["ada"], t["samar"]) if isinstance(t, dict) else (t, [])
            g = Image.open(folder / n).convert("RGB")
            g.load()
            self.isi.append((g, np.array(ada, np.float32).reshape(-1, 3), np.array(samar, np.float32).reshape(-1, 3)))
        self.L, self.T, self.acak = lebar, tinggi, acak

    def __len__(self):
        return len(self.isi)

    def __getitem__(self, i):
        g, t, samar = self.isi[i]
        rng = np.random.default_rng() if self.acak else None
        L, T = g.size
        if rng is None:
            kotak, balik = (0, 0, L, T), (False, False)
        else:
            s = rng.uniform(0.62, 1.0)
            x, y = rng.uniform(0, L * (1 - s)), rng.uniform(0, T * (1 - s))
            kotak, balik = (x, y, x + L * s, y + T * s), (rng.random() < 0.5, self.acak == "atas" and rng.random() < 0.5)
        g = g.resize((self.L, self.T), Image.BILINEAR, box=kotak)
        kx, ky = self.L / (kotak[2] - kotak[0]), self.T / (kotak[3] - kotak[1])

        def pindah(p):
            p = np.column_stack([(p[:, 0] - kotak[0]) * kx, (p[:, 1] - kotak[1]) * ky, p[:, 2] * kx])
            if balik[0]:
                p[:, 0] = self.L - p[:, 0]
            if balik[1]:
                p[:, 1] = self.T - p[:, 1]
            return p[(p[:, 0] > 0) & (p[:, 0] < self.L) & (p[:, 1] > 0) & (p[:, 1] < self.T)]

        t, samar = pindah(t), pindah(samar)
        if balik[0]:
            g = g.transpose(Image.FLIP_LEFT_RIGHT)
        if balik[1]:
            g = g.transpose(Image.FLIP_TOP_BOTTOM)
        if rng is not None:
            for alat, a, b in ((ImageEnhance.Brightness, 0.6, 1.45), (ImageEnhance.Contrast, 0.65, 1.35), (ImageEnhance.Color, 0.5, 1.5)):
                g = alat(g).enhance(rng.uniform(a, b))
            if rng.random() < 0.3:
                g = g.filter(ImageFilter.GaussianBlur(rng.uniform(0.3, 1.3)))
            if rng.random() < 0.5:
                # video dipadatkan, jadi modelnya harus biasa dengan gambar yang agak kotak-kotak
                s = io.BytesIO()
                g.save(s, "JPEG", quality=int(rng.integers(22, 75)))
                g = Image.open(s).convert("RGB")
        x = np.asarray(g, np.float32) / 255
        if rng is not None:
            x = np.clip(x * rng.uniform(0.9, 1.1, 3).astype(np.float32) + rng.normal(0, 0.012, x.shape).astype(np.float32), 0, 1)
        h, w = self.T // PETAK, self.L // PETAK
        panas, isi, ada, nilai = np.zeros((h, w), np.float32), np.zeros((3, h, w), np.float32), np.zeros((h, w), np.float32), np.ones((h, w), np.float32)
        yy, xx = np.mgrid[0:h, 0:w]
        for cx, cy, _ in samar:
            nilai[(np.abs(xx + 0.5 - cx / PETAK) < 1.6) & (np.abs(yy + 0.5 - cy / PETAK) < 1.6)] = 0
        for cx, cy, r in t:
            i, j = int(cy // PETAK), int(cx // PETAK)
            lebar = max(0.75, r / PETAK * 0.24)
            panas = np.maximum(panas, np.exp(-((xx - j) ** 2 + (yy - i) ** 2) / (2 * lebar ** 2)).astype(np.float32))
            isi[:, i, j], ada[i, j], nilai[i, j] = (cx / PETAK - j - 0.5, cy / PETAK - i - 0.5, math.log(r / 32)), 1, 1
        label = np.full((80, 3), -1, np.float32)
        label[: len(t)] = t[:80]
        return torch.from_numpy(x.transpose(2, 0, 1).copy()), torch.from_numpy(np.stack([panas, nilai])), torch.from_numpy(isi), torch.from_numpy(ada), torch.from_numpy(label)


def rugi(o, panas, isi, ada):
    p = torch.sigmoid(o[:, 0]).clamp(1e-5, 1 - 1e-5)
    panas, nilai = panas[:, 0], panas[:, 1]
    tepat = panas.eq(1).float()
    fokus = -nilai * (tepat * (1 - p) ** 2 * p.log() + (1 - tepat) * (1 - panas) ** 4 * p ** 2 * (1 - p).log())
    n = ada.sum().clamp(min=1)
    geser = ((o[:, 1:] - isi).abs() * ada[:, None]).sum((0, 2, 3)) / n
    return fokus.sum() / n + geser[0] + geser[1] + 0.6 * geser[2]


@torch.no_grad()
def periksa(siap, muatan, batas, toleransi, lebar, tinggi):
    """Bendanya dianggap ketemu kalau titiknya jatuh cukup dekat dengan pusat aslinya."""
    siap.eval()
    kumpulan = []
    for x, _, _, _, label in muatan:
        for i in range(len(x)):
            kumpulan.append((siap(x[i : i + 1]).numpy(), label[i][label[i][:, 2] > 0].numpy()))

    def dalam(x, y):
        return 12 < x < lebar - 12 and 12 < y < tinggi - 12

    hasil = {}
    for b in batas:
        benar = salah = luput = 0
        geser, beda = [], []
        for tebak, asli in kumpulan:
            tebak, sudah, lebih = tebak[tebak[:, 3] > b], set(), 0
            for x, y, *_ in tebak:
                j = np.hypot(asli[:, 0] - x, asli[:, 1] - y) if len(asli) else np.array([np.inf])
                k = int(j.argmin())
                if len(asli) and j[k] < asli[k, 2] * toleransi and k not in sudah:
                    sudah.add(k)
                    benar += 1
                    geser.append(j[k] / asli[k, 2])
                elif dalam(x, y):
                    lebih += 1
            kurang = sum(1 for k in range(len(asli)) if k not in sudah and dalam(asli[k, 0], asli[k, 1]))
            salah, luput = salah + lebih, luput + kurang
            beda.append(abs(lebih - kurang))
        tepat, dapat = benar / max(benar + salah, 1), benar / max(benar + luput, 1)
        hasil[b] = {"batas": b, "benar": benar, "salah": salah, "luput": luput, "tepat": round(tepat, 4), "dapat": round(dapat, 4),
                    "f1": round(2 * tepat * dapat / max(tepat + dapat, 1e-9), 4), "geser": round(float(np.mean(geser)) if geser else 0, 4), "meleset": round(float(np.mean(beda)), 3)}
    return hasil


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--gambar", type=Path, required=True)
    p.add_argument("--ke", type=Path, required=True)
    p.add_argument("--putaran", type=int, default=40)
    p.add_argument("--uji", type=int, default=3, help="berapa kumpulan gambar yang disimpan untuk ujian")
    p.add_argument("--nama", default="sawit")
    p.add_argument("--ukuran", type=int, nargs=2, default=(512, 288))
    p.add_argument("--toleransi", type=float, default=0.5)
    pilihan = p.parse_args()
    pilihan.ke.mkdir(parents=True, exist_ok=True)
    lebar, tinggi = pilihan.ukuran
    torch.manual_seed(7)
    letak = {}
    for f in sorted(pilihan.gambar.rglob("letak_*.json")):
        letak[f.stem.split("_")[1]] = [(str((f.parent / n).relative_to(pilihan.gambar)), t) for n, t in json.loads(f.read_text()).items()]
    kebun = sorted(letak)
    ujian = kebun[-pilihan.uji :]
    latihan = [x for k in kebun if k not in ujian for x in letak[k]]
    ujinya = [x for k in ujian for x in letak[k]]
    print(f"{len(latihan)} gambar latihan dari {len(kebun) - len(ujian)} kumpulan, {len(ujinya)} gambar ujian dari {len(ujian)} kumpulan lain", flush=True)
    a = DataLoader(Gambar(pilihan.gambar, latihan, lebar, tinggi, "atas" if pilihan.nama == "sawit" else "samping"), 16, True, num_workers=3, drop_last=True, persistent_workers=True)
    b = DataLoader(Gambar(pilihan.gambar, ujinya, lebar, tinggi, None), 16)
    mata = Mata()
    print("ukuran model", sum(x.numel() for x in mata.parameters()), flush=True)
    rata = torch.optim.swa_utils.AveragedModel(mata, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(0.995), use_buffers=True)
    ot = torch.optim.AdamW(mata.parameters(), 3e-3, weight_decay=1e-4)
    jadwal = torch.optim.lr_scheduler.OneCycleLR(ot, 4e-3, total_steps=pilihan.putaran * len(a), pct_start=0.15)
    mulai = time.time()
    for ke in range(pilihan.putaran):
        mata.train()
        jumlah = 0.0
        for x, panas, isi, ada, _ in a:
            r = rugi(mata(x), panas, isi, ada)
            ot.zero_grad()
            r.backward()
            nn.utils.clip_grad_norm_(mata.parameters(), 5)
            ot.step()
            jadwal.step()
            rata.update_parameters(mata)
            jumlah += r.item()
        lewat = (time.time() - mulai) / 60
        if ke % 5 == 4 or ke == pilihan.putaran - 1:
            print(f"putaran {ke + 1}, rugi {jumlah / len(a):.3f}, {lewat:.1f} menit,", periksa(Siap(rata.module, lebar, tinggi), b, [0.4], pilihan.toleransi, lebar, tinggi)[0.4], flush=True)
        else:
            print(f"putaran {ke + 1}, rugi {jumlah / len(a):.3f}, {lewat:.1f} menit", flush=True)
    siap = Siap(rata.module, lebar, tinggi).eval()
    hasil = periksa(siap, b, [round(float(x), 2) for x in np.arange(0.2, 0.75, 0.05)], pilihan.toleransi, lebar, tinggi)
    terbaik = max(hasil.values(), key=lambda h: h["f1"])
    ringkas = {"gambar_latihan": len(latihan), "gambar_ujian": len(ujinya), "kumpulan_latihan": len(kebun) - len(ujian), "kumpulan_ujian": len(ujian),
               "parameter": sum(x.numel() for x in mata.parameters()), "menit": round((time.time() - mulai) / 60, 1), **terbaik, "semua_batas": list(hasil.values())}
    (pilihan.ke / f"{pilihan.nama}.json").write_text(json.dumps(ringkas, indent=1))
    print(json.dumps({k: v for k, v in ringkas.items() if k != "semua_batas"}), flush=True)
    torch.save(rata.module.state_dict(), pilihan.ke / f"{pilihan.nama}.pt")
    berkas = pilihan.ke / f"{pilihan.nama}.onnx"
    torch.onnx.export(siap, (torch.zeros(1, 3, tinggi, lebar),), str(berkas), input_names=["gambar"], output_names=["benda"], opset_version=17, dynamo=False)
    print("onnx", berkas.stat().st_size, flush=True)


if __name__ == "__main__":
    main()

"""
Mengubah model jadi berkas kecil yang bisa dihitung langsung di browser,
lengkap dengan rapor dan beberapa contoh untuk dicoba pengunjung.

pakai: python ekspor.py folder_tujuan [tahun-bulan-tanggal]

author: Rizky Alfaridzy
"""

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import janggal
import numpy as np
import pandas as pd
import sawit
import tunai


def pohon(model) -> list:
    """Tiap pohon jadi lima daftar: ciri yang ditanya, batasnya, cabang kiri, cabang kanan, dan nilai daunnya."""
    return [satu_pohon(t["tree_structure"]) for t in model.booster_.dump_model()["tree_info"]]


def satu_pohon(akar: dict) -> list:
    ciri, batas, kiri, kanan, daun = [], [], [], [], []

    def telusur(n: dict) -> int:
        if "leaf_value" in n:
            daun.append(float(f"{n['leaf_value']:.6g}"))
            return -len(daun)
        i = len(ciri)
        ciri.append(n["split_feature"])
        batas.append(float(f"{n['threshold']:.9g}"))
        kiri.append(0)
        kanan.append(0)
        kiri[i] = telusur(n["left_child"])
        kanan[i] = telusur(n["right_child"])
        return i

    telusur(akar)
    return [ciri, batas, kiri, kanan, daun]


def hitung(daftar: list, x: np.ndarray) -> np.ndarray:
    """Cara browser menghitungnya. Dipakai untuk memastikan hasilnya sama dengan LightGBM."""
    jumlah = np.zeros(len(x))
    for f, b, ki, ka, daun in daftar:
        for r in range(len(x)):
            i = 0 if f else -1
            while i >= 0:
                i = ki[i] if x[r][f[i]] <= b[i] else ka[i]
            jumlah[r] += daun[-i - 1]
    return jumlah


def rapi(x, angka: int = 4):
    if isinstance(x, dict):
        return {k: rapi(v, angka) for k, v in x.items()}
    if isinstance(x, list | tuple | np.ndarray | pd.Series):
        return [rapi(v, angka) for v in x]
    if isinstance(x, float | np.floating):
        return round(float(x), angka)
    return int(x) if isinstance(x, np.integer) else x


def ekspor_tunai(hari: date) -> dict:
    data = tunai.karang(hari - timedelta(days=1))
    uji = tunai.uji_mundur(data)
    m = tunai.latih(tunai.ciri(data))
    depan = pd.date_range(hari, periods=tunai.JAUH, freq="D")
    d = tunai.ciri(pd.concat([data, pd.MultiIndex.from_product([depan, tunai.KOTA], names=["tanggal", "kota"]).to_frame(index=False)]))
    d = d[d["tanggal"].isin(depan)]
    x = tunai.masukan(d)
    d["tengah"], d["aman"] = m["tengah"].predict(x) * d["rata_28"], m["aman"].predict(x) * d["rata_28"]
    # ronde tebak-tebakan: hari yang sudah lewat, dari kota dan suasana yang berbeda
    ronde = []
    for tanggal, kota in [("2026-08-28", "Bandung"), ("2026-10-11", "Surabaya"), ("2026-11-25", "Medan"),
                          ("2026-12-04", "Jakarta"), ("2026-12-26", "Yogyakarta"), ("2026-09-20", "Semarang")]:
        t = pd.Timestamp(tanggal)
        b = uji[(uji["tanggal"] == t) & (uji["kota"] == kota)]
        if b.empty:
            continue
        lalu = data[(data["kota"] == kota) & (data["tanggal"] < t - pd.Timedelta(days=6)) & (data["tanggal"] >= t - pd.Timedelta(days=41))]
        ronde.append({"tanggal": tanggal, "kota": kota, "mulai": lalu["tanggal"].min().strftime("%Y-%m-%d"), "lalu": lalu["tarikan"].tolist(),
                      "nyata": b["tarikan"].item(), "model": b["tebakan"].item(), "aman": b["disiapkan"].item(),
                      "minggu_lalu": b["minggu_lalu"].item()})
    harian = uji.groupby("tanggal")[["tarikan", "tebakan", "disiapkan", "minggu_lalu"]].sum().tail(91)
    return {"rapor": rapi(tunai.rapor(uji), 4)} | rapi({
        "ronde": ronde,
        "depan": [{"kota": k, "tengah": g["tengah"].tolist(), "aman": g["aman"].tolist()} for k, g in d.groupby("kota", sort=False)],
        "depan_mulai": depan[0].strftime("%Y-%m-%d"),
        "harian": {"mulai": harian.index[0].strftime("%Y-%m-%d"), "nyata": harian["tarikan"].tolist(), "model": harian["tebakan"].tolist()},
    }, 3)


def ekspor_janggal(hari: date) -> dict:
    d = janggal.ciri(janggal.karang(datetime.combine(hari, datetime.min.time()) - timedelta(days=90)))
    latihan, ujian = janggal.belah(d)
    m = janggal.latih(latihan)
    ujian = ujian.assign(nilai=m.predict_proba(ujian[janggal.CIRI])[:, 1])
    andil = m.booster_.predict(ujian[janggal.CIRI], pred_contrib=True)[:, :-1]
    ujian["alasan"] = [
        [janggal.alasan(janggal.CIRI[i], b) for i in np.argsort(-a) if a[i] > 0.4 and janggal.CIRI[i] != "kanal"][:2] if b.nilai >= 0.5 else []
        for a, b in zip(andil, ujian.itertuples(), strict=True)
    ]
    ronde, acak = [], np.random.default_rng(5)
    for cara in ("kota lain", "dikuras malam", "dicoba dulu", "kota lain", "dikuras malam", "dicoba dulu"):
        calon = ujian[(ujian["cara"] == cara) & (~ujian["orang"].isin([r["orang"] for r in ronde]))]
        orang = acak.choice(calon["orang"].unique())
        satu = d[d["orang"] == orang]
        akhir = satu.index[satu["janggal"] == 1].max()
        potong = satu[satu.index <= akhir].tail(8)
        lengkap = potong.join(ujian[["nilai", "alasan"]])
        if lengkap["nilai"].isna().any():
            lengkap["nilai"] = m.predict_proba(potong[janggal.CIRI])[:, 1]
            lengkap["alasan"] = lengkap["alasan"].apply(lambda a: a if isinstance(a, list) else [])
        ronde.append({"orang": int(orang), "cara": cara, "baris": [
            {"waktu": b.waktu.strftime("%Y-%m-%d %H:%M"), "kota": b.nama_kota, "kanal": list(janggal.KANAL)[b.kanal], "nominal": int(b.nominal),
             "janggal": int(b.janggal), "nilai": b.nilai, "alasan": b.alasan} for b in lengkap.itertuples()]})
    daftar = pohon(m)
    contoh = ujian[janggal.CIRI].dropna().head(300)
    beda = np.abs(1 / (1 + np.exp(-hitung(daftar, contoh.to_numpy()))) - m.predict_proba(contoh)[:, 1]).max()
    assert beda < 1e-4, f"hitungan browser beda {beda}"
    return rapi({"rapor": janggal.rapor(ujian, ujian["nilai"]), "ronde": ronde, "ciri": janggal.CIRI}, 4) | {"pohon": daftar}


def ekspor_sawit(hari: date) -> dict:
    data = sawit.karang(hari)
    uji = sawit.uji_mundur(data)
    d = sawit.ciri(data)
    m = sawit.latih(d)
    akhir = d[d["bulan"] == d["bulan"].max()]
    daftar = pohon(m)
    contoh = d[sawit.CIRI].sample(400, random_state=1)
    beda = np.abs(hitung(daftar, contoh.to_numpy()) - m.predict(contoh)).max()
    assert beda < 1e-4, f"hitungan browser beda {beda}"
    bulanan = uji.assign(nyata=uji["ton_per_ha"] * uji["luas"], model=uji["tebakan"] * uji["luas"], lalu=uji["bulan_lalu"] * uji["luas"])
    bulanan = bulanan.groupby("bulan")[["nyata", "model", "lalu"]].sum()
    return {"rapor": rapi(sawit.rapor(uji), 4)} | rapi({
        "ciri": sawit.CIRI, "bulan": akhir["bulan"].iloc[0].strftime("%Y-%m"),
        "blok": [{"blok": b.blok, "afdeling": b.afdeling, "tanam": b.tahun_tanam, "luas": b.luas, "gambut": b.gambut, "umur": b.umur,
                  "pupuk": b.pupuk, "kering": b.kering_lalu, "hujan": b.hujan_kini} for b in akhir.itertuples()],
        "bulanan": {"mulai": bulanan.index[0].strftime("%Y-%m"), "nyata": bulanan["nyata"].tolist(), "model": bulanan["model"].tolist(),
                    "lalu": bulanan["lalu"].tolist()},
    }, 2) | {"pohon": daftar}


def main() -> int:
    tujuan, hari = Path(sys.argv[1]), date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()
    tujuan.mkdir(parents=True, exist_ok=True)
    for nama, buat in {"tunai": ekspor_tunai, "janggal": ekspor_janggal, "sawit": ekspor_sawit}.items():
        isi = buat(hari)
        (tujuan / f"{nama}.json").write_text(json.dumps(isi, separators=(",", ":"), ensure_ascii=False))
        print(nama, (tujuan / f"{nama}.json").stat().st_size // 1024, "KB", json.dumps(isi["rapor"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

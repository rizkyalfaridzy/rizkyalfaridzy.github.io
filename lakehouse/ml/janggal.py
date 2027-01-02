"""
Transaksi janggal: menemukan kartu yang dipakai orang lain, dari kebiasaan pemiliknya sendiri.

Nasabah dan transaksinya karangan. Ke dalamnya diselipkan tiga cara pencurian yang umum:
kartu dipakai di kota lain, saldo dikuras malam-malam, dan dicoba-coba dulu dengan nominal kecil.
Pembandingnya aturan sederhana yang banyak dipakai: curigai semua yang di atas sepuluh juta.

author: Rizky Alfaridzy
"""

from datetime import datetime

import lightgbm as lgb
import numpy as np
import pandas as pd

TEMPAT = {"Jakarta": (-6.2, 106.8), "Surabaya": (-7.3, 112.7), "Bandung": (-6.9, 107.6), "Medan": (3.6, 98.7),
          "Semarang": (-7.0, 110.4), "Makassar": (-5.1, 119.4), "Palembang": (-3.0, 104.8),
          "Yogyakarta": (-7.8, 110.4), "Denpasar": (-8.7, 115.2), "Balikpapan": (-1.3, 116.8)}
KANAL = {"qris": 0, "mobile": 1, "atm": 2, "transfer": 3}
CIRI = ["jam", "kali_biasa", "bagian_saldo", "kecepatan", "jeda_menit", "sepuluh_menit", "penerima_baru", "kanal"]


def alasan(ciri: str, b) -> str:
    """Kalimat yang dibaca petugas, mengikuti nilai sebenarnya di transaksi itu."""
    if b.kali_biasa < 0.5:
        besarnya = "jauh lebih kecil dari biasanya, seperti sedang mencoba"
    elif b.kali_biasa >= 2:
        besarnya = f"{b.kali_biasa:.0f} kali lipat dari biasanya"
    else:
        besarnya = "besarnya tidak biasa"
    return {
        "jam": "jamnya tidak biasa untuk orang ini",
        "kali_biasa": besarnya,
        "bagian_saldo": f"menghabiskan {b.bagian_saldo:.0%} saldonya",
        "kecepatan": "kotanya pindah lebih cepat dari pesawat" if b.kecepatan > 250 else "sedang di kota lain",
        "jeda_menit": f"cuma berjarak {max(1, round(b.jeda_menit))} menit dari transaksi sebelumnya" if b.jeda_menit < 30 else "jedanya tidak biasa",
        "sepuluh_menit": f"transaksi ke-{b.sepuluh_menit:.0f} dalam sepuluh menit",
        "penerima_baru": "penerimanya belum pernah dikirimi",
        "kanal": "jarang memakai kanal ini",
    }[ciri]


def jarak_km(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Jarak garis lurus antara dua titik di peta."""
    a, b = np.radians(a), np.radians(b)
    h = np.sin((b[:, 0] - a[:, 0]) / 2) ** 2 + np.cos(a[:, 0]) * np.cos(b[:, 0]) * np.sin((b[:, 1] - a[:, 1]) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(h))


def karang(mulai: datetime, orang: int = 1500, hari: int = 90, pencurian: int = 300, benih: int = 11) -> pd.DataFrame:
    acak, kota = np.random.default_rng(benih), list(TEMPAT)
    bobot = np.array([28, 14, 13, 10, 8, 8, 7, 6, 3, 3]) / 100
    rumah, biasa = acak.choice(len(kota), orang, p=bobot), np.exp(acak.normal(11.6, 0.7, orang))
    saldo, bangun = biasa * acak.uniform(25, 140, orang), acak.uniform(5.5, 9, orang)
    baris = []
    for o in range(orang):
        n = acak.poisson(hari * acak.uniform(0.7, 2.2))
        jam = np.clip(acak.normal(bangun[o] + 6.5, 3.6, n), 4.5, 23.8)
        # sesekali orang memang bergadang, bepergian, atau belanja besar
        jam = np.where(acak.random(n) < 0.02, acak.uniform(0, 4, n), jam)
        besar = np.where(acak.random(n) < 0.03, acak.uniform(4, 18, n), 1)
        menit = np.sort(acak.integers(0, hari, n) * 1440 + jam * 60)
        pergi = np.zeros(n, dtype=bool)
        if acak.random() < 0.35:
            a = acak.integers(5, hari - 6) * 1440
            pergi = (menit > a) & (menit < a + 1440 * acak.integers(2, 6))
        lain = acak.choice(len(kota), p=bobot)
        baris.append(pd.DataFrame({
            "orang": o, "menit": menit, "kota": np.where(pergi, lain, rumah[o]),
            "kanal": acak.choice([0, 1, 2, 3], n, p=[0.42, 0.34, 0.14, 0.10]),
            "nominal": biasa[o] * np.exp(acak.normal(0, 0.55, n)) * besar,
            "penerima_baru": acak.random(n) < 0.12, "janggal": 0, "cara": "",
        }))
    for o in acak.choice(orang, pencurian, replace=False):
        cara, hari_ke = acak.choice(["kota lain", "dikuras malam", "dicoba dulu"]), acak.integers(3, hari - 1)
        if cara == "kota lain":
            n, t = acak.integers(1, 4), hari_ke * 1440 + acak.uniform(9, 21) * 60
            tempat = acak.choice([k for k in range(len(kota)) if k != rumah[o]])
            nilai, menit = biasa[o] * acak.uniform(1.5, 9, n), t + np.cumsum(acak.uniform(2, 25, n))
            jenis, baru = np.full(n, 2), np.zeros(n, bool)
        elif cara == "dikuras malam":
            n, t = acak.integers(2, 6), hari_ke * 1440 + acak.uniform(0.5, 4) * 60
            tempat, nilai = rumah[o], saldo[o] * acak.dirichlet(np.ones(n)) * acak.uniform(0.5, 0.95)
            menit, jenis, baru = t + np.cumsum(acak.uniform(0.6, 5, n)), np.full(n, acak.choice([1, 3])), np.ones(n, bool)
        else:
            n, t = acak.integers(4, 9), hari_ke * 1440 + acak.uniform(7, 23) * 60
            tempat, nilai = rumah[o], np.append(acak.uniform(1000, 15000, n - 1), biasa[o] * acak.uniform(4, 16))
            menit, jenis, baru = t + np.cumsum(acak.uniform(0.3, 2, n)), np.full(n, 0), np.ones(n, bool)
        baris.append(pd.DataFrame({"orang": o, "menit": menit, "kota": tempat, "kanal": jenis, "nominal": nilai,
                                   "penerima_baru": baru, "janggal": 1, "cara": cara}))
    d = pd.concat(baris, ignore_index=True).sort_values(["orang", "menit"], ignore_index=True)
    # mesin ATM cuma mengeluarkan kelipatan lima puluh ribu
    bulat = np.where(d["kanal"] == KANAL["atm"], 50_000, 500)
    d["nominal"] = np.maximum(np.maximum(1000, bulat * (bulat > 500)), (d["nominal"] / bulat).round() * bulat)
    d["saldo"], d["waktu"] = saldo[d["orang"]], pd.Timestamp(mulai) + pd.to_timedelta(d["menit"], unit="m")
    d["nama_kota"] = np.array(kota)[d["kota"]]
    return d


def ciri(d: pd.DataFrame) -> pd.DataFrame:
    """Tiap transaksi dibandingkan dengan kebiasaan pemiliknya sampai detik itu, bukan dengan orang lain."""
    d = d.copy()
    per = d.groupby("orang")
    kebiasaan = per["nominal"].transform(lambda s: s.shift().rolling(30, min_periods=5).median())
    d["kali_biasa"] = (d["nominal"] / kebiasaan).clip(0, 60)
    d["bagian_saldo"] = (d["nominal"] / d["saldo"]).clip(0, 2)
    d["jam"] = d["waktu"].dt.hour + d["waktu"].dt.minute / 60
    d["jeda_menit"] = per["menit"].diff().clip(0, 1440)
    titik = np.array(list(TEMPAT.values()))
    lalu = per["kota"].shift()
    ada = lalu.notna().to_numpy()
    km = np.zeros(len(d))
    km[ada] = jarak_km(titik[lalu[ada].astype(int)], titik[d["kota"].to_numpy()[ada]])
    d["kecepatan"] = (km / (d["jeda_menit"].fillna(1440) / 60 + 0.25)).clip(0, 3000)
    beruntun = np.zeros(len(d))
    menit, orang = d["menit"].to_numpy(), d["orang"].to_numpy()
    awal = 0
    for i in range(len(d)):
        while orang[awal] != orang[i] or menit[i] - menit[awal] > 10:
            awal += 1
        beruntun[i] = i - awal + 1
    d["sepuluh_menit"] = beruntun
    d["penerima_baru"] = d["penerima_baru"].astype(int)
    return d


def latih(d: pd.DataFrame) -> lgb.LGBMClassifier:
    return lgb.LGBMClassifier(n_estimators=90, learning_rate=0.07, num_leaves=10, min_child_samples=25, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.85, reg_lambda=3.0, random_state=11, verbosity=-1, n_jobs=2
                              ).fit(d[CIRI], d["janggal"])


def belah(d: pd.DataFrame, bagian: float = 0.7) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dilatih dari yang lama, diuji di yang baru. Orangnya boleh sama, kejadiannya tidak."""
    batas = d["menit"].max() * bagian
    return d[d["menit"] <= batas], d[d["menit"] > batas]


def rapor(ujian: pd.DataFrame, nilai: np.ndarray, sehari: int = 30) -> dict:
    """Petugas cuma sanggup menelepon sejumlah orang tiap hari. Yang dihitung: dari yang ditelepon, berapa yang benar."""
    u = ujian.assign(nilai=nilai, hari=ujian["waktu"].dt.date)
    jumlah_hari = u["hari"].nunique()
    atas = u.sort_values("nilai", ascending=False).groupby("hari").head(sehari // 3)
    aturan = u[u["nominal"] > 10_000_000]
    kasus = u[u["janggal"] == 1].groupby(["orang", "cara"]).ngroups
    kena = lambda t: t[t["janggal"] == 1].groupby(["orang", "cara"]).ngroups  # noqa: E731
    return {
        "transaksi_diuji": len(u), "hari_diuji": int(jumlah_hari), "kasus": int(kasus),
        "diperiksa_model": len(atas), "benar_model": float(atas["janggal"].mean()), "ketemu_model": kena(atas) / kasus,
        "diperiksa_aturan": len(aturan), "benar_aturan": float(aturan["janggal"].mean()) if len(aturan) else 0.0,
        "ketemu_aturan": kena(aturan) / kasus,
    }

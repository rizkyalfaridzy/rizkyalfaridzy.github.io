"""
Perkiraan uang tunai: berapa yang akan ditarik orang di tiap kota, tujuh hari ke depan.

Datanya karangan, dibuat mengikuti kebiasaan yang wajar: ramai waktu gajian, sepi hari Minggu,
melonjak menjelang Lebaran. Hasilnya selalu dibandingkan dengan tebakan paling sederhana,
yaitu sama dengan hari yang sama minggu lalu.

author: Rizky Alfaridzy
"""

from datetime import date

import lightgbm as lgb
import numpy as np
import pandas as pd

KOTA = {"Jakarta": 9.4, "Surabaya": 5.1, "Bandung": 4.6, "Medan": 3.9, "Semarang": 2.9,
        "Makassar": 2.8, "Palembang": 2.4, "Yogyakarta": 2.3, "Denpasar": 1.6, "Balikpapan": 1.5}
LEBARAN = [date(2024, 4, 10), date(2025, 3, 31), date(2026, 3, 20), date(2027, 3, 10)]
CIRI = ["hari", "tanggal", "ke_gajian", "ke_lebaran", "minggu_lalu", "dua_minggu_lalu", "rata_28", "naik_turun"]
JAUH = 7


def ke_lebaran(hari: pd.DatetimeIndex) -> np.ndarray:
    """Berapa hari lagi ke Lebaran terdekat. Lebih dari 20 hari dianggap tidak berpengaruh."""
    jarak = np.stack([(hari - pd.Timestamp(h)).days.to_numpy() for h in LEBARAN])
    terdekat = jarak[np.abs(jarak).argmin(0), np.arange(len(hari))]
    return np.clip(-terdekat, -20, 20)


def ke_gajian(hari: pd.DatetimeIndex) -> np.ndarray:
    """Jarak dari tanggal 25. Bulan berikutnya dihitung setelah lewat tanggal 10."""
    t = hari.day.to_numpy()
    return np.where(t >= 25, 0 - (t - 25), np.where(t <= 10, -(t + 5), 25 - t))


def karang(sampai: date, hari: int = 1000, benih: int = 7) -> pd.DataFrame:
    """Penarikan tunai harian tiap kota, dalam miliar rupiah."""
    acak = np.random.default_rng(benih)
    tanggal = pd.date_range(end=pd.Timestamp(sampai), periods=hari, freq="D")
    dow, gajian, lebaran = tanggal.dayofweek.to_numpy(), ke_gajian(tanggal), ke_lebaran(tanggal)
    bentuk = np.array([1.04, 0.97, 0.95, 0.99, 1.16, 1.08, 0.74])[dow]
    bentuk = bentuk * (1 + 0.42 * np.exp(-((gajian + 1.5) / 2.6) ** 2))
    bentuk = bentuk * np.where((lebaran > 0) & (lebaran <= 14), 1 + 1.15 * np.exp(-((lebaran - 4) / 4.2) ** 2), 1)
    bentuk = bentuk * np.where((lebaran <= 0) & (lebaran > -4), 0.55, 1)
    bagian = []
    for i, (kota, dasar) in enumerate(KOTA.items()):
        arah = 1 + np.linspace(-0.09, 0.09, hari) * acak.uniform(0.4, 1.4) * (-1 if i % 4 == 3 else 1)
        sisa = np.zeros(hari)
        for t in range(1, hari):
            sisa[t] = 0.55 * sisa[t - 1] + acak.normal(0, 0.055)
        bagian.append(pd.DataFrame({"tanggal": tanggal, "kota": kota,
                                    "tarikan": dasar * bentuk * arah * np.exp(sisa) * acak.lognormal(0, 0.035, hari)}))
    return pd.concat(bagian, ignore_index=True)


def ciri(data: pd.DataFrame) -> pd.DataFrame:
    """Semua ciri sudah diketahui tujuh hari sebelumnya, jadi tidak ada yang mengintip masa depan."""
    d = data.sort_values(["kota", "tanggal"]).copy()
    per_kota = d.groupby("kota")["tarikan"]
    d["minggu_lalu"] = per_kota.shift(JAUH)
    d["dua_minggu_lalu"] = per_kota.shift(2 * JAUH)
    d["rata_28"] = per_kota.transform(lambda s: s.shift(JAUH).rolling(28).mean())
    d["naik_turun"] = per_kota.transform(lambda s: s.shift(JAUH).rolling(28).std()) / d["rata_28"]
    d["hari"] = d["tanggal"].dt.dayofweek
    d["tanggal_bulan"] = d["tanggal"].dt.day
    hari = pd.DatetimeIndex(d["tanggal"])
    d["ke_gajian"], d["ke_lebaran"] = ke_gajian(hari), ke_lebaran(hari)
    # dihitung terhadap rata-rata kotanya, jadi satu model cukup untuk kota besar dan kecil
    d["sasaran"] = d["tarikan"] / d["rata_28"]
    d["minggu_lalu_nisbi"], d["dua_minggu_lalu_nisbi"] = d["minggu_lalu"] / d["rata_28"], d["dua_minggu_lalu"] / d["rata_28"]
    return d


def masukan(d: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "hari": d["hari"], "tanggal": d["tanggal_bulan"], "ke_gajian": d["ke_gajian"], "ke_lebaran": d["ke_lebaran"],
        "minggu_lalu": d["minggu_lalu_nisbi"], "dua_minggu_lalu": d["dua_minggu_lalu_nisbi"],
        "rata_28": np.log(d["rata_28"]), "naik_turun": d["naik_turun"],
    })[CIRI]


def model(**tambahan) -> lgb.LGBMRegressor:
    return lgb.LGBMRegressor(n_estimators=160, learning_rate=0.06, num_leaves=12, min_child_samples=25,
                             subsample=0.8, subsample_freq=1, colsample_bytree=0.9, reg_lambda=2.0,
                             random_state=7, verbosity=-1, n_jobs=2, **tambahan)


def latih(d: pd.DataFrame) -> dict[str, lgb.LGBMRegressor]:
    """Dua model: perkiraan tengah, dan jumlah yang cukup untuk sembilan dari sepuluh hari."""
    siap = d.dropna(subset=["rata_28", "naik_turun", "sasaran"])
    x, y = masukan(siap), siap["sasaran"]
    return {"tengah": model(objective="l1").fit(x, y), "aman": model(objective="quantile", alpha=0.9).fit(x, y)}


def uji_mundur(data: pd.DataFrame, putaran: int = 26) -> pd.DataFrame:
    """Berpura-pura berada di masa lalu: tiap putaran cuma boleh belajar dari yang sudah terjadi."""
    d, hasil = ciri(data), []
    akhir = d["tanggal"].max()
    for p in range(putaran, 0, -1):
        batas = akhir - pd.Timedelta(days=JAUH * p)
        latihan, ujian = d[d["tanggal"] <= batas], d[(d["tanggal"] > batas) & (d["tanggal"] <= batas + pd.Timedelta(days=JAUH))].copy()
        m = latih(latihan)
        x = masukan(ujian)
        ujian["tebakan"] = m["tengah"].predict(x) * ujian["rata_28"]
        ujian["disiapkan"] = m["aman"].predict(x) * ujian["rata_28"]
        hasil.append(ujian)
    return pd.concat(hasil, ignore_index=True)


def rapor(u: pd.DataFrame) -> dict:
    """Ukurannya dibuat dalam bahasa orang kas: meleset berapa, berapa kali kurang, berapa yang menganggur."""
    meleset = lambda kolom: float((u[kolom] - u["tarikan"]).abs().sum() / u["tarikan"].sum())  # noqa: E731
    u = u.assign(disiapkan_biasa=u["minggu_lalu"] * 1.2)
    menganggur = lambda kolom: float((u[kolom] - u["tarikan"]).clip(lower=0).groupby(u["tanggal"]).sum().mean())  # noqa: E731
    return {
        "hari_diuji": int(u["tanggal"].nunique()),
        "meleset_model": meleset("tebakan"),
        "meleset_minggu_lalu": meleset("minggu_lalu"),
        "kurang_model": float((u["disiapkan"] < u["tarikan"]).mean()),
        "kurang_biasa": float((u["disiapkan_biasa"] < u["tarikan"]).mean()),
        "menganggur_model": menganggur("disiapkan"),
        "menganggur_biasa": menganggur("disiapkan_biasa"),
    }

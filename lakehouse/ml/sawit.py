"""
Perkiraan panen sawit: berapa ton tandan buah segar tiap hektare di tiap blok bulan ini.

Kebun dan angkanya karangan. Yang ditiru sifatnya: pohon muda dan tua berbuah lebih sedikit,
kemarau baru terasa di panen setengah tahun sampai sepuluh bulan kemudian, dan pupuk yang dikurangi
tidak langsung kelihatan. Pembandingnya dua tebakan yang biasa dipakai di kebun:
sama dengan bulan lalu, dan sama dengan bulan yang sama tahun lalu.

author: Rizky Alfaridzy
"""

from datetime import date

import lightgbm as lgb
import numpy as np
import pandas as pd

CIRI = ["umur", "gambut", "pupuk", "kering_lalu", "hujan_kini", "musim_sin", "musim_cos"]
NAMA_CIRI = {"umur": "umur pohon", "gambut": "jenis tanah", "pupuk": "pupuk setahun terakhir",
             "kering_lalu": "kemarau 6 sampai 10 bulan lalu", "hujan_kini": "hujan bulan ini",
             "musim_sin": "musim", "musim_cos": "musim"}
HUJAN_BIASA = np.array([285, 240, 275, 260, 205, 150, 125, 120, 165, 240, 300, 310])


def potensi(umur: np.ndarray) -> np.ndarray:
    """Ton per hektare per tahun menurut umur: naik cepat sampai umur 9, rata, lalu turun pelan."""
    u = np.asarray(umur, float)
    return 28.5 / (1 + np.exp(-(u - 5.2) * 1.05)) * np.where(u > 15, np.exp(-(u - 15) * 0.032), 1)


def karang(sampai: date, blok: int = 96, bulan: int = 84, benih: int = 23) -> pd.DataFrame:
    acak = np.random.default_rng(benih)
    waktu = pd.date_range(end=pd.Timestamp(sampai).to_period("M").to_timestamp(), periods=bulan + 12, freq="MS")
    # dua kemarau panjang, seperti tahun El Nino
    lemah = np.ones(len(waktu))
    for pusat, lebar, dalam in ((34, 3.2, 0.62), (71, 2.4, 0.48)):
        lemah -= dalam * np.exp(-((np.arange(len(waktu)) - pusat) / lebar) ** 2)
    kebun = [HUJAN_BIASA[waktu.month - 1] * lemah * acak.lognormal(0, 0.17, len(waktu)) for _ in range(4)]
    kering = [np.maximum(0, 150 - h) for h in kebun]
    bagian = []
    for b in range(blok):
        k, tanam, luas = b % 4, int(acak.choice(range(1999, 2023))), round(acak.uniform(19, 34), 1)
        gambut, sifat = int(k == 3 or acak.random() < 0.12), acak.normal(0, 0.045)
        pupuk = np.clip(acak.normal(6.6, 0.9) + np.cumsum(acak.normal(0, 0.16, len(waktu))), 1.5, 9.5)
        if acak.random() < 0.25:
            a = acak.integers(24, len(waktu) - 14)
            pupuk[a:a + 14] *= 0.45
        sisa = 0.0
        for t in range(12, len(waktu)):
            umur = waktu[t].year + (waktu[t].month - 1) / 12 - tanam
            if umur < 3:
                continue
            kl, pk, hj = kering[k][t - 10:t - 5].mean(), pupuk[t - 12:t].mean(), kebun[k][t]
            musim = 1 + 0.17 * np.sin(2 * np.pi * (waktu[t].month - 6.5) / 12)
            hasil = potensi(umur) / 12 * musim * (1 - 0.0052 * kl) * (0.66 + 0.34 * min(1, pk / 7.2))
            hasil *= (1 - 0.16 * max(0, (hj - 330) / 170)) * (0.9 if gambut else 1)
            sisa = 0.45 * sisa + acak.normal(0, 0.045)
            bagian.append((f"{'ABCD'[k]}{b // 4 + 1:02d}", "ABCD"[k], waktu[t], tanam, luas, gambut, umur, pk, kl, hj,
                           hasil * np.exp(sifat + sisa)))
    return pd.DataFrame(bagian, columns=["blok", "afdeling", "bulan", "tahun_tanam", "luas", "gambut", "umur", "pupuk",
                                         "kering_lalu", "hujan_kini", "ton_per_ha"])


def ciri(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values(["blok", "bulan"]).copy()
    sudut = 2 * np.pi * (d["bulan"].dt.month - 1) / 12
    d["musim_sin"], d["musim_cos"] = np.sin(sudut), np.cos(sudut)
    per = d.groupby("blok")["ton_per_ha"]
    d["bulan_lalu"], d["tahun_lalu"] = per.shift(1), per.shift(12)
    return d


def latih(d: pd.DataFrame) -> lgb.LGBMRegressor:
    # arah pengaruhnya dikunci mengikuti ilmu kebunnya: makin kering makin turun, makin dipupuk tidak mungkin turun
    return lgb.LGBMRegressor(n_estimators=170, learning_rate=0.06, num_leaves=11, min_child_samples=30, subsample=0.8,
                             subsample_freq=1, colsample_bytree=0.9, reg_lambda=2.0, random_state=23, verbosity=-1, n_jobs=2,
                             monotone_constraints=[0, -1, 1, -1, 0, 0, 0]).fit(d[CIRI], d["ton_per_ha"])


def uji_mundur(data: pd.DataFrame, bulan: int = 18) -> pd.DataFrame:
    d, hasil = ciri(data), []
    for batas in sorted(d["bulan"].unique())[-bulan:]:
        ujian = d[d["bulan"] == batas].dropna(subset=["tahun_lalu"]).copy()
        ujian["tebakan"] = latih(d[d["bulan"] < batas]).predict(ujian[CIRI])
        hasil.append(ujian)
    return pd.concat(hasil, ignore_index=True)


def rapor(u: pd.DataFrame) -> dict:
    ton = lambda k: u[k] * u["luas"]  # noqa: E731
    meleset = lambda k: float((ton(k) - ton("ton_per_ha")).abs().sum() / ton("ton_per_ha").sum())  # noqa: E731
    kebun = lambda k: float((ton(k).groupby(u["bulan"]).sum() - ton("ton_per_ha").groupby(u["bulan"]).sum()).abs().sum()  # noqa: E731
                            / ton("ton_per_ha").sum())
    return {"bulan_diuji": int(u["bulan"].nunique()), "blok": int(u["blok"].nunique()),
            "meleset_model": meleset("tebakan"), "meleset_bulan_lalu": meleset("bulan_lalu"), "meleset_tahun_lalu": meleset("tahun_lalu"),
            "kebun_model": kebun("tebakan"), "kebun_bulan_lalu": kebun("bulan_lalu"), "kebun_tahun_lalu": kebun("tahun_lalu")}

"""
Melatih satu model, membandingkannya dengan tebakan sederhana dan dengan versi yang sedang dipakai,
lalu menulis ramalannya ke lakehouse. Versi baru yang kalah tidak dipasang.

pakai: python belajar.py tunai|janggal|sawit [jelek]

author: Rizky Alfaridzy
"""

import os
import sys
from datetime import date, datetime, timedelta

import mlflow
import mlflow.lightgbm
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from gudang import log, trino

sys.path.insert(0, os.environ.get("ML", "/opt/airflow/ml"))
import janggal  # noqa: E402
import sawit  # noqa: E402
import tunai  # noqa: E402

DIPAKAI = "dipakai"


def tulis(tabel: str, d: pd.DataFrame, jenis: dict[str, str]) -> None:
    """Isi lama diganti sekaligus. Yang sedang membuka dashboard tidak pernah melihat tabel kosong."""
    def nilai(v, j: str) -> str:
        if v is None or v is pd.NaT or (isinstance(v, float) and np.isnan(v)):
            return "NULL"
        if j in ("double", "integer", "bigint"):
            return repr(float(v)) if j == "double" else str(int(v))
        if j == "boolean":
            return "true" if v else "false"
        teks = (v.strftime("%Y-%m-%d") if j == "date" else str(v)).replace("'", "''")
        return f"'{teks}'"

    baris = [f"({', '.join(nilai(v, j) for v, j in zip(b, jenis.values(), strict=True))})" for b in d[list(jenis)].itertuples(index=False)]
    kolom = ", ".join(f"CAST({k} AS {'timestamp(6)' if j == 'timestamp' else j}) AS {k}" for k, j in jenis.items())
    kepala = f"SELECT {kolom}, current_timestamp AS dibuat FROM (VALUES "
    ekor = f") AS t ({', '.join(jenis)})"
    # satu perintah Trino paling panjang sejuta huruf, jadi yang besar ditulis dalam beberapa potong
    potong, muat = [[]], 0
    for b in baris:
        if muat + len(b) > 800_000:
            potong.append([])
            muat = 0
        potong[-1].append(b)
        muat += len(b) + 2
    with trino("ml") as db:
        kursor = db.cursor()
        for i, p in enumerate(potong):
            awal = f"CREATE OR REPLACE TABLE ramalan.{tabel} AS " if i == 0 else f"INSERT INTO ramalan.{tabel} "
            kursor.execute(awal + kepala + ", ".join(p) + ekor)
            kursor.fetchall()
    log.info("ramalan.%s: %s baris", tabel, len(d))


def tentukan(nama: str, versi: str, baru: float, biasa: float) -> str:
    """Yang dipasang cuma yang lebih baik dari tebakan sederhana, dan tidak lebih buruk dari yang sekarang dipakai."""
    meja = MlflowClient()
    try:
        kini = meja.get_model_version_by_alias(nama, DIPAKAI)
    except MlflowException:
        kini = None
    if baru >= biasa:
        putusan = f"versi {versi} tidak dipasang, kalah dari tebakan sederhana ({baru:.1%} dibanding {biasa:.1%})"
    elif kini and baru > float(kini.tags["meleset"]) * 1.02:
        putusan = f"versi {versi} tidak dipasang, versi {kini.version} masih lebih baik ({float(kini.tags['meleset']):.1%} dibanding {baru:.1%})"
    else:
        meja.set_registered_model_alias(nama, DIPAKAI, versi)
        kini, putusan = meja.get_model_version(nama, versi), f"versi {versi} dipasang, meleset {baru:.1%} dibanding {biasa:.1%}"
    meja.set_model_version_tag(nama, versi, "putusan", putusan)
    log.info(putusan)
    if kini is None:
        raise SystemExit("Belum ada model yang layak dipakai, jadi ramalannya tidak ditulis.")
    return kini.version


def daftarkan(nama: str, model, contoh: pd.DataFrame, meleset: float) -> str:
    isi = mlflow.lightgbm.log_model(model, name=nama, input_example=contoh, registered_model_name=nama)
    versi = str(isi.registered_model_version)
    MlflowClient().set_model_version_tag(nama, versi, "meleset", str(meleset))
    return versi


def uang_tunai(hari_ini: date, jelek: bool) -> dict:
    data = tunai.karang(hari_ini - timedelta(days=1))
    belajar = data.assign(tarikan=np.random.default_rng(1).permutation(data["tarikan"])) if jelek else data
    uji = tunai.uji_mundur(belajar).drop(columns=["tarikan", "minggu_lalu"])
    uji = uji.merge(tunai.ciri(data)[["tanggal", "kota", "tarikan", "minggu_lalu"]], on=["tanggal", "kota"])
    r = tunai.rapor(uji)
    mlflow.log_metrics(r)
    m = tunai.latih(tunai.ciri(belajar))
    contoh = tunai.masukan(tunai.ciri(data).dropna()).tail(3)
    versi = daftarkan("uang_tunai", m["tengah"].booster_, contoh, r["meleset_model"])
    aman = daftarkan("uang_tunai_aman", m["aman"].booster_, contoh, r["meleset_model"])
    pakai = tentukan("uang_tunai", versi, r["meleset_model"], r["meleset_minggu_lalu"])
    if pakai == versi:
        MlflowClient().set_registered_model_alias("uang_tunai_aman", DIPAKAI, aman)

    # tujuh hari ke depan, dihitung dengan versi yang dipakai
    depan = pd.MultiIndex.from_product([pd.date_range(hari_ini, periods=tunai.JAUH), tunai.KOTA], names=["tanggal", "kota"]).to_frame(index=False)
    d = tunai.ciri(pd.concat([data, depan], ignore_index=True))
    d = d[d["tanggal"] >= pd.Timestamp(hari_ini)].copy()
    for kolom, nama in (("tebakan", "uang_tunai"), ("disiapkan", "uang_tunai_aman")):
        d[kolom] = mlflow.lightgbm.load_model(f"models:/{nama}@{DIPAKAI}").predict(tunai.masukan(d)) * d["rata_28"]
    if pakai == versi:
        semua = pd.concat([uji[uji["tanggal"] > uji["tanggal"].max() - pd.Timedelta(days=90)], d])
        tulis("uang_tunai", semua.assign(nyata=semua["tarikan"], depan=semua["tarikan"].isna()).sort_values(["tanggal", "kota"]),
              {"tanggal": "date", "kota": "varchar", "nyata": "double", "tebakan": "double", "disiapkan": "double",
               "minggu_lalu": "double", "depan": "boolean"})
    return {"model": "Uang tunai bank", "ukuran": "meleset", "hasil_model": r["meleset_model"], "cara_biasa": "sama dengan minggu lalu",
            "hasil_biasa": r["meleset_minggu_lalu"], "makin_kecil_makin_baik": True, "versi": pakai, "dipasang": pakai == versi}


def kartu_dicuri(hari_ini: date, jelek: bool) -> dict:
    data = janggal.ciri(janggal.karang(datetime.combine(hari_ini - timedelta(days=90), datetime.min.time())))
    lama, baru = janggal.belah(data)
    belajar = lama.assign(janggal=np.random.default_rng(1).permutation(lama["janggal"])) if jelek else lama
    m = janggal.latih(belajar)
    nilai = m.predict_proba(baru[janggal.CIRI])[:, 1]
    r = janggal.rapor(baru, nilai)
    mlflow.log_metrics(r)
    versi = daftarkan("kartu_dicuri", m.booster_, baru[janggal.CIRI].tail(3), 1 - r["ketemu_model"])
    pakai = tentukan("kartu_dicuri", versi, 1 - r["ketemu_model"], 1 - r["ketemu_aturan"])
    if pakai == versi:
        sebab = m.booster_.predict(baru[janggal.CIRI], pred_contrib=True)[:, :-1].argmax(axis=1)
        d = baru.assign(nilai=nilai, sebab=np.array(janggal.CIRI)[sebab], hari=baru["waktu"].dt.date)
        # yang dikirim ke petugas paling banyak sepuluh sehari, dan cuma yang cukup meyakinkan
        d = d[d["nilai"] >= 0.5].sort_values("nilai", ascending=False).groupby("hari").head(10).sort_values("waktu", ascending=False)
        d["alasan"] = [janggal.alasan(b.sebab, b) for b in d.itertuples()]
        d["lewat"] = d["kanal"].map({v: k for k, v in janggal.KANAL.items()})
        d["nasabah"], d["kota"], d["benar"] = "N" + d["orang"].astype(str).str.zfill(4), d["nama_kota"], d["janggal"] == 1
        d["waktu"] = d["waktu"].dt.strftime("%Y-%m-%d %H:%M:%S")
        tulis("kartu_dicuri", d, {"waktu": "timestamp", "nasabah": "varchar", "kota": "varchar", "lewat": "varchar", "nominal": "bigint",
                                  "nilai": "double", "alasan": "varchar", "benar": "boolean"})
    return {"model": "Kartu yang dicuri", "ukuran": "pencurian yang ketahuan", "hasil_model": r["ketemu_model"],
            "cara_biasa": "curigai yang di atas sepuluh juta", "hasil_biasa": r["ketemu_aturan"], "makin_kecil_makin_baik": False,
            "versi": pakai, "dipasang": pakai == versi}


def panen_sawit(hari_ini: date, jelek: bool) -> dict:
    data = sawit.karang(hari_ini)
    belajar = data.assign(ton_per_ha=np.random.default_rng(1).permutation(data["ton_per_ha"])) if jelek else data
    uji = sawit.uji_mundur(belajar).drop(columns=["ton_per_ha", "bulan_lalu", "tahun_lalu"])
    uji = uji.merge(sawit.ciri(data)[["blok", "bulan", "ton_per_ha", "bulan_lalu", "tahun_lalu"]], on=["blok", "bulan"])
    r = sawit.rapor(uji)
    mlflow.log_metrics(r)
    biasa = min(r["meleset_bulan_lalu"], r["meleset_tahun_lalu"])
    versi = daftarkan("panen_sawit", sawit.latih(sawit.ciri(belajar)).booster_, sawit.ciri(data)[sawit.CIRI].tail(3), r["meleset_model"])
    pakai = tentukan("panen_sawit", versi, r["meleset_model"], biasa)
    if pakai == versi:
        d = uji.assign(nyata=uji["ton_per_ha"] * uji["luas"], ramalan=uji["tebakan"] * uji["luas"], terakhir=uji["bulan"] == uji["bulan"].max())
        tulis("panen_sawit", d.sort_values(["bulan", "blok"]),
              {"bulan": "date", "blok": "varchar", "afdeling": "varchar", "tahun_tanam": "integer", "luas": "double", "umur": "double",
               "pupuk": "double", "nyata": "double", "ramalan": "double", "terakhir": "boolean"})
    return {"model": "Panen sawit", "ukuran": "meleset", "hasil_model": r["meleset_model"], "cara_biasa": "sama dengan bulan atau tahun lalu",
            "hasil_biasa": biasa, "makin_kecil_makin_baik": True, "versi": pakai, "dipasang": pakai == versi}


def main() -> None:
    apa, jelek = sys.argv[1], "jelek" in sys.argv[2:]
    judul = {"tunai": ("uang tunai", uang_tunai), "janggal": ("kartu dicuri", kartu_dicuri), "sawit": ("panen sawit", panen_sawit)}
    nama, kerja = judul[apa]
    hari_ini = date.today()
    mlflow.set_experiment(nama)
    with mlflow.start_run(run_name=f"{hari_ini}{' sengaja dibuat jelek' if jelek else ''}"):
        mlflow.log_params({"hari": str(hari_ini), "data_diacak": jelek})
        r = kerja(hari_ini, jelek)
    if not r.pop("dipasang"):
        log.info("Dashboard tetap memakai versi %s.", r["versi"])
        return
    tulis(f"rapor_{apa}", pd.DataFrame([r]),
          {"model": "varchar", "ukuran": "varchar", "hasil_model": "double", "cara_biasa": "varchar", "hasil_biasa": "double",
           "makin_kecil_makin_baik": "boolean", "versi": "integer"})


if __name__ == "__main__":
    main()

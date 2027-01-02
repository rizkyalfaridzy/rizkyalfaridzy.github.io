"""
Bentuk satu transaksi dan kebiasaan orang bertransaksi.

author: Rizky Alfaridzy
"""

import random
import uuid
from datetime import datetime, timedelta, timezone

from nasabah import nasabah, nomor_acak

WIB = timezone(timedelta(hours=7))
# peluang dipakai, peluang uang masuk, lalu besarnya dibanding saldo: kalau masuk, kalau keluar
KANAL = {
    "mobile": (52, 0.34, 0.0105, 0.0055),
    "qris": (21, 0.10, 0.0120, 0.0020),
    "atm": (13, 0.06, 0.0150, 0.0090),
    "teller": (6, 0.62, 0.0260, 0.0160),
    "transfer": (8, 0.58, 0.0240, 0.0130),
}
CATATAN = {
    ("qris", "keluar"): ["Kopi susu", "Nasi padang", "Bensin", "Parkir", "Belanja pasar", "Pulsa", "Bakso", "Obat"],
    ("qris", "masuk"): ["Hasil warung", "Patungan"],
    ("mobile", "keluar"): ["Listrik", "Kirim ke orang tua", "Belanja online", "Uang sekolah", "Sewa kos", "Tiket kereta"],
    ("mobile", "masuk"): ["Dari saudara", "Hasil jualan", "Uang kembali"],
    ("atm", "keluar"): ["Tarik tunai"],
    ("atm", "masuk"): ["Setor tunai"],
    ("teller", "keluar"): ["Tarik tunai di cabang"],
    ("teller", "masuk"): ["Setor tunai di cabang"],
    ("transfer", "keluar"): ["Bayar pemasok", "Cicilan rumah", "Kirim antarbank"],
    ("transfer", "masuk"): ["Gaji", "Pembayaran pelanggan", "Kiriman antarbank"],
}
# seberapa ramai tiap jam, pukul 0 sampai 23
RAMAI = [2, 1, 1, 1, 2, 5, 9, 14, 20, 25, 27, 26, 28, 24, 22, 21, 22, 24, 23, 21, 17, 12, 7, 4]


def ramai(waktu: datetime) -> float:
    """Tanggal gajian ramai, hari Minggu sepi."""
    nilai = RAMAI[waktu.hour] / 15
    if waktu.weekday() == 6:
        nilai *= 0.72
    if waktu.day in (25, 26, 27, 28, 1):
        nilai *= 1.35
    return nilai


def transaksi(waktu: datetime, acak: random.Random, asal: str) -> dict:
    """Satu transaksi yang wajar. Besarnya mengikuti saldo orangnya."""
    orang = nasabah(nomor_acak(acak))
    kanal = acak.choices(list(KANAL), [k[0] for k in KANAL.values()])[0]
    if kanal == "atm" and orang["saldo_awal"] < 4_000_000:
        kanal = "qris"
    _, peluang_masuk, porsi_masuk, porsi_keluar = KANAL[kanal]
    arah = "masuk" if acak.random() < peluang_masuk else "keluar"
    porsi = porsi_masuk if arah == "masuk" else porsi_keluar
    bulat = 50_000 if kanal == "atm" else 500
    nominal = int(orang["saldo_awal"] * porsi * acak.lognormvariate(-0.12, 0.5)) // bulat * bulat
    return {
        "id": str(uuid.UUID(int=acak.getrandbits(128), version=4)),
        "waktu": waktu.astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
        "nasabah": orang["nomor"],
        "kota": orang["kota"],
        "kanal": kanal,
        "arah": arah,
        "nominal": max(bulat, nominal),
        "keterangan": acak.choice(CATATAN[(kanal, arah)]),
        "asal": asal,
    }

"""
Nasabah karangan. Nomor yang sama selalu menghasilkan orang yang sama,
jadi pengirim transaksi dan berkas di NAS membicarakan orang yang sama.

author: Rizky Alfaridzy
"""

import random
from datetime import date, timedelta
from functools import lru_cache

AWAL = 1_000_001
JUMLAH = 20_000
KOTA = {
    "Jakarta": 28, "Surabaya": 14, "Bandung": 13, "Medan": 10, "Semarang": 8,
    "Makassar": 8, "Palembang": 7, "Yogyakarta": 6, "Denpasar": 3, "Balikpapan": 3,
}
DEPAN = (
    "Adi Agus Aisyah Andi Anisa Ardi Ayu Bagus Bayu Bima Citra Danang Dedi Dewi Dian Dimas Dina Eka Eko Endah "
    "Fajar Farah Fitri Galih Gita Hadi Hana Hendra Ika Ilham Indah Intan Irfan Joko Kartika Laras Lestari Lina "
    "Maya Mega Nadia Nanda Nur Putra Putri Rahma Rama Rani Ratna Reza Rina Rizal Sandi Sari Sigit Siti Surya "
    "Tari Teguh Tika Tono Umar Vina Wahyu Wati Widya Wulan Yani Yoga Yudi Yuni Zahra"
).split()
BELAKANG = (
    "Anggraini Aprilia Ardiansyah Basuki Cahyani Darmawan Firmansyah Gunawan Halim Handayani Hapsari Hartono "
    "Hidayat Iskandar Kurniawan Kusuma Lubis Maharani Mahendra Maulana Nasution Nugroho Oktaviani Permata "
    "Prabowo Pramono Prasetyo Pratama Purnama Puspita Rahayu Rahman Ramadhan Saputra Santoso Setiawan "
    "Siregar Subagyo Sulistyo Susanto Syahputra Utami Wibowo Wicaksono Widodo Wijaya Yulianti"
).split()


@lru_cache(maxsize=None)
def nasabah(nomor: int) -> dict:
    """Satu orang lengkap dengan kota, tanggal buka rekening, dan saldo awalnya."""
    acak = random.Random(nomor)
    saldo = int(acak.lognormvariate(15.6, 1.05)) // 1000 * 1000
    return {
        "nomor": str(nomor),
        "nama": f"{acak.choice(DEPAN)} {acak.choice(BELAKANG)}",
        "kota": acak.choices(list(KOTA), list(KOTA.values()))[0],
        "dibuka": (date(2014, 1, 6) + timedelta(days=acak.randrange(4200))).isoformat(),
        "saldo_awal": max(1_000_000, min(saldo, 900_000_000)),
    }


def nomor_acak(acak: random.Random) -> int:
    """Sebagian kecil nasabah jauh lebih sering bertransaksi daripada yang lain."""
    return AWAL + int(JUMLAH * acak.random() ** 1.5)

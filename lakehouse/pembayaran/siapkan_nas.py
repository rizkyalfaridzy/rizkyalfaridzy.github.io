"""
Mengisi folder masuk/ di NAS: daftar nasabah, riwayat transaksi sebulan terakhir, dan dua video.
Tiap berkas punya lembar kontrol berisi jumlah baris dan total rupiahnya,
supaya penerima bisa memeriksa apakah berkasnya utuh.

author: Rizky Alfaridzy
"""

import csv
import gzip
import json
import os
import random
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

from nasabah import AWAL, JUMLAH, nasabah
from transaksi import WIB, ramai, transaksi

MASUK = Path(os.environ.get("NAS", "/nas")) / "masuk"
KAMERA = Path(os.environ.get("KAMERA", "/kamera"))
HARI = int(os.environ.get("HARI_RIWAYAT", "35"))
PER_HARI = int(os.environ.get("TRANSAKSI_PER_HARI", "9000"))


def tulis(tujuan: Path, baris: list[dict], kolom_total: str) -> None:
    """Ditulis ke nama sementara dulu, baru diganti nama. Pembaca tidak pernah melihat berkas setengah jadi."""
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    sementara = tujuan.with_name("." + tujuan.name)
    with gzip.open(sementara, "wt", newline="", encoding="utf-8") as f:
        penulis = csv.DictWriter(f, fieldnames=list(baris[0]))
        penulis.writeheader()
        penulis.writerows(baris)
    kontrol = {"berkas": tujuan.name, "baris": len(baris), "total": sum(b[kolom_total] for b in baris)}
    tujuan.with_name(tujuan.name + ".kontrol.json").write_text(json.dumps(kontrol, indent=2) + "\n")
    sementara.rename(tujuan)


def sehari(hari: datetime, sampai: datetime) -> list[dict]:
    """Transaksi satu hari, lebih ramai di jam sibuk."""
    acak = random.Random(hari.toordinal())
    hasil = []
    for jam in range(24):
        awal = hari.replace(hour=jam)
        for _ in range(int(PER_HARI / 24 * ramai(awal) * acak.uniform(0.9, 1.1))):
            waktu = awal + timedelta(seconds=acak.random() * 3600)
            if waktu < sampai:
                hasil.append(transaksi(waktu, acak, "riwayat"))
    return sorted(hasil, key=lambda b: b["waktu"])


def salin_video() -> None:
    """Video dari drone dan dari kamera di kantor cabang, beserta catatan letak kameranya."""
    for berkas in sorted(KAMERA.glob("video/*")):
        sementara = MASUK / "video" / f".{berkas.name}"
        shutil.copyfile(berkas, sementara)
        sementara.rename(MASUK / "video" / berkas.name)


def main() -> int:
    if KAMERA.exists():
        salin_video()
    penanda = MASUK / ".sudah-diisi"
    if penanda.exists():
        print("NAS sudah terisi")
        return 0
    sekarang = datetime.now(WIB).replace(microsecond=0)
    hari_ini = sekarang.replace(hour=0, minute=0, second=0)
    orang = [nasabah(AWAL + i) for i in range(JUMLAH)]
    tulis(MASUK / "nasabah" / f"nasabah-{hari_ini:%Y%m%d}.csv.gz", orang, "saldo_awal")
    jumlah = 0
    for mundur in range(HARI, -1, -1):
        hari = hari_ini - timedelta(days=mundur)
        baris = sehari(hari, sekarang)
        if baris:
            tulis(MASUK / "transaksi" / f"transaksi-{hari:%Y%m%d}.csv.gz", baris, "nominal")
            jumlah += len(baris)
    penanda.touch()
    print(f"{len(orang):,} nasabah dan {jumlah:,} transaksi ditaruh di {MASUK}".replace(",", "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())

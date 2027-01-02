"""
Menyuruh modelnya membaca dua video di NAS, lalu memastikan hasilnya masuk ke Iceberg,
bisa dibuka lagi videonya, dan cuma terbuka untuk yang berhak.

author: Rizky Alfaridzy
"""

import subprocess
import sys
import urllib.request

from masuk import ALAMAT, DI_SINI, Tamu, hasil, hitung


def sepotong(tamu: Tamu, jalur: str) -> tuple[int, int]:
    """Minta seratus byte saja, seperti browser waktu videonya digeser."""
    minta = urllib.request.Request(ALAMAT + jalur, headers={"Range": "bytes=1000-1099"})
    with tamu.ikut.open(minta, timeout=60) as jawab:
        return jawab.status, len(jawab.read())


def main() -> int:
    jalan = subprocess.run(["./jalan.sh", "video"], cwd=DI_SINI, capture_output=True, text=True)
    print(jalan.stdout[-400:], jalan.stderr[-400:] if jalan.returncode else "")
    hasil(jalan.returncode == 0, "kedua video dibaca lewat Airflow")
    sari, budi = Tamu(), Tamu()
    sari.masuk("sari")
    budi.masuk("budi")

    _, k = sari.data("/api/kebun")
    hasil(k.get("tercatat") == 136 and k.get("terlihat") == 128 and len(k.get("hilang", [])) == 8,
          f"{k.get('terlihat')} dari {k.get('tercatat')} pohon terlihat, {len(k.get('hilang', []))} titik kosong atau pohonnya mati")
    _, a = sari.data("/api/antrean")
    puncak = max(a.get("jam", [{}]), key=lambda j: j.get("paling_panjang", 0))
    hasil(len(a.get("menit", [])) == 420 and puncak.get("jam") == 11,
          f"antrean paling panjang {puncak.get('paling_panjang')} orang, jam {puncak.get('jam')}.{puncak.get('menit')}")
    kode, banyak = sepotong(sari, "/api/video/antrean.mp4")
    hasil((kode, banyak) == (206, 100), f"videonya bisa dibuka dari tengah (kode {kode}, {banyak} byte)")
    tolak = [budi.data(j)[0] for j in ("/api/kebun", "/api/antrean", "/api/video/kebun.mp4")]
    hasil(tolak == [403, 403, 403], f"teller tidak bisa membukanya {tolak}")

    print(f"\n{hitung['lulus']} lulus, {hitung['gagal']} gagal")
    return 1 if hitung["gagal"] else 0


if __name__ == "__main__":
    sys.exit(main())

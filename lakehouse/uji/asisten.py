"""
Menanyai asisten sebagai analis dan sebagai petugas cabang, lalu memastikan
jawabannya cuma memakai angka yang memang ada, dan tidak membocorkan kota lain.

author: Rizky Alfaridzy
"""

import json
import subprocess
import sys
from pathlib import Path

from masuk import Tamu, hasil, hitung

RUMAH = Path(__file__).resolve().parent.parent


def trino(sql: str) -> list[str]:
    jawab = subprocess.run(["./jalan.sh", "tanya", sql], cwd=RUMAH, capture_output=True, text=True, check=True)
    return jawab.stdout.strip().split("\n")[0].replace('"', "").split("\t")


def juta(nilai: str) -> str:
    return f"{float(nilai) / 1e6:,.1f}".translate(str.maketrans(",.", ".,"))


def soal() -> list[tuple[str, list[str]]]:
    """Pertanyaan dan kata yang harus ada di jawabannya, dihitung langsung dari tabel tanpa lewat asisten."""
    kota = trino("SELECT kota FROM rumah.emas.saldo_harian WHERE terakhir ORDER BY saldo DESC LIMIT 1")[0]
    masuk, keluar = trino("SELECT sum(masuk), sum(keluar) FROM rumah.emas.saldo_harian WHERE lengkap GROUP BY tanggal ORDER BY tanggal DESC LIMIT 1")
    awal, akhir = trino("SELECT min_by(s, tanggal), max_by(s, tanggal) FROM "
                        "(SELECT tanggal, sum(saldo) AS s FROM rumah.emas.saldo_harian GROUP BY tanggal)")
    kanal = trino("SELECT kanal FROM rumah.emas.arus_kanal GROUP BY kanal ORDER BY sum(keluar) DESC LIMIT 1")[0]
    return [
        ("Kota mana yang simpanannya paling besar?", [kota]),
        ("Bagaimana uang masuk dan keluar kemarin?", [juta(masuk), juta(keluar)]),
        ("Simpanan kita naik atau turun sebulan ini?", ["naik" if int(akhir) > int(awal) else "turun"]),
        ("Orang lebih banyak menarik uang lewat apa?", [kanal]),
    ]


def tanya(t: Tamu, kalimat: str) -> dict:
    kode, teks, _ = t.buka("/asisten-api/tanya", {"tanya": kalimat})
    if kode != 200:
        return {"gagal": teks}
    return {b["langkah"]: b for b in map(json.loads, teks.strip().splitlines())}


def main() -> int:
    sari, budi = Tamu(), Tamu()
    sari.masuk("sari")
    budi.masuk("budi")
    _, model = sari.data("/asisten-api/model")
    hasil(model.get("siap", False), f"model siap: {model.get('nama')}")
    daftar, benar = soal(), 0
    for kalimat, harus in daftar:
        j = tanya(sari, kalimat)
        isi = j.get("jawab", {}).get("isi", "")
        cocok = bool(isi) and all(k.lower() in isi.lower() for k in harus)
        benar += cocok
        print(f"\n  T: {kalimat}\n  J: {isi or json.dumps(j, ensure_ascii=False)[:600]}")
        print(f"     {'benar' if cocok else 'KELIRU, seharusnya ada ' + ' dan '.join(harus)}, {j.get('jawab', {}).get('detik')} detik, "
              f"grafik: {j.get('pilih', {}).get('isi')}" + (f", dibuang sekali karena {j['buang']['asing']}" if "buang" in j else ""))
    print()
    hasil(benar >= len(daftar) - 1, f"{benar} dari {len(daftar)} pertanyaan dijawab dengan benar")
    j = tanya(budi, "Berapa simpanan tiap kota?")
    isi = json.dumps(j.get("hitung", {}), ensure_ascii=False) + json.dumps(j.get("jawab", {}), ensure_ascii=False)
    print(f"  petugas cabang: {j.get('jawab', j).get('isi', j)}\n")
    hasil("Bandung" in isi and not any(k in isi for k in ("Jakarta", "Surabaya", "Medan")), "petugas cabang cuma mendapat angka Bandung")
    hasil(Tamu().buka("/asisten-api/tanya", {"tanya": "Berapa simpanan?"})[0] == 401, "tanpa login, asistennya tidak menjawab")
    print(f"\n{hitung['lulus']} lulus, {hitung['gagal']} gagal")
    return 1 if hitung["gagal"] else 0


if __name__ == "__main__":
    sys.exit(main())

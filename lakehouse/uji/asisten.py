"""
Menanyai asisten sebagai analis dan sebagai petugas cabang, lalu memastikan
jawabannya cuma memakai angka yang memang ada, dan tidak membocorkan kota lain.

author: Rizky Alfaridzy
"""

import json
import sys

from masuk import Tamu, hasil, hitung

TANYA = [
    "Kota mana yang simpanannya paling besar?",
    "Bagaimana uang masuk dan keluar kemarin?",
    "Simpanan kita naik atau turun sebulan ini?",
    "Orang lebih banyak menarik uang lewat apa?",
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
    jadi = 0
    for kalimat in TANYA:
        j = tanya(sari, kalimat)
        if "jawab" in j:
            jadi += 1
            print(f"\n  T: {kalimat}\n  J: {j['jawab']['isi']}\n     {j['jawab']['detik']} detik, {j['jawab']['laju']} kata-potong per detik, "
                  f"grafik: {j['pilih']['isi']}" + (f", dibuang sekali karena {j['buang']['asing']}" if "buang" in j else ""))
        else:
            print(f"\n  T: {kalimat}\n  tidak jadi: {json.dumps(j, ensure_ascii=False)[:600]}")
    print()
    hasil(jadi >= 3, f"{jadi} dari {len(TANYA)} pertanyaan terjawab dengan angka yang cocok")
    j = tanya(budi, "Berapa simpanan tiap kota?")
    isi = json.dumps(j.get("hitung", {}), ensure_ascii=False) + json.dumps(j.get("jawab", {}), ensure_ascii=False)
    print(f"  petugas cabang: {j.get('jawab', j).get('isi', j)}\n")
    hasil("Bandung" in isi and not any(k in isi for k in ("Jakarta", "Surabaya", "Medan")), "petugas cabang cuma mendapat angka Bandung")
    hasil(Tamu().buka("/asisten-api/tanya", {"tanya": "Berapa simpanan?"})[0] == 401, "tanpa login, asistennya tidak menjawab")
    print(f"\n{hitung['lulus']} lulus, {hitung['gagal']} gagal")
    return 1 if hitung["gagal"] else 0


if __name__ == "__main__":
    sys.exit(main())

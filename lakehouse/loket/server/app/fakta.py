"""
Mengubah data grafik menjadi kalimat fakta, dan memastikan asisten tidak menyebut angka lain.

author: Rizky Alfaridzy
"""

import re
from datetime import UTC, datetime

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
SATUAN = {"miliar": "miliar", "juta": "juta"}
ANGKA = re.compile(r"\d+(?:[.,]\d+)*")


def tulis(nilai: float, satuan: str) -> str:
    """Angka dalam gaya Indonesia: titik untuk ribuan, koma untuk pecahan."""
    def titik(n: float, pecahan: int) -> str:
        return f"{n:,.{pecahan}f}".replace(",", " ").replace(".", ",").replace(" ", ".")

    if satuan == "rupiah":
        for batas, nama in ((1e12, "triliun"), (1e9, "miliar"), (1e6, "juta")):
            if abs(nilai) >= batas:
                return f"Rp{titik(nilai / batas, 1)} {nama}"
        return f"Rp{titik(nilai, 0)}"
    if satuan in SATUAN:
        return f"Rp{titik(nilai, 1)} {satuan}"
    if satuan in ("ton", "persen"):
        return f"{titik(nilai, 1)} {satuan}"
    return titik(nilai, 0 if float(nilai).is_integer() else 1)


def satuan_dari(judul: str, kolom: str) -> str:
    teks = f"{judul} {kolom}".lower()
    if "miliar" in teks:
        return "miliar"
    if "juta" in teks:
        return "juta"
    for s in ("ton", "persen"):
        if re.search(rf"\b{s}\b", teks.replace("_", " ")):
            return s
    return "rupiah" if "rupiah" in teks or "saldo" in teks else ""


def waktu(nilai) -> datetime | None:
    if isinstance(nilai, int | float) and nilai > 1e11:
        return datetime.fromtimestamp(nilai / 1000, UTC)
    if isinstance(nilai, str):
        try:
            return datetime.fromisoformat(nilai.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def nama_ukuran(kolom: str) -> str:
    return {"masuk": "uang masuk", "keluar": "uang keluar", "saldo": "simpanan", "jumlah_transaksi": "transaksi",
            "jumlah_nasabah": "nasabah", "nyata": "yang terjadi", "tebakan": "perkiraan", "ramalan": "perkiraan",
            "disiapkan": "yang disiapkan"}.get(re.sub(r"_(juta|miliar|rupiah|ton|persen)$", "", kolom), kolom.replace("_", " "))


def rangkum(judul: str, isi: dict, maks: int = 14) -> list[str]:
    baris = isi.get("data") or []
    if not baris:
        return [f"{judul}: tidak ada datanya."]
    kolom = list(baris[0])
    ukuran = [k for k in kolom if all(isinstance(b[k], int | float) or b[k] is None for b in baris) and waktu(baris[0][k]) is None]
    sumbu = next((k for k in kolom if k not in ukuran), None)
    per_waktu = sumbu is not None and waktu(baris[0][sumbu]) is not None
    fakta = []
    for u in ukuran:
        nilai = [(b[sumbu] if sumbu else None, float(b[u])) for b in baris if b[u] is not None]
        if nilai:
            fakta += (deret if per_waktu else kelompok)(nama_ukuran(u), nilai, satuan_dari(judul, u))
    return [f"{judul}: {f}" for f in fakta][:maks]


def deret(nama: str, nilai: list, satuan: str) -> list[str]:
    nilai = sorted((waktu(w), n) for w, n in nilai)
    jam = (nilai[-1][0] - nilai[0][0]).days < 2
    tanggal = lambda w: f"pukul {w:%H.%M}" if jam else f"{w.day} {BULAN[w.month - 1]}"  # noqa: E731
    akhir, awal = nilai[-1], nilai[0]
    hasil = [f"{nama} terakhir, {tanggal(akhir[0])}, {tulis(akhir[1], satuan)}."]
    if len(nilai) > 1:
        sebelum = nilai[-2]
        hasil.append(f"{nama} sebelumnya, {tanggal(sebelum[0])}, {tulis(sebelum[1], satuan)}{ubah(sebelum[1], akhir[1])}.")
    if len(nilai) > 6:
        besar, kecil = max(nilai, key=lambda x: x[1]), min(nilai, key=lambda x: x[1])
        rata = sum(n for _, n in nilai) / len(nilai)
        hasil += [f"{nama} paling tinggi {tulis(besar[1], satuan)} pada {tanggal(besar[0])}, "
                  f"paling rendah {tulis(kecil[1], satuan)} pada {tanggal(kecil[0])}.",
                  f"rata-rata {nama} {tulis(rata, satuan)} selama {len(nilai)} {'menit' if jam else 'hari'}."]
        if "simpanan" in nama:
            hasil.append(f"sejak {tanggal(awal[0])} {nama} {'naik' if akhir[1] >= awal[1] else 'turun'} {tulis(abs(akhir[1] - awal[1]), satuan)}.")
    return hasil


def kelompok(nama: str, nilai: list, satuan: str) -> list[str]:
    nilai = sorted(nilai, key=lambda x: -x[1])
    total = sum(n for _, n in nilai)
    if len(nilai) == 1:
        siapa, n = nilai[0]
        return [f"{nama}{f' {siapa}' if siapa else ''} {tulis(n, satuan)}."]
    hasil = [f"{nama} terbesar: " + "; ".join(f"{s} {tulis(n, satuan)}" for s, n in nilai[:5]) + "."]
    if total > 0:
        hasil.append(f"{nama} {nilai[0][0]} itu {round(nilai[0][1] / total * 100)}% dari jumlah semuanya, {tulis(total, satuan)}.")
    if len(nilai) > 5:
        hasil.append(f"{nama} terkecil: {nilai[-1][0]}, {tulis(nilai[-1][1], satuan)}.")
    return hasil


def ubah(lama: float, baru: float) -> str:
    if not lama:
        return ""
    persen = (baru - lama) / abs(lama) * 100
    return ", jadi hampir tidak berubah" if abs(persen) < 0.5 else f", jadi {'naik' if persen > 0 else 'turun'} {round(abs(persen))}%"


def _nilai(teks: str) -> set[str]:
    return {a.rstrip(".,").replace(".", "").replace(",0", "") for a in ANGKA.findall(teks)}


def angka_asing(tulisan: str, sumber: list[str]) -> list[str]:
    """Angka di tulisan yang tidak ada di fakta maupun di pertanyaannya."""
    dikenal = _nilai(" ".join(sumber))
    return sorted(a for a in _nilai(tulisan) if a not in dikenal)

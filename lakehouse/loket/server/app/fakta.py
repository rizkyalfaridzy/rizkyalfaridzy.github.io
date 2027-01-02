"""
Mengubah data grafik menjadi kalimat fakta, dan memastikan asisten tidak menyebut angka lain.

author: Rizky Alfaridzy
"""

import re
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
NAMA = {"masuk": "uang masuk", "keluar": "uang keluar", "saldo": "simpanan", "jumlah_transaksi": "banyaknya transaksi",
        "jumlah_nasabah": "banyaknya nasabah", "nyata": "yang terjadi", "tebakan": "perkiraan", "ramalan": "perkiraan",
        "disiapkan": "yang perlu disiapkan", "rupiah": "nominal", "model": "modelnya", "biasa": "cara biasa",
        "paling_panjang": "antrean paling panjang", "rata_orang": "rata-rata antrean"}
SINGKATAN = {"atm": "ATM", "qris": "QRIS"}
# yang dijumlahkan sepanjang hari, jadi angka hari ini belum bisa dibandingkan dengan kemarin
SEPANJANG_HARI = {"uang masuk", "uang keluar", "banyaknya transaksi"}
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
    if satuan in ("miliar", "juta"):
        return f"Rp{titik(nilai, 1)} {satuan}"
    if satuan == "ton":
        return f"{titik(nilai, 0 if abs(nilai) >= 100 else 1)} ton"
    if satuan == "persen":
        return f"{titik(nilai, 1)}%"
    if satuan == "orang":
        return f"{titik(nilai, 0 if float(nilai).is_integer() else 1)} orang"
    return titik(nilai, 0 if float(nilai).is_integer() else 1)


def satuan_dari(judul: str, kolom: str) -> str:
    """Nama kolomnya didahulukan, karena satu grafik bisa memuat beberapa satuan."""
    for teks in (kolom.lower().replace("_", " "), judul.lower()):
        for s in ("miliar", "juta", "ton", "persen", "rupiah", "orang"):
            if re.search(rf"\b{s}\b", teks):
                return s
        if "jumlah" in teks:
            return ""
    return "rupiah" if "saldo" in kolom else ""


def waktu(nilai, kolom: str = "") -> datetime | None:
    if isinstance(nilai, int | float) and kolom in ("tanggal", "jam", "bulan", "waktu"):
        return datetime.fromtimestamp(nilai / 1000, UTC).replace(tzinfo=None)
    if isinstance(nilai, str) and len(nilai) >= 10:
        try:
            return datetime.fromisoformat(nilai.replace("Z", "")[:26])
        except ValueError:
            return None
    return None


def nama_ukuran(kolom: str) -> str:
    return NAMA.get(re.sub(r"_(juta|miliar|rupiah|ton|persen)$", "", kolom), kolom.replace("_", " "))


def sebut(w: datetime, tiap: str) -> str:
    """Tanggal dengan sebutan yang dipakai orang: hari ini, kemarin, atau tanggalnya saja."""
    if tiap == "menit":
        return f"pukul {w:%H.%M}"
    if tiap == "bulan":
        return f"{BULAN[w.month - 1]} {w.year}"
    hari_ini, tanggal = datetime.now(WIB).date(), f"{w.day} {BULAN[w.month - 1]}"
    if w.date() == hari_ini:
        return f"hari ini, {tanggal}"
    return f"kemarin, {tanggal}" if w.date() == hari_ini - timedelta(days=1) else tanggal


def rangkum(judul: str, isi: dict) -> list[str]:
    """Yang paling penting ditaruh paling depan, karena yang belakang bisa terpotong."""
    baris = isi.get("data") or []
    if not baris:
        return [f"{judul}: tidak ada datanya."]
    kolom = list(baris[0])
    if "letak" in kolom:
        semua = "; ".join(b["letak"] for b in baris[:12])
        return [f"{judul}: ada {len(baris)} titik.", f"{judul}: letaknya {semua}."]
    ukuran = [k for k in kolom if all(isinstance(b[k], int | float) or b[k] is None for b in baris)
              and waktu(baris[0][k], k) is None and not k.startswith("tahun")]
    sumbu = [k for k in kolom if k not in ukuran]
    if len(sumbu) > 1:
        fakta = rincian(baris, sumbu, ukuran, judul)
    else:
        per_ukuran = []
        for u in ukuran:
            s = sumbu[0] if sumbu else None
            nilai = [(b[s] if s else None, float(b[u])) for b in baris if b[u] is not None]
            if nilai:
                cara = deret if s and waktu(baris[0][s], s) else kelompok
                per_ukuran.append(cara(nama_ukuran(u), nilai, satuan_dari(judul, u)))
        # diselang-seling, supaya uang masuk tidak menghabiskan tempat uang keluar
        fakta = selang(per_ukuran)
    return [f"{judul}: {f}" for f in fakta]


def selang(daftar: list[list[str]]) -> list[str]:
    return [d[i] for i in range(max(map(len, daftar), default=0)) for d in daftar if i < len(d)]


def deret(nama: str, nilai: list, satuan: str) -> list[str]:
    nilai = sorted((waktu(w, "tanggal"), n) for w, n in nilai)
    rentang = nilai[-1][0] - nilai[0][0]
    tiap = "menit" if rentang < timedelta(days=2) else "bulan" if rentang / max(len(nilai) - 1, 1) > timedelta(days=20) else "hari"
    hari_ini = datetime.now(WIB).date()
    if tiap == "hari" and nama in SEPANJANG_HARI:
        nilai = [x for x in nilai if x[0].date() != hari_ini] or nilai
    sudah = [x for x in nilai if x[0].date() <= hari_ini] or nilai
    akhir, awal = sudah[-1], sudah[0]
    hasil = []
    if nama == "simpanan" and len(sudah) > 6:
        hasil.append(f"sejak {sebut(awal[0], tiap)} sampai {sebut(akhir[0], tiap)}, {nama} {arah(awal[1], akhir[1])} "
                     f"{tulis(abs(akhir[1] - awal[1]), satuan)}, dari {tulis(awal[1], satuan)} jadi {tulis(akhir[1], satuan)}.")
    banding = f", {ubah(sudah[-2][1], akhir[1])} dari {sebut(sudah[-2][0], tiap)}, {tulis(sudah[-2][1], satuan)}" if len(sudah) > 1 else ""
    hasil.append(f"{nama} {sebut(akhir[0], tiap)}, {tulis(akhir[1], satuan)}{banding}.")
    if tiap == "hari" and nama != "simpanan" and len(sudah) >= 14:
        kini, dulu = (sum(n for _, n in x) / 7 for x in (sudah[-7:], sudah[-14:-7]))
        hasil.append(f"rata-rata {nama} tujuh hari terakhir {tulis(kini, satuan)} sehari, "
                     f"{ubah(dulu, kini)} dari tujuh hari sebelumnya, {tulis(dulu, satuan)}.")
    depan = [x for x in nilai if x[0].date() > hari_ini]
    if depan:
        hasil.append(f"{nama} untuk {len(depan)} hari ke depan, rata-rata {tulis(sum(n for _, n in depan) / len(depan), satuan)} sehari.")
    if len(sudah) > 6:
        besar, kecil = max(sudah, key=lambda x: x[1]), min(sudah, key=lambda x: x[1])
        hasil.append(f"{nama} paling tinggi {tulis(besar[1], satuan)} ({sebut(besar[0], tiap)}), "
                     f"paling rendah {tulis(kecil[1], satuan)} ({sebut(kecil[0], tiap)}).")
    return hasil


def kelompok(nama: str, nilai: list, satuan: str) -> list[str]:
    nilai = sorted(((SINGKATAN.get(s, s), n) for s, n in nilai), key=lambda x: -x[1])
    if len(nilai) == 1:
        siapa, n = nilai[0]
        return [f"{nama}{f' {siapa}' if siapa and satuan != 'persen' else ''} {tulis(n, satuan)}."]
    hasil = [f"{nama}, dari yang terbesar: " + "; ".join(f"{s} {tulis(n, satuan)}" for s, n in nilai[:5]) + "."]
    total = sum(n for _, n in nilai)
    if total > 0 and satuan not in ("persen", "orang"):
        hasil.append(f"{nama} {nilai[0][0]} itu {round(nilai[0][1] / total * 100)}% dari jumlah semuanya, {tulis(total, satuan)}.")
    if len(nilai) > 5:
        hasil.append(f"{nama} terkecil: {nilai[-1][0]}, {tulis(nilai[-1][1], satuan)}.")
    return hasil


def rincian(baris: list[dict], sumbu: list[str], ukuran: list[str], judul: str) -> list[str]:
    """Tabel panjang dengan beberapa keterangan, misalnya per tanggal dan per kota."""
    utama = ukuran[0] if ukuran else None
    satuan = satuan_dari(judul, utama) if utama else ""
    if {"selisih_persen", "nyata_ton", "ramalan_ton"} <= set(ukuran):
        return dibanding_perkiraan(baris, sumbu[0])
    hasil = [f"ada {len(baris)} baris."]
    if utama and satuan == "persen":
        urut = sorted((b for b in baris if b[utama] is not None), key=lambda b: b[utama])
        hasil += [f"{nama_ukuran(utama)} paling {kata}: " + "; ".join(f"{b[sumbu[0]]} {tulis(b[utama], satuan)}" for b in potong) + "."
                  for kata, potong in (("rendah", urut[:5]), ("tinggi", urut[::-1][:3]))]
    elif utama:
        hasil.append(f"{nama_ukuran(utama)} seluruhnya {tulis(sum(b[utama] or 0 for b in baris), satuan)}.")
    for s in sumbu:
        jumlah, hari = defaultdict(lambda: [0, 0.0]), {}
        for b in baris:
            w = waktu(b[s], s)
            kunci = sebut(w, "hari") if w else SINGKATAN.get(b[s], b[s])
            hari[kunci] = w
            jumlah[kunci][0] += 1
            jumlah[kunci][1] += (b[utama] or 0) if utama else 0
        if not 1 < len(jumlah) <= 12:
            continue
        if utama and satuan != "persen":
            atas = sorted(jumlah.items(), key=lambda x: hari[x[0]] or -x[1][1])[:7 if any(hari.values()) else 4]
            hasil.append(f"{nama_ukuran(utama)} menurut {s.replace('_', ' ')}: " + "; ".join(f"{k} {tulis(v[1], satuan)}" for k, v in atas) + ".")
        else:
            atas = sorted(jumlah.items(), key=lambda x: -x[1][0])[:4]
            hasil.append(f"paling banyak menurut {s.replace('_', ' ')}: " + "; ".join(f"{k} {v[0]}" for k, v in atas) + ".")
    return hasil


def dibanding_perkiraan(baris: list[dict], siapa: str) -> list[str]:
    """Panen tiap blok. Ditulis kurang atau lebih, karena tanda minus gampang terbaca terbalik."""
    urut = sorted((b for b in baris if b["selisih_persen"] is not None), key=lambda b: b["selisih_persen"])
    kurang, lebih = [b for b in urut if b["selisih_persen"] < 0], [b for b in urut[::-1] if b["selisih_persen"] > 0]

    def urutan(daftar: list[dict], kata: str) -> str:
        return "; ".join(f"{b[siapa]} {kata} {tulis(abs(b['selisih_persen']), 'persen')}" for b in daftar) + "."

    hasil = []
    if kurang:
        b = kurang[0]
        hasil.append(f"{siapa} dengan hasil paling jelek {b[siapa]}, panennya {tulis(b['nyata_ton'], 'ton')}, "
                     f"kurang {tulis(-b['selisih_persen'], 'persen')} dari perkiraan {tulis(b['ramalan_ton'], 'ton')}.")
        hasil.append(f"urutan dari yang paling jelek: {urutan(kurang[:5], 'kurang')}")
    if lebih:
        hasil.append(f"urutan dari yang paling bagus: {urutan(lebih[:3], 'lebih')}")
    hasil.append(f"dari {len(urut)} {siapa}, {len(kurang)} panennya di bawah perkiraan.")
    return hasil


def arah(lama: float, baru: float) -> str:
    return "naik" if baru >= lama else "turun"


def ubah(lama: float, baru: float) -> str:
    persen = (baru - lama) / abs(lama) * 100 if lama else 0
    return "hampir tidak berubah" if abs(persen) < 0.5 else f"{arah(lama, baru)} {round(abs(persen))}%"


def _nilai(teks: str) -> set[str]:
    return {a.rstrip(".,").replace(".", "").replace(",0", "") for a in ANGKA.findall(teks)}


def angka_asing(tulisan: str, sumber: list[str]) -> list[str]:
    """Angka di tulisan yang tidak ada di fakta maupun di pertanyaannya."""
    dikenal = _nilai(" ".join(sumber))
    return sorted(a for a in _nilai(tulisan) if a not in dikenal)

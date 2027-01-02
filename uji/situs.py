"""
Membuka situsnya seperti pengunjung: menitipkan uang, menjalankan percobaan, lalu menyalakan dbt di browser.

author: Rizky Alfaridzy
"""

import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ALAMAT = sys.argv[1] if len(sys.argv) > 1 else "https://rizkyalfaridzy.github.io/"
# chrome, webkit (mesinnya Safari), atau firefox. HP=1 memakai ukuran layar iPhone
PERAMBAN, HP = os.environ.get("PERAMBAN", "chrome"), os.environ.get("HP") == "1"
POTRET = Path("potret")
POTRET.mkdir(exist_ok=True)
gagal = []


def hasil(benar: bool, kalimat: str) -> None:
    print(f"  {'lulus' if benar else 'GAGAL'}  {kalimat}", flush=True)
    if not benar:
        gagal.append(kalimat)


with sync_playwright() as p:
    if PERAMBAN == "chrome":
        b = p.chromium.launch(channel="chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    else:
        b = getattr(p, PERAMBAN).launch()
    h = b.new_page(**(p.devices["iPhone 15"] if HP else {"viewport": {"width": 1440, "height": 900}}))
    salah, diunduh = [], [0]
    h.on("pageerror", lambda e: salah.append(str(e)[:200]))
    h.on("response", lambda r: salah.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    if PERAMBAN == "chrome":
        kabel = h.context.new_cdp_session(h)
        kabel.send("Network.enable")
        kabel.on("Network.loadingFinished", lambda e: diunduh.__setitem__(0, diunduh[0] + e["encodedDataLength"]))

    h.goto(ALAMAT, wait_until="load")
    h.wait_for_function("document.documentElement.classList.contains('hidup')", timeout=60000)
    hasil(True, "adegan danaunya bergerak")
    h.screenshot(path=str(POTRET / "depan.png"))
    h.evaluate("document.querySelector('#titip').scrollIntoView()")
    h.fill("#nama", "Penguji")
    h.click("#form-titip button")
    h.wait_for_selector("#titip-jadi:not([hidden])")
    hasil("Penguji" in h.inner_text("#titip-jadi"), h.inner_text("#titip-bukti"))

    h.evaluate("document.querySelector('#dermaga').scrollIntoView()")
    h.wait_for_selector(".lawan")
    h.evaluate("Cerita.buka(4)")
    h.click(".lawan [data-k=postgres]")
    h.click("#aksi button")
    h.wait_for_selector("#akhir .simpulan")
    kartu = h.inner_text("#kiri").replace("\n", ", ")
    hasil("PostgreSQL" in kartu and "byte" in kartu, kartu)
    h.click("#jejer [data-k=netezza][data-i='1']")
    hasil("92 hari" in h.inner_text("#jejer-isi"), "tabel perbandingannya bisa diklik")

    h.evaluate("document.querySelector('#meja').scrollIntoView()")
    h.wait_for_timeout(3000)
    sebelum, mulai = diunduh[0], time.time()
    h.click("#meja-nyala")
    h.wait_for_selector("#meja-kode, #meja-nyala", timeout=180000)
    menyala = h.query_selector("#meja-kode") is not None
    hasil(menyala, f"dbt di browser menyala dalam {time.time() - mulai:.0f} detik" if menyala else h.inner_text("#meja-isi"))
    if menyala:
        def jalankan() -> str:
            h.click("#meja-jalan")
            h.wait_for_function("!document.querySelector('#meja-jalan').disabled", timeout=120000)
            return h.inner_text("#meja-hasil").split("\n")[0]

        kata = jalankan()
        hasil("Semua tes lulus" in kata, kata)
        h.screenshot(path=str(POTRET / "meja.png"))
        h.click("#meja-rusak")
        kata = jalankan()
        hasil("Ketahuan" in kata, kata)
        h.click("#meja-balik")
        h.click("[data-k=spark]")
        jalankan()
        hasil("Selesai dalam" in h.inner_text("#meja-layar"), "PySpark jalan")
        h.screenshot(path=str(POTRET / "spark.png"))

    h.evaluate("document.querySelector('#kamera').scrollIntoView()")
    h.wait_for_selector("#hilang li", timeout=30000)
    hasil("8 yang hilang" in h.inner_text("#temuan"), h.inner_text("#temuan"))
    h.click("#hilang li:nth-child(3) button")
    h.wait_for_selector("#layar-kebun .periksa:not([hidden])")
    h.wait_for_timeout(2500)
    detik = h.evaluate("document.querySelector('#layar-kebun video').currentTime")
    tertulis = float(h.inner_text("#hilang .terbuka span").split()[-1].replace(",", "."))
    hasil(abs(detik - tertulis) < 0.2, f"barisnya membuka videonya di detik {detik:.1f}")
    for pilihan, harus in (("kebun", "128 pohon"), ("antrean", "sama dengan hitungan")):
        tombol = h.query_selector(f"#pilih-kamera [data-k={pilihan}]")
        if not tombol:
            continue
        if tombol.get_attribute("aria-selected") != "true":
            tombol.click()
        h.wait_for_selector("#ai-jalan", timeout=30000)
        if pilihan == "antrean":
            h.click("#tiap-jam tr:nth-child(4) button")
            h.wait_for_function("document.querySelector('#layar-antrean .papan').innerText.startsWith('jam 11')", timeout=30000)
            hasil(True, h.inner_text("#layar-antrean .papan").replace("\n", ", "))
            sebelum_buka, sesudah_buka = re.findall(r"\d+", h.inner_text("#akibat dd"))[:2]
            hasil(int(sesudah_buka) < int(sebelum_buka), f"teller 3 memendekkan antrean dari {sebelum_buka} jadi {sesudah_buka} orang")
        h.click("#ai-jalan")
        h.wait_for_function("/^Selesai|belum bisa/.test(document.querySelector('#ai-kabar').textContent)", timeout=300000)
        kata = h.inner_text("#ai-kabar")
        hasil(harus in kata, kata)
        h.screenshot(path=str(POTRET / f"{pilihan}.png"))

    print(f"  diunduh halaman ini {sebelum / 1e6:.1f} MB")
    hasil(not salah, "tidak ada galat" if not salah else "; ".join(salah[:6]))
    b.close()
sys.exit(1 if gagal else 0)

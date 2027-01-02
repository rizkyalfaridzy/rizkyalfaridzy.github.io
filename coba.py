import asyncio, json, os, time
os.environ.update(ALAMAT="https://localhost", KEYCLOAK="http://x", MODEL="http://127.0.0.1:18080")
import httpx
from app import asisten as A
from app.fakta import angka_asing, rangkum
G = json.load(open("grafik.json"))
T = ["Kota mana yang simpanannya paling besar?", "Bagaimana uang masuk dan keluar kemarin?", "Simpanan kita naik atau turun sebulan ini?", "Orang lebih banyak menarik uang lewat apa?",
     "Uang masuk seminggu terakhir lebih banyak dari minggu sebelumnya?", "Berapa simpanan di Bandung?", "Kota mana yang nasabahnya paling sedikit?", "Berapa uang tunai yang harus disiapkan besok?",
     "Model uang tunainya seberapa tepat?", "Blok sawit mana yang panennya paling jelek?", "Panen sawit bulan ini naik atau turun?", "Siapa presiden Indonesia?", "Orang setor uang paling banyak lewat mana?", "Kenapa uang keluar kemarin naik?"]
async def utama():
    async with httpx.AsyncClient(base_url=A.MODEL, timeout=240) as k:
        for t in T:
            m = time.time(); d = await A.pilih_grafik(k, t, G); s = time.time() - m
            if not d: print(f"T: {t}\n   tidak ada yang cocok ({s:.1f} dtk)\n", flush=True); continue
            f = A.bagi_rata([rangkum(g["slice_name"], g["isi"]) for g in d])
            j = await A.tulis(k, A.PERINTAH_TULIS, "FAKTA:\n" + "\n".join(f"- {x}" for x in f) + f"\n\nPERTANYAAN: {t}", 260)
            print(f"T: {t}\n   pilih {[g['slice_name'] for g in d]} ({s:.1f} dtk), {len(f)} fakta\nJ: {j}\n   {time.time() - m:.1f} dtk, asing {angka_asing(j, [t, *f])}\n", flush=True)
asyncio.run(utama())

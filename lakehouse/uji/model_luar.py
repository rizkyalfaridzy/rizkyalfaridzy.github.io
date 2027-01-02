"""
Memastikan asisten bisa memakai model di luar, tapi tidak pernah memegang kuncinya
dan tidak punya jalan keluar lain. Model di luarnya diganti tiruan dari model_palsu.py.

author: Rizky Alfaridzy
"""

import os
import subprocess
import sys

from asisten import RUMAH, tanya
from masuk import Tamu, hasil, hitung

PALSU, KUNCI = "rumah-model-palsu", "kunci-untuk-uji"


def jalan(*perintah: str, harus: bool = True, **tambahan) -> str:
    lingkungan = {**os.environ, **tambahan}
    return subprocess.run(perintah, cwd=RUMAH, env=lingkungan, capture_output=True, text=True, check=harus).stdout


def main() -> int:
    jalan("docker", "rm", "--force", PALSU, harus=False)
    jalan("docker", "run", "--detach", "--name", PALSU, "--network", "rumah_pintu", "--network-alias", "model-palsu",
          "--env", f"KUNCI={KUNCI}", "--env", "NAMA=gemini-helium",
          "--volume", f"{RUMAH}/uji/model_palsu.py:/model.py:ro", "python:3.13-alpine", "python", "/model.py")
    alamat = "http://model-palsu:9000/v1beta/openai"
    try:
        jalan("./jalan.sh", "ai", "gemini", GEMINI_API_KEY=KUNCI, MODEL_ALAMAT=alamat)
        sari = Tamu()
        sari.masuk("sari")
        _, model = sari.data("/asisten-api/model")
        hasil(model == {"siap": True, "luar": True, "nama": "Gemini Helium"}, f"asistennya memakai model di luar: {model.get('nama')}")
        j = tanya(sari, "Kota mana yang simpanannya paling besar?")
        hasil("jawab" in j, f"dijawab dalam {j.get('jawab', {}).get('detik')} detik" if "jawab" in j else f"tidak dijawab: {j}")
        isi = jalan("docker", "compose", "exec", "-T", "asisten", "env")
        hasil(KUNCI not in isi, "kuncinya tidak ada di dalam asisten")
        coba = "import socket; socket.create_connection(('generativelanguage.googleapis.com', 443), 4)"
        keluar = subprocess.run(["docker", "compose", "exec", "-T", "asisten", "python", "-c", coba], cwd=RUMAH, capture_output=True, text=True)
        hasil(keluar.returncode != 0, "asistennya sendiri tidak bisa ke internet")
        jalan("./jalan.sh", "ai", "gemini", GEMINI_API_KEY="salah", MODEL_ALAMAT=alamat)
        j = tanya(sari, "Kota mana yang simpanannya paling besar?")
        hasil("Kuncinya ditolak" in j.get("gagal", {}).get("pesan", ""), f"kalau kuncinya salah, pesannya jelas: {j.get('gagal', {}).get('pesan')}")
    finally:
        jalan("docker", "compose", "--profile", "*", "stop", "model-luar", "asisten", harus=False)
        jalan("docker", "rm", "--force", PALSU, harus=False)
    print(f"\n{hitung['lulus']} lulus, {hitung['gagal']} gagal")
    return 1 if hitung["gagal"] else 0


if __name__ == "__main__":
    sys.exit(main())

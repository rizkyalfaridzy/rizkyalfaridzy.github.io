"""
Mengirim transaksi karangan ke Kafka terus-menerus.
Sesekali mengirim yang rusak dan yang dobel, seperti di dunia nyata.

author: Rizky Alfaridzy
"""

import json
import logging
import os
import random
import signal
import time
from datetime import datetime

from confluent_kafka import Producer

from transaksi import WIB, ramai, transaksi

TOPIK = os.environ.get("TOPIK", "pembayaran")
PER_DETIK = float(os.environ.get("PER_DETIK", "12"))
RUSAK = float(os.environ.get("RUSAK", "0.004"))
DOBEL = float(os.environ.get("DOBEL", "0.003"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("pengirim")
jalan = True


def berhenti(*_):
    global jalan
    jalan = False


def rusakkan(isi: dict, acak: random.Random) -> bytes:
    """Empat kerusakan yang paling sering muncul dari aplikasi pengirim."""
    jenis = acak.randrange(4)
    if jenis == 0:
        isi["nominal"] = -isi["nominal"]
    elif jenis == 1:
        isi["kanal"] = "faks"
    elif jenis == 2:
        isi["waktu"] = "kemarin sore"
    teks = json.dumps(isi, ensure_ascii=False)
    return (teks[: len(teks) // 2] if jenis == 3 else teks).encode()


def main() -> None:
    signal.signal(signal.SIGTERM, berhenti)
    signal.signal(signal.SIGINT, berhenti)
    acak = random.Random()
    pengirim = Producer({
        "bootstrap.servers": os.environ.get("KAFKA", "kafka:9092"),
        "client.id": "pengirim-contoh",
        "enable.idempotence": True,
        "compression.type": "lz4",
        "linger.ms": 50,
    })
    terkirim = 0
    while jalan:
        sekarang = datetime.now(WIB)
        isi = transaksi(sekarang, acak, "simulasi")
        kunci = isi["nasabah"]
        data = rusakkan(isi, acak) if acak.random() < RUSAK else json.dumps(isi, ensure_ascii=False).encode()
        for _ in range(2 if acak.random() < DOBEL else 1):
            pengirim.produce(TOPIK, key=kunci, value=data)
        pengirim.poll(0)
        terkirim += 1
        if terkirim % 1000 == 0:
            log.info("%s transaksi terkirim", f"{terkirim:,}".replace(",", "."))
        time.sleep(acak.expovariate(PER_DETIK * max(0.35, ramai(sekarang))))
    log.info("berhenti, menunggu sisa antrean terkirim")
    pengirim.flush(15)


if __name__ == "__main__":
    main()

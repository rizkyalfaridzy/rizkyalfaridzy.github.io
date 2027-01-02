"""
Mengirim pembayaran dari PostgreSQL ke Kafka.

Pembayaran dicatat dulu di database, baru dikirim. Kalau Kafka sedang mati, pembayarannya
tetap diterima dan dikirim belakangan. Kalau terkirim dua kali, Flink membuang yang kedua.

author: Rizky Alfaridzy
"""

import json
import logging
import threading
from datetime import timedelta, timezone

from confluent_kafka import KafkaException, Producer

from .gudang import postgres
from .setelan import setelan

log = logging.getLogger("antrean")
WIB = timezone(timedelta(hours=7))


class Pengirim(threading.Thread):
    def __init__(self) -> None:
        super().__init__(name="pengirim", daemon=True)
        self.bangun = threading.Event()
        self.selesai = False
        self.kafka = Producer({
            "bootstrap.servers": setelan.kafka,
            "client.id": "loket",
            "enable.idempotence": True,
            "message.timeout.ms": 10_000,
            # waktu Kafka mati, dicoba lagi makin jarang supaya catatannya tidak penuh
            "reconnect.backoff.ms": 500,
            "reconnect.backoff.max.ms": 5_000,
        })

    def run(self) -> None:
        while not self.selesai:
            try:
                terkirim = self.kirim()
            except Exception:
                log.exception("gagal mengirim, dicoba lagi")
                terkirim = 0
            if not terkirim:
                self.bangun.wait(1.0)
                self.bangun.clear()

    def kirim(self) -> int:
        with postgres() as db, db.transaction():
            # dikunci per baris, jadi dua loket yang jalan bersamaan tidak mengirim baris yang sama
            baris = db.execute(
                "SELECT * FROM pembayaran WHERE dikirim IS NULL ORDER BY waktu LIMIT 50 FOR UPDATE SKIP LOCKED"
            ).fetchall()
            if not baris:
                return 0
            hasil: dict[str, tuple[int, int]] = {}

            def catat(galat, pesan, kode):
                if galat is None:
                    hasil[kode] = (pesan.partition(), pesan.offset())

            for b in baris:
                kode = str(b["id"])
                isi = {
                    "id": kode,
                    "waktu": b["waktu"].astimezone(WIB).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                    "nasabah": b["nasabah"],
                    "kota": b["kota"],
                    "kanal": "teller",
                    "arah": b["arah"],
                    "nominal": b["nominal"],
                    "keterangan": b["keterangan"],
                    "asal": "loket",
                }
                self.kafka.produce(
                    setelan.topik, key=b["nasabah"], value=json.dumps(isi, ensure_ascii=False).encode(),
                    on_delivery=lambda g, p, k=kode: catat(g, p, k),
                )
            self.kafka.flush(12)
            for kode, (partisi, urutan) in hasil.items():
                db.execute(
                    "UPDATE pembayaran SET dikirim = now(), partisi = %s, urutan = %s WHERE id = %s",
                    (partisi, urutan, kode),
                )
            return len(hasil)

    def hidup(self) -> bool:
        try:
            return bool(self.kafka.list_topics(timeout=3).topics)
        except KafkaException:
            return False


pengirim = Pengirim()

"""
Memindahkan berkas dari NAS (folder masuk/) ke tabel Iceberg.

Berkasnya ditulis ke tabel, tapi belum diumumkan. Setelah jumlah baris dan totalnya
cocok dengan lembar kontrol, barulah versinya diumumkan dan terlihat orang.
Kalau tidak cocok, versinya dibiarkan tanpa pernah terlihat siapa pun.

author: Rizky Alfaridzy
"""

import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gudang import log, rupiah, spark

MASUK = Path("/nas/masuk")
WIB = timezone(timedelta(hours=7))
JENIS = {
    "nasabah": {
        "tabel": "rumah.perunggu.nasabah",
        "susunan": "nomor string, nama string, kota string, dibuka date, saldo_awal bigint",
        "kolom": ["nomor", "nama", "kota", "dibuka", "saldo_awal", "berkas"],
        "total": "saldo_awal",
    },
    "transaksi": {
        "tabel": "rumah.perunggu.pembayaran",
        "susunan": "id string, waktu string, nasabah string, kota string, kanal string, arah string, "
                   "nominal bigint, keterangan string, asal string",
        "kolom": ["id", "waktu", "nasabah", "kota", "kanal", "arah", "nominal", "keterangan", "asal",
                  "partisi", "urutan", "diterima"],
        "total": "nominal",
    },
}


def berkas_baru(sesi, jenis: str) -> list[Path]:
    """Yang sudah pernah selesai tidak diimpor lagi, walaupun DAG-nya diulang."""
    sudah = {
        b.berkas for b in sesi.sql(
            "SELECT berkas FROM rumah.perunggu.berkas_masuk WHERE hasil = 'masuk'"
        ).collect()
    }
    return [b for b in sorted((MASUK / jenis).glob("*.csv.gz")) if b.name not in sudah]


def baca(sesi, jenis: str, berkas: list[Path]):
    from pyspark.sql import functions as F

    aturan = JENIS[jenis]
    data = (
        sesi.read.schema(aturan["susunan"]).option("header", True)
        .csv([f"file://{b}" for b in berkas])
        .withColumn("berkas", F.element_at(F.split(F.input_file_name(), "/"), -1))
    )
    if jenis == "transaksi":
        data = (
            data.withColumn("waktu", F.to_timestamp("waktu"))
            .withColumn("partisi", F.lit(None).cast("int"))
            .withColumn("urutan", F.lit(None).cast("bigint"))
            .withColumn("diterima", F.lit(datetime.now(WIB)))
        )
    return data


def periksa(data, kolom_total: str, berkas: list[Path]) -> tuple[dict, list[str]]:
    """Jumlah baris dan total rupiah tiap berkas dicocokkan dengan lembar kontrolnya."""
    from pyspark.sql import functions as F

    nyata = {
        b["berkas"]: (b["baris"], int(b["total"] or 0))
        for b in data.groupBy("berkas").agg(F.count("*").alias("baris"), F.sum(kolom_total).alias("total")).collect()
    }
    salah = []
    for b in berkas:
        kontrol = json.loads(b.with_name(b.name + ".kontrol.json").read_text())
        if nyata.get(b.name) != (kontrol["baris"], kontrol["total"]):
            salah.append(f"{b.name}: kontrol {kontrol['baris']} baris, {rupiah(kontrol['total'])}; isinya {nyata.get(b.name)}")
    return nyata, salah


def impor(sesi, jenis: str) -> int:
    aturan = JENIS[jenis]
    berkas = berkas_baru(sesi, jenis)
    if not berkas:
        log.info("%s: tidak ada berkas baru", jenis)
        return 0

    data = baca(sesi, jenis, berkas)
    nyata, salah = periksa(data, aturan["total"], berkas)
    if salah:
        log.error("berkas tidak cocok dengan lembar kontrolnya, tidak ada yang dimasukkan:\n%s", "\n".join(salah))
        return 1

    tabel = aturan["tabel"]
    if jenis == "nasabah":
        # daftar nasabah selalu kiriman lengkap, jadi yang lama diganti seluruhnya dalam satu langkah
        data.select(*aturan["kolom"]).writeTo(tabel).overwrite(lit_benar())
    else:
        tanda = f"impor-{uuid.uuid4().hex[:12]}"
        sesi.conf.set("spark.wap.id", tanda)
        data.select(*aturan["kolom"]).sortWithinPartitions("waktu").writeTo(tabel).append()
        sesi.conf.unset("spark.wap.id")

        versi = sesi.sql(
            f"SELECT snapshot_id, CAST(summary['added-records'] AS bigint) AS baris "
            f"FROM {tabel}.snapshots WHERE summary['wap.id'] = '{tanda}'"
        ).first()
        harusnya = sum(n for n, _ in nyata.values())
        if versi is None or versi.baris != harusnya:
            log.error("versi %s berisi %s baris, harusnya %s. Tidak diumumkan.", versi and versi.snapshot_id,
                      versi and versi.baris, harusnya)
            return 1
        sesi.sql(f"CALL rumah.system.publish_changes('perunggu.pembayaran', '{tanda}')").collect()
        log.info("versi %s diperiksa lalu diumumkan", versi.snapshot_id)

    catatan = [(b, jenis, n, t, "masuk", datetime.now(WIB)) for b, (n, t) in nyata.items()]
    sesi.createDataFrame(
        catatan, "berkas string, jenis string, baris bigint, total bigint, hasil string, selesai timestamp"
    ).writeTo("rumah.perunggu.berkas_masuk").append()
    log.info("%s: %s berkas, %s baris", jenis, len(berkas), sum(n for n, _ in nyata.values()))
    return 0


def lit_benar():
    from pyspark.sql import functions as F

    return F.lit(True)


def main() -> int:
    sesi = spark("impor_nas")
    return max(impor(sesi, jenis) for jenis in JENIS)


if __name__ == "__main__":
    sys.exit(main())

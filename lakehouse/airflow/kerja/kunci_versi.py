"""
Mencatat versi tabel yang dipakai tutup buku kali ini.
Transaksi terus berdatangan selama rumusnya dihitung. Dengan versinya dikunci,
semua rumus membaca isi yang sama persis.

author: Rizky Alfaridzy
"""

import json
import sys

from gudang import trino

# kode keluar yang dipahami BashOperator sebagai "lewati"
DILEWATI = 99


def main() -> int:
    baca = trino().cursor()
    versi = {}
    for tabel in ("pembayaran", "nasabah"):
        baca.execute(
            f'SELECT snapshot_id FROM rumah.perunggu."{tabel}$snapshots" '
            f'WHERE snapshot_id = (SELECT snapshot_id FROM rumah.perunggu."{tabel}$refs" WHERE name = \'main\')'
        )
        isi = baca.fetchone()
        if isi is None:
            # waktu baru dinyalakan, datanya belum sampai. Airflow mencatatnya sebagai dilewati, bukan gagal
            print(f"{tabel} masih kosong, tutup buku kali ini dilewati")
            return DILEWATI
        versi[tabel] = str(isi[0])
    print(json.dumps(versi))
    return 0


if __name__ == "__main__":
    sys.exit(main())

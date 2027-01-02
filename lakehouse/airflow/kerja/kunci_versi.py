"""
Mencatat versi tabel yang dipakai tutup buku kali ini.
Transaksi terus berdatangan selama rumusnya dihitung. Dengan versinya dikunci,
semua rumus membaca isi yang sama persis.

author: Rizky Alfaridzy
"""

import json
import sys

from gudang import trino


def main() -> int:
    baca = trino().cursor()
    versi = {}
    for tabel in ("pembayaran", "nasabah"):
        baca.execute(
            f'SELECT snapshot_id FROM rumah.perunggu."{tabel}$snapshots" '
            f'WHERE snapshot_id = (SELECT snapshot_id FROM rumah.perunggu."{tabel}$refs" WHERE name = \'main\')'
        )
        versi[tabel] = str(baca.fetchone()[0])
    print(json.dumps(versi))
    return 0


if __name__ == "__main__":
    sys.exit(main())

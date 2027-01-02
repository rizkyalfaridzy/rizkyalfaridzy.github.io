#!/bin/bash
# Membungkus cadangan terakhir jadi satu berkas terkunci.
# Server cuma punya gemboknya. Anak kuncinya dipegang orang, jadi yang membobol server
# tetap tidak bisa membuka salinan ini.
#
# author: Rizky Alfaridzy
set -euo pipefail

NAS=${NAS:-/nas}
OFFLINE=${OFFLINE:-$NAS/cadangan/offline}
GEMBOK=${GEMBOK_CADANGAN:?gembok cadangan belum dibuat}
TERAKHIR=$(find "$NAS/cadangan" -maxdepth 1 -type d -name '20??-??-??' | sort | tail -1)
[ -n "$TERAKHIR" ] || { echo "belum ada cadangan"; exit 1; }
HASIL=$OFFLINE/rumah-$(basename "$TERAKHIR").tar.age

mkdir -p "$OFFLINE"
# tidak dipadatkan lagi, karena Parquet dan pg_dump di dalamnya sudah padat
tar --create --directory "$NAS/cadangan" "$(basename "$TERAKHIR")" \
  | age --recipient "$GEMBOK" --output "$HASIL.sementara"
mv "$HASIL.sementara" "$HASIL"
(cd "$OFFLINE" && sha256sum "$(basename "$HASIL")" > "$(basename "$HASIL").sha256")
echo "$(basename "$HASIL"): $(du -h "$HASIL" | cut -f1), siap dipindah ke cakram yang dicabut"

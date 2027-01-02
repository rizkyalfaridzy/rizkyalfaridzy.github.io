#!/bin/bash
# Cadangan yang tidak pernah dicoba sama dengan tidak punya cadangan.
# Skrip ini memulihkan katalog ke database kosong, mencocokkan jumlah tabelnya,
# lalu memastikan tiap berkas yang disebut katalog ada di salinan lakehouse-nya.
#
# author: Rizky Alfaridzy
set -euo pipefail

export PGHOST=${PGHOST:-postgres} PGUSER=${PGUSER:-postgres} PGPASSWORD=${PGPASSWORD_SEMUA:?}
NAS=${NAS:-/nas}
TERAKHIR=$(find "$NAS/cadangan" -maxdepth 1 -type d -name '20??-??-??' | sort | tail -1)
[ -n "$TERAKHIR" ] || { echo "belum ada cadangan"; exit 1; }
MULAI=$(date +%s)

(cd "$TERAKHIR" && sha256sum --check --quiet SIDIK-JARI)
echo "sidik jari cocok: $TERAKHIR"

bersihkan() { psql -q -d postgres -c 'DROP DATABASE IF EXISTS uji_pulih WITH (FORCE)'; }
trap bersihkan EXIT
bersihkan
psql -q -d postgres -c 'CREATE DATABASE uji_pulih'
pg_restore --no-owner --no-privileges --exit-on-error --dbname uji_pulih "$TERAKHIR/katalog.dump"

harusnya=$(cat "$TERAKHIR/jumlah-tabel.txt")
nyatanya=$(psql -d uji_pulih -Atc 'SELECT count(*) FROM iceberg_tables')
[ "$harusnya" = "$nyatanya" ] || { echo "jumlah tabel beda: harusnya $harusnya, pulih $nyatanya"; exit 1; }

hilang=0
while read -r lokasi; do
  salinan=$TERAKHIR/lakehouse/${lokasi#*/lakehouse/}
  [ -f "$salinan" ] || { echo "berkas tidak ada: $lokasi"; hilang=$((hilang + 1)); }
done < <(psql -d uji_pulih -Atc "SELECT metadata_location FROM iceberg_tables WHERE metadata_location IS NOT NULL")
if [ "$hilang" -gt 0 ]; then
  echo "$hilang tabel tidak bisa dipulihkan dari cadangan ini"
  exit 1
fi
echo "$nyatanya tabel pulih lengkap dalam $(($(date +%s) - MULAI)) detik"

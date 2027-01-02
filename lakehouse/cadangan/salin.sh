#!/bin/bash
# Menyalin semua database dan isi lakehouse ke folder cadangan/ di NAS.
#
# Katalog diambil lebih dulu, baru berkasnya. Berkas Iceberg tidak pernah diubah isinya,
# jadi semua yang disebut katalog pasti ikut tersalin. Salinannya berupa hard link:
# tidak memakan tempat, dan tetap ada walaupun aslinya nanti dibuang waktu dirapikan.
#
# author: Rizky Alfaridzy
set -euo pipefail

export PGHOST=${PGHOST:-postgres} PGUSER=${PGUSER:-postgres} PGPASSWORD=${PGPASSWORD_SEMUA:?}
NAS=${NAS:-/nas}
SIMPAN_HARI=${SIMPAN_HARI:-14}
TUJUAN=$NAS/cadangan/$(date +%Y-%m-%d)
SEMENTARA=$TUJUAN.sementara

rm -rf "$SEMENTARA"
mkdir -p "$SEMENTARA"
for db in katalog loket airflow superset keycloak mlflow; do
  pg_dump --format=custom --compress=6 --file="$SEMENTARA/$db.dump" "$db"
  echo "$db: $(stat -c %s "$SEMENTARA/$db.dump") byte"
done
cp --archive --link "$NAS/lakehouse" "$SEMENTARA/lakehouse"

psql -d katalog -Atc 'SELECT count(*) FROM iceberg_tables' > "$SEMENTARA/jumlah-tabel.txt"
(cd "$SEMENTARA" && sha256sum -- *.dump jumlah-tabel.txt > SIDIK-JARI)

rm -rf "$TUJUAN"
mv "$SEMENTARA" "$TUJUAN"
find "$NAS/cadangan" -maxdepth 1 -type d -name '20??-??-??' -mtime "+$SIMPAN_HARI" -exec rm -rf {} +
echo "tersimpan di $TUJUAN"

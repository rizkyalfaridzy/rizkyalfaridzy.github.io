#!/bin/sh
# Mengambil berkas dari Maven Central, atau dari cerminnya kalau sedang menolak.
# Sidik jarinya selalu dicocokkan, jadi berkas yang rusak atau tertukar tidak pernah terpasang.
#
# author: Rizky Alfaridzy
set -eu
tujuan=$1
shift
mkdir -p "$tujuan"
while [ $# -gt 0 ]; do
  sidik=$1 alamat=$2
  shift 2
  berkas=$tujuan/${alamat##*/}
  for pusat in https://repo1.maven.org/maven2 https://maven-central.storage-download.googleapis.com/maven2 https://repo.maven.apache.org/maven2; do
    if wget -q -T 60 -O "$berkas" "$pusat/$alamat" && echo "$sidik  $berkas" | sha256sum -c -s; then
      break
    fi
    echo "tidak cocok dari $pusat" >&2
    rm -f "$berkas"
  done
  [ -f "$berkas" ] || exit 1
done

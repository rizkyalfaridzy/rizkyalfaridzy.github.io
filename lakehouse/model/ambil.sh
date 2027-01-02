#!/bin/sh
# Mengambil Gemma 4 E4B (Google, lisensi Apache 2.0) yang sudah diperkecil ke 4 bit.
# Kalau terputus di tengah jalan, dilanjutkan, tidak diulang dari awal.
#
# author: Rizky Alfaridzy
set -eu
NAMA=gemma-4-E4B-it-Q4_0.gguf
ASAL=https://huggingface.co/ggml-org/gemma-4-E4B-it-GGUF/resolve/main/$NAMA

[ -f "/model/$NAMA" ] && { echo "modelnya sudah ada"; exit 0; }
curl --fail --location --retry 5 --retry-delay 5 --continue-at - --silent --show-error --output "/model/$NAMA.sebagian" "$ASAL"
# berkas GGUF selalu dimulai dengan empat huruf ini
[ "$(head -c 4 "/model/$NAMA.sebagian")" = GGUF ] || { echo "berkasnya rusak"; rm -f "/model/$NAMA.sebagian"; exit 1; }
mv "/model/$NAMA.sebagian" "/model/$NAMA"
echo "model siap, $(du -h "/model/$NAMA" | cut -f1)"

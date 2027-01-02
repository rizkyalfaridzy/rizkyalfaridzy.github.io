#!/bin/bash
# Menjalankan semua perbandingan dari awal, lalu membuat ulang halamannya.
# Butuh Docker, Python 3.12 ke atas, dan Java 17 atau 21.
#
# author: Rizky Alfaridzy
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

export KERJA="$PWD/kerja"
mkdir -p "$KERJA"
trap 'docker compose down --volumes' EXIT
docker compose up --detach --wait --quiet-pull
[ -d .lingkungan ] || python3 -m venv .lingkungan
.lingkungan/bin/pip install --quiet --requirement butuh.txt
.lingkungan/bin/python uji.py
.lingkungan/bin/python halaman.py

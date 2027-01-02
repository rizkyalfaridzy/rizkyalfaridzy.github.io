#!/bin/bash
# Mengirim pekerjaan Flink.
# Kalau sudah jalan, tidak dikirim dua kali. Kalau pernah jalan, dilanjutkan dari
# checkpoint terakhir, jadi tidak ada transaksi yang hilang atau tercatat dua kali.
#
# author: Rizky Alfaridzy
set -euo pipefail

API=http://${JOB_MANAGER_RPC_ADDRESS:-flink-jobmanager}:8081

until [ "$(curl -sf "$API/overview" | grep -o '"taskmanagers":[0-9]*' | cut -d: -f2)" != "0" ] 2>/dev/null; do
  sleep 2
done

if curl -sf "$API/jobs/overview" | grep -qE '"state":"(CREATED|INITIALIZING|RUNNING|RESTARTING)"'; then
  echo "pekerjaannya sudah jalan"
  exit 0
fi

# checkpoint yang utuh selalu punya berkas _metadata
terakhir=$(find /checkpoint -path '*/chk-*/_metadata' -printf '%T@ %h\n' 2>/dev/null | sort -rn | head -1 | cut -d' ' -f2- || true)

perintah=$(mktemp)
if [ -n "$terakhir" ]; then
  echo "melanjutkan dari $terakhir"
  echo "SET 'execution.state-recovery.path' = 'file://$terakhir';" > "$perintah"
fi
cat /kerja/pembayaran.sql >> "$perintah"

keluaran=$(/opt/flink/bin/sql-client.sh -f "$perintah" 2>&1) || true
echo "$keluaran" | grep -vE '^\s*$' | tail -60
echo "$keluaran" | grep -q 'Job ID:'

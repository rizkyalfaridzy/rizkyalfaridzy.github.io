#!/bin/bash
# Mematikan alatnya satu per satu, lalu memastikan tidak ada uang yang hilang atau dobel.
#
# author: Rizky Alfaridzy
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit

lulus=0
gagal=0
hasil() {
  if [ "$1" = 0 ]; then
    lulus=$((lulus + 1)); printf '  \033[32mlulus\033[0m  %s\n' "$2"
  else
    gagal=$((gagal + 1)); printf '  \033[31mgagal\033[0m  %s\n' "$2"
  fi
}
trino() { ./jalan.sh tanya "$1" | tr -d '"'; }
baru() { trino "SELECT count(*) FROM rumah.perunggu.pembayaran WHERE asal <> 'riwayat'"; }
dobel() { trino "SELECT count(*) - count(DISTINCT id) FROM rumah.perunggu.pembayaran"; }
tunggu_lebih() { # angka lama, maksimal detik
  local i
  for i in $(seq 1 $(($2 / 3))); do
    [ "$(baru)" -gt "$1" ] 2>/dev/null && { echo $((i * 3)); return 0; }
    sleep 3
  done
  return 1
}

echo "Satu pekerja Flink dimatikan paksa"
korban=$(docker compose ps -q flink-taskmanager | head -1)
docker kill "$korban" >/dev/null
sleep 3
sebelum=$(baru)
lama=$(tunggu_lebih "$((sebelum + 50))" 120)
hasil $? "jalan lagi dari checkpoint terakhir dalam ${lama:-?} detik"
[ "$(dobel)" = 0 ]
hasil $? "tidak ada transaksi yang tercatat dua kali"
docker start "$korban" >/dev/null

echo "Kafka dimatikan, lalu dinyalakan lagi"
docker compose stop kafka >/dev/null 2>&1
id=$(docker compose exec -T postgres psql -U postgres loket -Atqc "
  INSERT INTO pembayaran (id, waktu, nasabah, kota, arah, nominal, keterangan, petugas)
  VALUES (gen_random_uuid(), now(), '1000200', 'Bandung', 'masuk', 77000, 'Waktu Kafka mati', 'uji') RETURNING id")
sleep 4
[ "$(docker compose exec -T postgres psql -U postgres loket -Atqc "SELECT dikirim IS NULL FROM pembayaran WHERE id = '$id'")" = t ]
hasil $? "setoran waktu Kafka mati tetap dicatat dan menunggu"
docker compose start kafka >/dev/null 2>&1
ketemu=1
for i in $(seq 1 60); do
  [ "$(trino "SELECT count(*) FROM rumah.perunggu.pembayaran WHERE id = '$id'")" = 1 ] && { ketemu=0; break; }
  sleep 3
done
hasil $ketemu "begitu Kafka hidup, setorannya menyusul sampai ke Iceberg dalam $((i * 3)) detik"

echo "Semuanya dimatikan, lalu dinyalakan lagi"
sebelum=$(baru)
docker compose stop flink-taskmanager flink-jobmanager >/dev/null 2>&1
docker compose up --detach --no-build flink-jobmanager flink-taskmanager flink-kirim >/dev/null 2>&1
for i in $(seq 1 40); do
  [ "$(docker inspect --format '{{.State.Status}}' "$(docker compose ps --all --quiet flink-kirim)")" = exited ] && break
  sleep 2
done
[[ "$(docker compose logs --no-log-prefix --tail 70 flink-kirim 2>&1)" == *"melanjutkan dari /checkpoint"* ]]
hasil $? "pekerjaan Flink dilanjutkan dari checkpoint, bukan dari awal antrean"
lama=$(tunggu_lebih "$((sebelum + 50))" 150)
hasil $? "transaksi masuk lagi dalam ${lama:-?} detik"
[ "$(dobel)" = 0 ]
hasil $? "tetap tidak ada yang dobel"

echo "Cadangan dan pemulihan"
docker compose exec -T airflow-jadwal /opt/airflow/cadangan/salin.sh | tail -2
hasil "${PIPESTATUS[0]}" "database dan lakehouse disalin ke NAS"
docker compose exec -T airflow-jadwal /opt/airflow/cadangan/uji_pulih.sh
hasil $? "cadangannya dipulihkan ke database kosong dan isinya cocok"
docker compose exec -T airflow-jadwal /opt/airflow/cadangan/kunci_offline.sh
hasil $? "salinan offline dikunci"
kunci=$(docker run --rm -v "$PWD/nas:/nas:ro" -v "$PWD/rahasia:/rahasia:ro" alpine:3.23 sh -c '
  apk add -q --no-cache age >/dev/null 2>&1
  age --decrypt --identity /rahasia/kunci-cadangan.txt "$(ls -t /nas/cadangan/offline/*.age | head -1)" | tar t | grep -c metadata.json')
[ "${kunci:-0}" -gt 0 ]
hasil $? "salinan offline bisa dibuka dengan kunci yang dipegang orang ($kunci catatan tabel di dalamnya)"

echo
echo "$lulus lulus, $gagal gagal"
[ "$gagal" = 0 ]

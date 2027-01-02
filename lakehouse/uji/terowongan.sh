#!/bin/bash
# Dari luar, Trino tidak bisa dijangkau sama sekali. Lewat terowongan WireGuard, bisa.
# Sekalian memeriksa aturan pagar di server tanpa memasangnya.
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
laptop() { docker compose --profile terowongan exec -T laptop-admin "$@"; }
trino=$(docker inspect --format '{{(index .NetworkSettings.Networks "rumah_aplikasi").IPAddress}}' "$(docker compose ps -q trino)")
airflow=$(docker inspect --format '{{(index .NetworkSettings.Networks "rumah_aplikasi").IPAddress}}' "$(docker compose ps -q airflow-api)")

for _ in $(seq 1 30); do laptop wg show wg0 latest-handshakes 2>/dev/null | grep -qE '[1-9][0-9]{6,}$' && break; sleep 1; done
laptop wg show wg0 latest-handshakes 2>/dev/null | grep -qE '[1-9][0-9]{6,}$'
hasil $? "laptop admin bersalaman dengan pintu WireGuard"

! docker run --rm --network rumah_pintu --entrypoint curl rumah/wireguard -s --max-time 4 -o /dev/null "http://$trino:8080/v1/info"
hasil $? "orang lain di halaman depan tidak bisa menjangkau Trino"

laptop curl -s --max-time 8 "http://$trino:8080/v1/info" | grep -q nodeVersion
hasil $? "admin bisa, lewat terowongan"

! laptop curl -s --max-time 4 -o /dev/null "http://$airflow:8080/"
hasil $? "admin pun cuma bisa ke alamat yang disebut, yang lain tetap tertutup"

docker run --rm --cap-add NET_ADMIN --entrypoint nft -v "$PWD/jaringan:/jaringan:ro" rumah/wireguard --check --file /jaringan/pagar.nft
hasil $? "aturan pagar di server sah"

echo
echo "$lulus lulus, $gagal gagal"
[ "$gagal" = 0 ]

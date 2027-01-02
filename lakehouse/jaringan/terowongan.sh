#!/bin/sh
# Ujung terowongan WireGuard. "pintu" di sisi server, "admin" di laptop admin.
# Admin cuma bisa menjangkau alamat yang disebut di sini, bukan seluruh jaringan.
#
# author: Rizky Alfaridzy
set -eu
umask 077
K=/kunci

# tiap ujung membuat kuncinya sendiri. Yang ditukar cuma kunci publiknya
buat_kunci() {
  [ -f "$K/$1.key" ] || wg genkey > "$K/$1.key"
  wg pubkey < "$K/$1.key" > "$K/$1.pub"
}
tunggu_kunci() { until [ -s "$K/$1.pub" ]; do sleep 1; done; }

# modul kernelnya dipakai kalau ada, kalau tidak pakai versi yang jalan di ruang pengguna
pasang() {
  ip link add wg0 type wireguard 2>/dev/null || wireguard-go wg0
  ip address add "$1" dev wg0
  ip link set wg0 up mtu 1380
}

case "${1:-pintu}" in
  pintu)
    buat_kunci pintu
    tunggu_kunci admin
    pasang 10.77.0.1/24
    wg set wg0 listen-port 51820 private-key "$K/pintu.key" peer "$(cat "$K/admin.pub")" allowed-ips 10.77.0.2/32
    # dari terowongan cuma boleh ke Trino dan halaman admin Keycloak
    trino=$(getent hosts trino | cut -d' ' -f1)
    keycloak=$(getent hosts keycloak | cut -d' ' -f1)
    nft -f - <<N
table inet terowongan {
  chain lewat {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "wg0" ip daddr $trino tcp dport 8080 accept
    iifname "wg0" ip daddr $keycloak tcp dport 8080 accept
  }
  chain samaran {
    type nat hook postrouting priority srcnat;
    ip saddr 10.77.0.0/24 masquerade
  }
}
N
    printf '%s\n%s\n' "$trino" "$keycloak" > "$K/tujuan"
    echo "pintu siap"
    exec sleep infinity
    ;;
  admin)
    buat_kunci admin
    tunggu_kunci pintu
    until [ -s "$K/tujuan" ]; do sleep 1; done
    pasang 10.77.0.2/32
    wg set wg0 private-key "$K/admin.key" peer "$(cat "$K/pintu.pub")" endpoint wireguard:51820 persistent-keepalive 25 \
      allowed-ips "10.77.0.1/32,$(sed 's#$#/32#' "$K/tujuan" | paste -sd, -)"
    ip route add 10.77.0.1/32 dev wg0
    while read -r a; do ip route add "$a/32" dev wg0; done < "$K/tujuan"
    echo "laptop admin tersambung"
    exec sleep infinity
    ;;
esac

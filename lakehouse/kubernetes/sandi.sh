#!/bin/bash
# Kata sandi dan sertifikat untuk satu ruang. Dibuat acak sekali, disimpan di dalam cluster, tidak pernah ada di Git.
#
# author: Rizky Alfaridzy
set -euo pipefail

RUANG=rumah-${1:?uji atau produksi}
NAMA=${2:?nama host}
k() { kubectl --namespace "$RUANG" "$@"; }
acak() { openssl rand -hex "${1:-20}"; }
simpan() { k create secret generic "$1" --from-env-file /dev/stdin; }

k get secret sertifikat >/dev/null 2>&1 && exit 0

KEYCLOAK=$(acak)
LOKET=$(acak)
KLIEN=$(acak)
simpan sandi-database <<S
POSTGRES_PASSWORD=$(acak)
SANDI_KATALOG=$(acak)
SANDI_LOKET=$LOKET
SANDI_AIRFLOW=$(acak)
SANDI_SUPERSET=$(acak)
SANDI_KEYCLOAK=$KEYCLOAK
SANDI_MLFLOW=$(acak)
S
simpan sandi-keycloak <<S
KC_DB_PASSWORD=$KEYCLOAK
KC_BOOTSTRAP_ADMIN_USERNAME=admin
KC_BOOTSTRAP_ADMIN_PASSWORD=$(acak)
SANDI_DEMO=danau-$(acak 2)-$(acak 2)
KLIEN_LOKET=$KLIEN
KLIEN_AIRFLOW=$(acak)
KLIEN_SUPERSET=$(acak)
KLIEN_JENKINS=$(acak)
S
simpan sandi-penjaga <<S
OAUTH2_PROXY_CLIENT_SECRET=$KLIEN
OAUTH2_PROXY_COOKIE_SECRET=$(openssl rand -base64 32 | tr '+/' '-_')
S
simpan sandi-loket <<S
POSTGRES=postgresql://loket:$LOKET@postgres:5432/loket
S

# CA internal untuk ruang ini. Kunci CA-nya tidak disimpan, jadi tidak ada yang bisa memakainya lagi.
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650 \
  -subj "/CN=CA rumah data $1" -keyout "$T/ca.key" -out "$T/ca.crt" 2>/dev/null
openssl req -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -subj "/CN=$NAMA" -keyout "$T/rumah.key" -out "$T/rumah.csr" 2>/dev/null
printf 'subjectAltName=DNS:%s,DNS:localhost\nextendedKeyUsage=serverAuth\n' "$NAMA" > "$T/san"
openssl x509 -req -in "$T/rumah.csr" -CA "$T/ca.crt" -CAkey "$T/ca.key" -days 397 -extfile "$T/san" -out "$T/rumah.crt" 2>/dev/null
k create configmap ca --from-file ca.crt="$T/ca.crt"
k create secret tls sertifikat --cert "$T/rumah.crt" --key "$T/rumah.key"

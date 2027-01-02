#!/bin/bash
# Mengetuk pintunya dari luar seperti orang biasa. Kalau ada yang tidak beres, dikembalikan ke versi sebelumnya.
#
# author: Rizky Alfaridzy
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

TEMPAT=${1:?uji atau produksi}
PINTU=${PINTU:-rumah-control-plane:30443}
k() { kubectl --namespace "rumah-$TEMPAT" "$@"; }
setelan=$(k get deployment nginx --output jsonpath='{.spec.template.spec.containers[0].envFrom[0].configMapRef.name}')
ALAMAT=$(k get configmap "$setelan" --output jsonpath='{.data.ALAMAT}')
CA=$(mktemp)
trap 'rm -f "$CA"' EXIT
k get configmap ca --output jsonpath='{.data.ca\.crt}' > "$CA"
buka() { curl --silent --show-error --max-time 10 --cacert "$CA" --connect-to "::$PINTU" "$@"; }

salah=0
cek() {
  if [ "$1" = "$2" ]; then echo "  baik   $3"; else echo "  SALAH  $3: $1, harusnya $2"; salah=1; fi
}
status() { buka --output /dev/null --write-out '%{http_code}' "$ALAMAT$1" || true; }
pengaman() { buka --head "$ALAMAT/" | grep -ciE '^(strict-transport-security|content-security-policy|x-content-type-options|x-frame-options):' || true; }

cek "$(status /)" 200 'halaman depan terbuka lewat HTTPS dengan sertifikat CA internal'
cek "$(status /sehat/loket)" 200 'loket menjawab dan databasenya tersambung'
cek "$(status /masuk/realms/rumah/.well-known/openid-configuration)" 200 'Keycloak menjawab'
cek "$(status /api/saya)" 401 'yang belum masuk ditolak'
cek "$(pengaman)" 4 'header pengaman lengkap'

if [ "$salah" = 1 ]; then
  for d in keycloak loket nginx; do k rollout undo "deployment/$d"; done
  k rollout status deployment/loket --timeout 120s
  echo 'Dikembalikan ke versi sebelumnya.'
  exit 1
fi

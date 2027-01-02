#!/bin/bash
# Memasang satu versi ke satu ruang, lalu menunggu sampai benar-benar sehat.
# Kalau tidak sehat, dikembalikan ke versi sebelumnya dan jalurnya berhenti.
#
# author: Rizky Alfaridzy
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

TEMPAT=${1:?uji atau produksi}
VERSI=${2:?nomor versi}
PINTU=${PINTU:-rumah-control-plane:30443}
k() { kubectl --namespace "rumah-$TEMPAT" "$@"; }

if [ "$TEMPAT" = produksi ] && [ -n "${ALAMAT_KUBE:-}" ]; then
  sed -i "s#^ALAMAT=.*#ALAMAT=$ALAMAT_KUBE#; s#^HOST_LUAR=.*#HOST_LUAR=${ALAMAT_KUBE#https://}#" produksi/alamat.env
fi
# shellcheck disable=SC1090,SC1091
. "$TEMPAT/alamat.env"
./sandi.sh "$TEMPAT" "${HOST_LUAR%%:*}"

# nomor versinya ditulis di lapisan sementara, berkas aslinya tidak diubah
mkdir -p .pasang
cat > .pasang/kustomization.yaml <<K
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources: [../$TEMPAT]
images:
  - {name: localhost:5001/loket, newTag: "$VERSI"}
  - {name: localhost:5001/nginx, newTag: "$VERSI"}
  - {name: localhost:5001/keycloak, newTag: "$VERSI"}
K

lama=$(k get deployment loket --ignore-not-found --output jsonpath='{.spec.template.spec.containers[0].image}')
batas=$([ -n "$lama" ] && echo 120s || echo 420s)

# selama versinya berganti, pintunya diketuk terus untuk tahu ada yang gagal atau tidak
hitungan=$(mktemp)
if [ -n "$lama" ] && [ "$TEMPAT" = produksi ]; then
  while true; do
    curl --insecure --silent --fail --max-time 3 --output /dev/null "https://$PINTU/sehat/loket" && echo baik || echo gagal
    sleep 0.2
  done >> "$hitungan" &
  pengetuk=$!
  trap 'kill $pengetuk 2>/dev/null || true' EXIT
fi

kubectl kustomize --load-restrictor LoadRestrictionsNone .pasang | k apply --filename - | grep -v unchanged || true

for apa in statefulset/postgres deployment/redis deployment/keycloak deployment/oauth2-proxy deployment/loket deployment/nginx; do
  if k rollout status "$apa" --timeout "$batas"; then continue; fi
  echo
  echo "== $apa versi $VERSI tidak sehat di rumah-$TEMPAT"
  k get pods --selector "app=${apa#*/}"
  k logs --selector "app=${apa#*/}" --tail 12 --prefix || true
  if [ -n "$lama" ]; then
    for d in keycloak loket nginx; do k rollout undo "deployment/$d"; done
    k rollout status deployment/loket --timeout 120s
    echo "== dikembalikan ke ${lama##*:}"
  fi
  exit 1
done

if [ -n "${pengetuk:-}" ]; then
  kill "$pengetuk" 2>/dev/null || true
  echo "Selama versi ${lama##*:} diganti $VERSI, pintunya diketuk $(wc -l < "$hitungan") kali dan $(grep -c gagal "$hitungan" || true) di antaranya gagal."
fi
k get deployments --output custom-columns='APA:.metadata.name,SIAP:.status.readyReplicas,VERSI:.spec.template.spec.containers[0].image'

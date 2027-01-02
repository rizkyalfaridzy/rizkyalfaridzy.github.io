#!/bin/bash
# Membuat cluster Kubernetes kecil di dalam Docker, tempat menyimpan image-nya, dan kunci masuk untuk Jenkins.
# Boleh dijalankan berkali-kali. Yang sudah ada dilewati.
#
# author: Rizky Alfaridzy
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

VERSI_KIND=v0.33.0
VERSI_METRIK=v0.9.0
RAHASIA=$(cd .. && mkdir -p rahasia/kube rahasia/alat && cd rahasia && pwd)
k() { docker exec -i rumah-control-plane kubectl --kubeconfig /etc/kubernetes/admin.conf "$@"; }

kind=$(command -v kind || echo "$RAHASIA/alat/kind")
if [ ! -x "$kind" ]; then
  case "$(uname -m)" in
    x86_64) jenis=amd64 sidik=aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d ;;
    aarch64 | arm64) jenis=arm64 sidik=20022bee6cfcd5086cb7234d218e3454e6090022f2a8f55d1fa7fcf42c3867a2 ;;
    *) echo "belum ada kind untuk $(uname -m)"; exit 1 ;;
  esac
  curl -fsSLo "$kind.baru" "https://github.com/kubernetes-sigs/kind/releases/download/$VERSI_KIND/kind-linux-$jenis"
  echo "$sidik  $kind.baru" | sha256sum --check --quiet
  chmod +x "$kind.baru" && mv "$kind.baru" "$kind"
fi

if [[ " $("$kind" get clusters 2>/dev/null | tr '\n' ' ') " != *" rumah "* ]]; then
  "$kind" create cluster --config klaster.yaml --kubeconfig "$RAHASIA/kube/admin" --wait 120s
fi

# image disimpan di registry kecil di komputer ini, tidak dikirim ke mana-mana
docker inspect rumah-registri >/dev/null 2>&1 \
  || docker run --detach --restart unless-stopped --name rumah-registri --publish 127.0.0.1:5001:5000 registry:3 >/dev/null
docker network connect kind rumah-registri 2>/dev/null || true
docker exec rumah-control-plane mkdir -p /etc/containerd/certs.d/localhost:5001
echo '[host."http://rumah-registri:5000"]' \
  | docker exec -i rumah-control-plane cp /dev/stdin /etc/containerd/certs.d/localhost:5001/hosts.toml

# pengukur beban, supaya jumlah loket bisa bertambah sendiri waktu ramai
if ! k get deployment metrics-server --namespace kube-system >/dev/null 2>&1; then
  curl -fsSL "https://github.com/kubernetes-sigs/metrics-server/releases/download/$VERSI_METRIK/components.yaml" \
    | sed 's/^\( *\)- --metric-resolution=15s/&\n\1- --kubelet-insecure-tls/' | k apply --filename - >/dev/null
fi

k apply --filename - < ruang.yaml
for r in uji produksi; do
  k apply --namespace "rumah-$r" --filename - < aturan_jaringan.yaml
  k apply --namespace "rumah-$r" --filename - < hak_jenkins.yaml
done

# kunci masuk Jenkins berlaku 30 hari dan cuma untuk dua ruang tadi
cat > "$RAHASIA/kube/config" <<K
apiVersion: v1
kind: Config
clusters:
  - name: rumah
    cluster:
      server: https://rumah-control-plane:6443
      certificate-authority-data: $(docker exec rumah-control-plane base64 -w0 /etc/kubernetes/pki/ca.crt)
users:
  - name: jenkins
    user: {token: $(k create token jenkins --namespace bengkel --duration 720h)}
contexts:
  - name: rumah
    context: {cluster: rumah, user: jenkins}
current-context: rumah
K
chmod 700 "$RAHASIA"
chmod 644 "$RAHASIA/kube/config"
echo "Cluster siap. Kubernetes $(k get nodes --output jsonpath='{.items[0].status.nodeInfo.kubeletVersion}')"

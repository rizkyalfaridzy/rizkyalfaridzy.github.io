#!/bin/bash
# Merilis kode yang benar, lalu lima kali dengan kode yang sengaja dibuat salah.
# Tiap kesalahan harus ketahuan di tahap yang memang memeriksanya.
# Terakhir merilis sekali lagi kode yang benar, untuk menghitung ada tidaknya permintaan yang gagal selama pergantian.
#
# author: Rizky Alfaridzy
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit

RENCANA=('tidak ada|' 'rumus saldo salah|Uji data' 'paket Python punya celah|pip-audit' 'kunci rahasia di kode|Trivy'
  'pengaman halaman dicopot|OWASP ZAP' 'aplikasi tidak mau menyala|Pasang di tempat uji' 'tidak ada|')
di_jenkins() { docker compose --profile bengkel exec -T jenkins "$@"; }
k() { docker exec rumah-control-plane kubectl --kubeconfig /etc/kubernetes/admin.conf "$@"; }

LANGSUNG=$(printf '%s,' "${RENCANA[@]%%|*}")
export LANGSUNG=${LANGSUNG%,}
./jalan.sh bengkel

salah=0
for n in $(seq 1 ${#RENCANA[@]}); do
  apa=${RENCANA[n - 1]%%|*}
  harusnya=${RENCANA[n - 1]##*|}
  catatan=/var/jenkins_home/jobs/rilis/builds/$n
  for _ in $(seq 1 180); do
    di_jenkins grep -q '<completed>true' "$catatan/build.xml" 2>/dev/null && break
    sleep 5
  done
  isi=$(di_jenkins cat "$catatan/log" 2>/dev/null | sed 's/\x1b\[8m[^\x1b]*\x1b\[0m//g')
  hasil=$(di_jenkins sed -n 's/.*<result>\(.*\)<\/result>.*/\1/p' "$catatan/build.xml" 2>/dev/null | tail -1)
  # tahap yang gagal itu yang tepat sebelum tahap pertama yang dilewati
  tahap=$(sed -n 's/.*\[Pipeline\] { (\(.*\)).*/\1/p; s/.*Stage "\(.*\)" skipped due.*/lewat/p' <<< "$isi" \
    | awk '/^lewat$/{print lalu; ketemu=1; exit} /Declarative/{next} {lalu=kini; kini=$0} END{if (!ketemu) print kini}')
  if { [ -z "$harusnya" ] && [ "$hasil" = SUCCESS ]; } || { [ "$hasil" = FAILURE ] && [ "$tahap" = "$harusnya" ]; }; then
    printf '  \033[32mlulus\033[0m  %s: %s\n' "$apa" "${harusnya:+berhenti di }${harusnya:-dirilis}"
  else
    printf '  \033[31mgagal\033[0m  %s: %s di tahap %s, harusnya %s\n' "$apa" "${hasil:-belum selesai}" "${tahap:-?}" "${harusnya:-berhasil}"
    salah=1
  fi
  grep -ohE 'Selama versi .*' <<< "$isi" | sed 's/^/         /'
  echo "::group::catatan nomor $n"
  grep -vE '\[Pipeline\]|^ > git|^#[0-9]+ ' <<< "$isi" | tail -130 | cut -c1-240
  echo "::endgroup::"
  [ "$n" = 1 ] && [ "$hasil" != SUCCESS ] && break
done

echo
dipakai=$(k get deployment loket --namespace rumah-produksi --output jsonpath='{.spec.template.spec.containers[0].image} {.status.readyReplicas}')
echo "Yang dipakai di produksi sekarang: $dipakai salinan"
[ "$dipakai" = "localhost:5001/loket:${#RENCANA[@]} 2" ] || salah=1
exit $salah

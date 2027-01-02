#!/bin/bash
# Menjalankan jalur naik dengan kode yang benar, lalu lima kali dengan kode yang sengaja dirusak.
# Tiap kerusakan harus berhenti di tahap yang memang bertugas menangkapnya.
# Terakhir naik sekali lagi dengan kode yang benar, untuk menghitung ada tidaknya permintaan yang gagal selama pergantian.
#
# author: Rizky Alfaridzy
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit

RENCANA=('tidak ada|' 'rumus saldo|Uji data' 'paket bercelah|pip-audit' 'sandi di kode|Trivy' 'pengaman dicopot|OWASP ZAP' 'tidak mau menyala|Pasang uji' 'tidak ada|')
di_jenkins() { docker compose --profile bengkel exec -T jenkins "$@"; }
k() { docker exec rumah-control-plane kubectl --kubeconfig /etc/kubernetes/admin.conf "$@"; }

LANGSUNG=$(printf '%s,' "${RENCANA[@]%%|*}")
export LANGSUNG=${LANGSUNG%,}
./jalan.sh bengkel

salah=0
for n in $(seq 1 ${#RENCANA[@]}); do
  rusak=${RENCANA[n - 1]%%|*}
  harusnya=${RENCANA[n - 1]##*|}
  catatan=/var/jenkins_home/jobs/naik/builds/$n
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
    printf '  \033[32mlulus\033[0m  %s: %s\n' "$rusak" "${harusnya:+berhenti di }${harusnya:-naik sampai produksi}"
  else
    printf '  \033[31mgagal\033[0m  %s: %s di tahap %s, harusnya %s\n' "$rusak" "${hasil:-belum selesai}" "${tahap:-?}" "${harusnya:-berhasil}"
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

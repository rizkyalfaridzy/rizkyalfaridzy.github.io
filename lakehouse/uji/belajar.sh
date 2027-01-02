#!/bin/bash
# Melatih ketiga model, lalu sengaja membuat model yang jelek dan memastikan ia tidak dipasang.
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

./jalan.sh belajar
hasil $? "ketiga model dilatih lewat Airflow"
for apa in tunai janggal sawit; do
  isi=$(trino "SELECT model, round(100 * hasil_model, 1), round(100 * hasil_biasa, 1), (hasil_model < hasil_biasa) = makin_kecil_makin_baik, versi FROM rumah.ramalan.rapor_$apa")
  IFS=$'\t' read -r nama model biasa menang versi <<< "$isi"
  [ "$menang" = true ]
  hasil $? "$nama versi $versi: model ${model}%, cara biasa ${biasa}%"
done
[ "$(trino "SELECT count(*) FROM rumah.ramalan.uang_tunai WHERE depan")" = 70 ]
hasil $? "perkiraan tujuh hari ke depan terisi untuk sepuluh kota"

sebelum=$(trino "SELECT versi FROM rumah.ramalan.rapor_tunai")
./jalan.sh belajar '{"data_diacak": true}' > /dev/null
sesudah=$(trino "SELECT versi FROM rumah.ramalan.rapor_tunai")
[ -n "$sebelum" ] && [ "$sebelum" = "$sesudah" ]
hasil $? "model yang sengaja dibuat jelek tidak dipasang, dashboard tetap memakai versi $sesudah"

echo
echo "$lulus lulus, $gagal gagal"
[ "$gagal" = 0 ]

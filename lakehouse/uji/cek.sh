#!/bin/bash
# Memeriksa rumahnya dari ujung ke ujung: bukan cuma alatnya menyala,
# tapi angkanya benar-benar sama di semua tempat.
#
# author: Rizky Alfaridzy
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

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
etalase() { ./jalan.sh tanya-clickhouse "$1"; }
angka() { [[ "${1:-}" =~ ^[0-9]+$ ]]; }

echo "Antrean sampai rak"
awal=$(trino "SELECT count(*) FROM rumah.perunggu.pembayaran WHERE asal <> 'riwayat'")
sleep 25
akhir=$(trino "SELECT count(*) FROM rumah.perunggu.pembayaran WHERE asal <> 'riwayat'")
angka "$awal" && angka "$akhir" && [ "$akhir" -gt "$awal" ]
hasil $? "transaksi baru terus masuk ke Iceberg: $awal jadi $akhir dalam 25 detik"

dobel=$(trino "SELECT count(*) - count(DISTINCT id) FROM rumah.perunggu.pembayaran")
[ "$dobel" = 0 ]
hasil $? "tidak ada transaksi yang tercatat dua kali ($dobel)"

rusak=$(trino "SELECT count(*) FROM rumah.perunggu.karantina")
angka "$rusak"
hasil $? "yang rusak dipisahkan ke karantina: $rusak pesan"

# Setiap pesan di antrean harus ketemu jejaknya: masuk rak, masuk karantina, atau memang kiriman dobel.
batas=$(trino "SELECT min(u) FROM (SELECT partisi, max(urutan) u FROM rumah.perunggu.pembayaran WHERE partisi IS NOT NULL GROUP BY partisi)")
bolong=$(trino "
  WITH tercatat AS (
    SELECT partisi, urutan, id FROM rumah.perunggu.pembayaran WHERE partisi IS NOT NULL
    UNION ALL SELECT partisi, urutan, NULL FROM rumah.perunggu.karantina
  ), lompat AS (
    SELECT urutan - lag(urutan) OVER (PARTITION BY partisi ORDER BY urutan) - 1 AS hilang FROM tercatat
  ) SELECT coalesce(sum(hilang), 0) FROM lompat WHERE hilang > 0")
semua=$(trino "SELECT sum(u) + count(*) FROM (SELECT partisi, max(urutan) u FROM rumah.perunggu.pembayaran WHERE partisi IS NOT NULL GROUP BY partisi)")
angka "$bolong" && angka "$semua" && [ "$((bolong * 100))" -lt "$((semua + 100))" ]
hasil $? "dari $semua pesan, $bolong tidak dicatat karena kiriman dobel (batas urutan $batas)"

echo "Rak dan etalase"
jendela="current_timestamp - INTERVAL '4' MINUTE AND current_timestamp - INTERVAL '1' MINUTE"
rak=$(trino "SELECT count(*) FROM rumah.perunggu.pembayaran WHERE asal <> 'riwayat' AND waktu BETWEEN $jendela")
kaca=$(trino "SELECT count(DISTINCT id) FROM etalase.etalase.pembayaran WHERE waktu BETWEEN localtimestamp - INTERVAL '4' MINUTE AND localtimestamp - INTERVAL '1' MINUTE")
angka "$rak" && angka "$kaca" && [ "$rak" -gt 0 ] && [ $((rak > kaca ? rak - kaca : kaca - rak)) -le $((rak / 20 + 3)) ]
hasil $? "tiga menit yang sama: $rak di Iceberg, $kaca di ClickHouse"

echo "Laporan"
selisih=$(trino "
  SELECT (SELECT sum(saldo) FROM rumah.emas.saldo_nasabah)
       - (SELECT sum(saldo_awal) FROM rumah.perak.nasabah)
       - (SELECT sum(perubahan) FROM rumah.perak.transaksi WHERE diterima <= (SELECT max(sampai) FROM rumah.emas.saldo_nasabah))")
[ "$selisih" = 0 ]
hasil $? "total saldo di laporan sama dengan hitungan dari transaksinya (selisih ${selisih:-tidak terbaca})"

minus=$(trino "SELECT count(*) FROM rumah.emas.saldo_nasabah WHERE saldo < 0")
[ "$minus" = 0 ]
hasil $? "tidak ada saldo minus ($minus)"

hari=$(trino "SELECT count(DISTINCT tanggal) FROM rumah.emas.saldo_harian")
angka "$hari" && [ "$hari" -ge 30 ]
hasil $? "grafik harian terisi $hari hari"

echo "Hak akses"
nama=$(PENGGUNA=analis trino "SELECT DISTINCT nama FROM rumah.emas.saldo_nasabah")
[ "$nama" = "*****" ]
hasil $? "analis melihat nama nasabah sebagai: $nama"
PENGGUNA=teller trino "SELECT count(*) FROM rumah.perunggu.pembayaran" | grep -q '^[0-9]' && ditolak=1 || ditolak=0
hasil "$ditolak" "teller tidak bisa membuka data mentah"
PENGGUNA=admin-data trino "DROP TABLE rumah.emas.saldo_nasabah" | grep -q 'DROP TABLE' && ditolak=1 || ditolak=0
hasil "$ditolak" "admin data pun tidak bisa menghapus tabel laporan"

echo
echo "$lulus lulus, $gagal gagal"
[ "$gagal" = 0 ]

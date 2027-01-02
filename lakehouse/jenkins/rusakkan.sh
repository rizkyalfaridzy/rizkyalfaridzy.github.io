#!/bin/sh
# Merusak satu hal di salinan kerja Jenkins, supaya kelihatan tahap mana yang menangkapnya.
# Kode aslinya di Git tidak tersentuh.
#
# author: Rizky Alfaridzy
set -eu
case "$1" in
  'tidak ada') ;;
  'rumus saldo')
    # uang keluar ikut ditambahkan, padahal harusnya dikurangi
    sed -i "s/else -p.nominal end as perubahan/else p.nominal end as perubahan/" dbt/models/perak/transaksi.sql
    grep -q "else p.nominal end as perubahan" dbt/models/perak/transaksi.sql
    ;;
  'paket bercelah') echo 'jinja2==3.1.2' >> loket/server/requirements.txt ;;
  'sandi di kode')
    # kuncinya dibuat di tempat, jadi tidak pernah ada di Git
    printf '"""Setelan lama."""\n\nKUNCI = "ghp_%s"\n' "$(head -c 400 /dev/urandom | tr -dc 'A-Za-z0-9' | head -c 36)" > loket/server/app/setelan_lama.py
    ;;
  'pengaman dicopot') printf '# dikosongkan\n' > nginx/pengaman.inc && sed -i '/Content-Security-Policy/d' nginx/rumah.conf.template ;;
  'tidak mau menyala') sed -i 's/^app = FastAPI(title="Loket"/raise RuntimeError("setelan baru belum diisi")\n\n\n&/' loket/server/app/main.py ;;
  *) echo "tidak kenal: $1"; exit 1 ;;
esac
[ "$1" = 'tidak ada' ] || echo "sengaja dirusak: $1"

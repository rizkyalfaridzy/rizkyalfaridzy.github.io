#!/bin/bash
# Satu pintu untuk semua perintah. Jalankan tanpa kata tambahan untuk melihat daftarnya.
#
# author: Rizky Alfaridzy
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

PORT=${PORT:-8443}
dc() { docker compose "$@"; }
kata() { printf '\033[1m%s\033[0m\n' "$*"; }
acak() { openssl rand -hex "${1:-20}"; }

alamat_luar() {
  if [ "${CODESPACES:-}" = true ]; then
    echo "https://${CODESPACE_NAME}-${PORT}.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  else
    echo "https://localhost:${PORT}"
  fi
}

# Semua kata sandi dibuat acak di komputer ini waktu pertama kali. Tidak ada sandi bawaan di Git.
siapkan() {
  mkdir -p nas/masuk nas/lakehouse nas/cadangan rahasia
  if [ ! -f .env ]; then
    local k=rahasia/kunci-cadangan.txt
    if [ ! -f "$k" ]; then
      docker run --rm alpine:3.23 sh -c 'apk add -q --no-cache age >/dev/null 2>&1 && age-keygen 2>/dev/null' > "$k"
      chmod 600 "$k"
    fi
    {
      echo "# dibuat otomatis oleh jalan.sh, jangan disimpan ke Git"
      echo "PORT=$PORT"
      echo "ALAMAT=$(alamat_luar)"
      echo "HOST_LUAR=$(alamat_luar | sed 's#^https://##')"
      # di Codespaces HTTPS-nya sudah dipasang GitHub, di tempat lain dipasang Nginx
      [ "${CODESPACES:-}" = true ] && echo "MODE_TLS=" || echo "MODE_TLS=ssl"
      echo "SANDI_DEMO=$(printf 'danau-%s-%s' "$(acak 2)" "$(acak 2)")"
      for s in POSTGRES KATALOG LOKET AIRFLOW SUPERSET KEYCLOAK MLFLOW CLICKHOUSE CH_SUPERSET CH_TRINO CH_LOKET CH_COBA KEYCLOAK_ADMIN; do
        echo "SANDI_$s=$(acak 16)"
      done
      for s in LOKET AIRFLOW SUPERSET JENKINS; do echo "KLIEN_$s=$(acak 20)"; done
      echo "KUNCI_AIRFLOW=$(acak 32)"
      echo "KUNCI_JWT_AIRFLOW=$(acak 32)"
      echo "KUNCI_SUPERSET=$(acak 32)"
      echo "KUNCI_COOKIE=$(openssl rand -base64 32 | tr '+/' '-_')"
      echo "KUNCI_FERNET=$(openssl rand -base64 32 | tr '+/' '-_')"
      echo "GEMBOK_CADANGAN=$(sed -n 's/^# public key: //p' "$k")"
    } > .env
    chmod 600 .env
    kata "Sandi acak dibuat di .env"
  fi
}

ambil() {
  kata "Mengambil image dan membangun yang perlu ditambah isinya"
  dc pull --quiet --ignore-buildable
  # kalau gagal, diulang sekali lagi dengan catatan lengkap supaya sebabnya kelihatan
  dc build --quiet 2>/dev/null || dc --progress plain build 2>&1 | grep -vE '^#[0-9]+ (sha256|extracting|CACHED|DONE)' | tail -60
  dc build --quiet
}

nyala() {
  siapkan
  kata "Menyalakan rumahnya. Yang pertama kali memakan waktu beberapa menit."
  if ! dc up --detach --quiet-pull --remove-orphans > /tmp/rumah-nyala.log 2>&1; then
    tail -15 /tmp/rumah-nyala.log
    dc ps --all --format 'table {{.Service}}\t{{.Status}}'
    return 1
  fi
  tunggu_isi
  kata "Memasang dashboard"
  tunggu_selesai superset-papan 300
  akun
}

# Mengganti satu baris di .env
atur() {
  sed -i "/^$1=/d" .env
  printf "%s='%s'\n" "$1" "$2" >> .env
}

# Asisten AI. Modelnya bisa dipilih:
#   lokal    Gemma 4 di komputer ini sendiri, diambil sekali, 4,6 GB
#   gemini   Gemini dari Google. Lebih pintar dan tetap gratis, tapi perlu kunci dari aistudio.google.com/apikey
ai() {
  local pakai=${1:-} kunci=${GEMINI_API_KEY:-}
  if [ -z "$pakai" ]; then [ -n "$kunci" ] && pakai=gemini || pakai=lokal; fi
  case "$pakai" in
    lokal)
      kata "Menyalakan Gemma 4 di komputer ini. Yang pertama kali mengambil modelnya dulu, 4,6 GB."
      atur ASISTEN_MODEL http://model:8080
      atur MODEL_LUAR ""
      dc --profile "*" stop model-luar
      dc --profile ai --profile ai-lokal up --detach --quiet-pull model asisten
      tunggu_sehat model 180
      ;;
    gemini)
      if [ -z "$kunci" ]; then
        read -rsp "Tempel kunci dari https://aistudio.google.com/apikey lalu tekan Enter: " kunci
        echo
      fi
      [ -n "$kunci" ] || { echo "Kuncinya kosong."; return 1; }
      kata "Menyambungkan asisten ke Gemini"
      atur ASISTEN_MODEL http://model-luar:8080
      atur MODEL_LUAR gemini-helium
      atur MODEL_KUNCI "$kunci"
      # modelnya tidak perlu lagi memakan memori di sini
      dc --profile "*" stop model
      dc --profile ai --profile ai-luar up --detach --quiet-pull model-luar asisten
      tunggu_sehat model-luar 30
      ;;
    *) echo "Pilihannya: ./jalan.sh ai lokal, atau ./jalan.sh ai gemini"; return 1 ;;
  esac
  tunggu_sehat asisten 90
  # shellcheck disable=SC1091
  . ./.env
  echo "Buka $ALAMAT/#tanya"
}

# Jenkins dan cluster Kubernetes kecil, tempat versi baru diuji sebelum dipakai orang.
bengkel() {
  kata "Menyiapkan cluster Kubernetes kecil"
  ./kubernetes/klaster.sh
  local cabang
  cabang=$(git rev-parse --abbrev-ref HEAD)
  export CABANG=$cabang ALAMAT_KUBE GID_DOCKER
  ALAMAT_KUBE=$(PORT=8445 alamat_luar)
  GID_DOCKER=$(stat -c %g /var/run/docker.sock)
  kata "Menyalakan Jenkins"
  dc --profile bengkel up --detach --quiet-pull jenkins
  # shellcheck disable=SC1091
  . ./.env
  echo "Buka $ALAMAT/jenkins/job/rilis/ sebagai dewi, lalu klik Build with Parameters."
  echo "Hasilnya dipasang di $ALAMAT_KUBE"
}

# Menjalankan satu DAG sekarang juga, lalu menunggu sampai selesai.
lewat_airflow() {
  local jalan isi
  jalan=$1-$(date +%s)
  dc exec -T airflow-api airflow dags unpause --yes "$1" > /dev/null
  dc exec -T airflow-api airflow dags trigger "$1" --run-id "$jalan" ${2:+--conf "$2"} > /dev/null
  for _ in $(seq 1 120); do
    isi=$(dc exec -T airflow-api airflow dags state "$1" "$jalan" 2>/dev/null | tail -1 || true)
    case "$isi" in *success*) return 0 ;; *failed*) break ;; esac
    sleep 5
  done
  echo "Belum berhasil. Lihat DAG $1 di Airflow."
  return 1
}

# Tiga model dilatih lewat Airflow, dicatat di MLflow, lalu ramalannya dipasang di dashboard.
belajar() {
  kata "Menyalakan MLflow"
  dc --profile ml up --detach --quiet-pull mlflow
  tunggu_sehat mlflow 150
  kata "Melatih tiga model lewat Airflow"
  lewat_airflow belajar "${1:-}"
  kata "Memasang dashboard ramalannya"
  dc run --rm --no-deps superset-papan 2>&1 | tail -1
  # shellcheck disable=SC1091
  . ./.env
  echo "Buka $ALAMAT/dasbor/superset/dashboard/ramalan/ dan $ALAMAT/mlflow/"
}

# Dua video di NAS dibaca modelnya, lalu hasilnya ditulis ke Iceberg dan dipasang di dashboard.
video() {
  kata "Membaca dua video di NAS"
  lewat_airflow lihat_video
  kata "Memasang dashboardnya"
  dc run --rm --no-deps superset-papan 2>&1 | tail -1
  # shellcheck disable=SC1091
  . ./.env
  echo "Buka $ALAMAT/#video sebagai sari atau dewi."
}

# Rumahnya baru dianggap siap kalau isinya sudah ada, bukan cuma alatnya menyala.
tunggu_isi() {
  kata "Menunggu data pertama selesai dihitung"
  local i
  for i in $(seq 1 90); do
    if [ "$(tanya_trino "SELECT count(*) FROM rumah.emas.arus_kanal" 2>/dev/null)" -gt 0 ] 2>/dev/null; then
      return 0
    fi
    sleep 5
  done
  echo "Laporan pertama belum jadi setelah $((i * 5)) detik. Lihat: ./jalan.sh catatan airflow-jadwal"
  return 1
}

# Menunggu container sekali jalan sampai selesai, dan berhenti kalau ia gagal.
tunggu_selesai() {
  local i isi
  for i in $(seq 1 $(($2 / 3))); do
    isi=$(docker inspect --format '{{.State.Status}} {{.State.ExitCode}}' "$(dc ps --all --quiet "$1")")
    [ "$isi" = "exited 0" ] && return 0
    case "$isi" in exited*) dc logs --tail 20 "$1"; return 1 ;; esac
    sleep 3
  done
  echo "$1 belum selesai setelah $((i * 3)) detik"
  dc logs --tail 20 "$1"
  return 1
}

# Menyala belum tentu siap menjawab, jadi ditunggu sampai pemeriksa kesehatannya bilang sehat.
tunggu_sehat() {
  local i
  for i in $(seq 1 "$2"); do
    [ "$(docker inspect --format '{{.State.Health.Status}}' "$(dc --profile "*" ps --quiet "$1")")" = healthy ] && return 0
    sleep 1
  done
  echo "$1 belum sehat setelah $i detik"
  dc --profile "*" logs --tail 20 "$1"
  return 1
}

tanya_trino() { dc exec -T trino trino --user "${PENGGUNA:-dbt}" --output-format TSV --execute "$1" 2>/dev/null; }
tanya_clickhouse() { dc exec -T clickhouse clickhouse client --query "$1"; }

akun() {
  # shellcheck disable=SC1091
  . ./.env
  cat <<AKUN

  Alamat   $ALAMAT
  Sandi    $SANDI_DEMO  (sama untuk ketiga akun)

  budi     teller, mencari saldo dan menerima setoran
  sari     analis, membuka dashboard, nama nasabah disamarkan
  dewi     admin data, membuka semua alat dan halaman uji coba

AKUN
  if [ "$MODE_TLS" = ssl ]; then
    echo "  Browser akan bertanya dulu karena sertifikatnya dikeluarkan CA internal."
    echo "  Supaya tidak bertanya lagi: ./jalan.sh ca, lalu percayai berkas ca.crt."
    echo
  fi
}

sql() {
  case "${1:-trino}" in
    trino) dc exec trino trino --user "${PENGGUNA:-admin-data}" --catalog rumah ;;
    clickhouse) dc exec clickhouse clickhouse client --database etalase ;;
    spark) dc exec spark /opt/spark/bin/spark-sql --master 'local[1]' --conf spark.ui.enabled=false ;;
    postgres) dc exec postgres psql -U postgres "${2:-loket}" ;;
    *) echo "pilihannya: trino, clickhouse, spark, postgres"; return 1 ;;
  esac
}

bantuan() {
  cat <<'B'
./jalan.sh nyala              menyalakan semuanya
./jalan.sh akun               alamat dan akun untuk masuk
./jalan.sh cek                memeriksa alurnya dari ujung ke ujung
./jalan.sh ganggu             mematikan alatnya satu per satu, lalu memastikan datanya tetap utuh
./jalan.sh matikan kafka      mematikan satu alat, untuk melihat apa yang terjadi
./jalan.sh hidupkan kafka     menyalakannya lagi
./jalan.sh ai                 asisten AI yang menjawab isi dashboard. Modelnya bisa dipilih: ai lokal, atau ai gemini
./jalan.sh belajar            melatih tiga model dan memasang dashboard perkiraannya
./jalan.sh video              menghitung pohon dan antrean dari dua video di NAS
./jalan.sh bengkel            menyalakan Jenkins dan Kubernetes, tempat kode baru diperiksa sebelum dirilis
./jalan.sh terowongan         membuktikan admin bisa masuk lewat WireGuard, dan yang lain tidak
./jalan.sh sql trino          menulis SQL langsung (trino, clickhouse, spark, postgres)
./jalan.sh catatan flink-jobmanager   melihat catatan satu alat
./jalan.sh padam              mematikan, datanya tetap ada
./jalan.sh hapus              mematikan dan menghapus semua datanya
B
}

case "${1:-bantuan}" in
  siapkan) siapkan ;;
  ambil) siapkan; ambil ;;
  nyala) nyala ;;
  ai) shift; ai "$@" ;;
  belajar) shift; belajar "$@" ;;
  video) video ;;
  bengkel) siapkan; bengkel ;;
  terowongan) dc --profile terowongan up --detach --build --quiet-pull wireguard laptop-admin && ./uji/terowongan.sh ;;
  akun) akun ;;
  cek) ./uji/cek.sh && python3 uji/masuk.py ;;
  ganggu) ./uji/ganggu.sh ;;
  sql) shift; sql "$@" ;;
  matikan) dc --profile "*" stop "${2:?sebutkan nama alatnya, misalnya kafka}" ;;
  hidupkan) dc --profile "*" start "${2:?sebutkan nama alatnya, misalnya kafka}" ;;
  catatan) dc logs --tail 100 --follow "${2:?sebutkan nama alatnya}" ;;
  padam)
    dc --profile "*" stop
    docker stop rumah-control-plane rumah-registri 2>/dev/null || true
    ;;
  hapus)
    dc --profile "*" down --volumes --remove-orphans
    docker rm --force --volumes rumah-control-plane rumah-registri 2>/dev/null || true
    docker run --rm -v "$PWD/nas:/nas" alpine:3.23 sh -c 'rm -rf /nas/* /nas/.[!.]*'
    rm -rf .env rahasia
    ;;
  ca) dc cp nginx:/sertifikat/ca.crt ./ca.crt && echo "tersimpan di $PWD/ca.crt" ;;
  tanya) tanya_trino "$2" ;;
  tanya-clickhouse) tanya_clickhouse "$2" ;;
  *) bantuan ;;
esac

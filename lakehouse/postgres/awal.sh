#!/bin/sh
# Satu server, satu database untuk tiap aplikasi.
# Tiap aplikasi punya pengguna sendiri dan tidak bisa membuka milik yang lain.
#
# author: Rizky Alfaridzy
set -eu

buat() {
  psql -v ON_ERROR_STOP=1 -U postgres -v nama="$1" -v sandi="$2" <<'SQL'
CREATE ROLE :"nama" LOGIN PASSWORD :'sandi';
CREATE DATABASE :"nama" OWNER :"nama";
REVOKE ALL ON DATABASE :"nama" FROM PUBLIC;
SQL
}

buat katalog "$SANDI_KATALOG"
buat loket "$SANDI_LOKET"
buat airflow "$SANDI_AIRFLOW"
buat superset "$SANDI_SUPERSET"
buat keycloak "$SANDI_KEYCLOAK"
buat mlflow "$SANDI_MLFLOW"

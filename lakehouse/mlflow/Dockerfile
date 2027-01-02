# Catatan semua percobaan model: datanya kapan, hasilnya berapa, dan versi mana yang dipakai.
FROM ghcr.io/mlflow/mlflow:v3.19.0
RUN pip install --no-cache-dir psycopg2-binary==2.9.13 && useradd --uid 1000 --no-create-home catat
USER catat
ENV HOME=/tmp MLFLOW_DISABLE_TELEMETRY=true MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false

# Semua pemeriksa kode dalam satu image, jadi hasilnya sama di laptop siapa pun dan di Jenkins.
FROM hadolint/hadolint:v2.14.0-debian AS hadolint

FROM python:3.13-slim-trixie
COPY --from=hadolint /bin/hadolint /usr/local/bin/hadolint
RUN apt-get update && apt-get install -y --no-install-recommends shellcheck && rm -rf /var/lib/apt/lists/*
COPY butuh.txt /tmp/butuh.txt
RUN pip install --no-cache-dir -r /tmp/butuh.txt
WORKDIR /kerja
USER 1000

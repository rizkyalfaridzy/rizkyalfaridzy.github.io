FROM alpine:3.23
# kuncinya dibaca Nginx lewat grup 101, jadi tidak perlu root untuk membuatnya
RUN apk add --no-cache openssl \
    && addgroup -g 101 baca && adduser -D -H -u 1000 -G baca pembuat \
    && install -d -o pembuat -g baca -m 700 /kunci-ca && install -d -o pembuat -g baca -m 750 /sertifikat
COPY buat.sh /buat.sh
USER pembuat
CMD ["/buat.sh"]

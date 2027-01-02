FROM alpine:3.23
RUN apk add --no-cache curl && adduser -D -H -u 1000 ambil && install -d -o ambil -m 755 /model
COPY ambil.sh /ambil.sh
USER ambil
CMD ["/ambil.sh"]

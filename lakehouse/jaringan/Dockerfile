FROM alpine:3.23
RUN apk add --no-cache wireguard-tools wireguard-go iproute2 nftables curl
COPY jaringan/terowongan.sh /terowongan.sh
ENTRYPOINT ["/terowongan.sh"]

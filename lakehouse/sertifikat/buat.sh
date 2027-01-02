#!/bin/sh
# CA internal: semacam kantor yang mengeluarkan KTP untuk server sendiri.
# Kunci CA disimpan di tempat terpisah dan tidak pernah diberikan ke Nginx.
#
# author: Rizky Alfaridzy
set -eu
CA=/kunci-ca
HASIL=/sertifikat
umask 077

if [ ! -f "$CA/ca.key" ]; then
  openssl ecparam -name secp384r1 -genkey -noout -out "$CA/ca.key"
  openssl req -x509 -new -key "$CA/ca.key" -sha384 -days 3650 -out "$CA/ca.crt" \
    -subj "/O=Rumah data/CN=CA internal Rumah data" \
    -addext "basicConstraints=critical,CA:TRUE,pathlen:0" -addext "keyUsage=critical,keyCertSign,cRLSign"
  echo "CA internal dibuat"
fi

# dibuat ulang kalau belum ada, atau umurnya tinggal sebulan
if [ -f "$HASIL/rumah.crt" ] && openssl x509 -in "$HASIL/rumah.crt" -checkend 2592000 -noout >/dev/null; then
  echo "sertifikat masih berlaku sampai $(openssl x509 -in "$HASIL/rumah.crt" -enddate -noout | cut -d= -f2)"
  exit 0
fi

openssl ecparam -name prime256v1 -genkey -noout -out "$HASIL/rumah.key.baru"
openssl req -new -key "$HASIL/rumah.key.baru" -subj "/O=Rumah data/CN=rumah.test" -out /tmp/rumah.csr
cat > /tmp/rumah.ext <<EXT
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,DNS:rumah.test,DNS:*.rumah.test,DNS:nginx,IP:127.0.0.1
EXT
openssl x509 -req -in /tmp/rumah.csr -CA "$CA/ca.crt" -CAkey "$CA/ca.key" -CAcreateserial \
  -days 365 -sha256 -extfile /tmp/rumah.ext -out "$HASIL/rumah.crt.baru"
mv "$HASIL/rumah.key.baru" "$HASIL/rumah.key"
mv "$HASIL/rumah.crt.baru" "$HASIL/rumah.crt"
cp "$CA/ca.crt" "$HASIL/ca.crt"
chmod 444 "$HASIL/rumah.crt" "$HASIL/ca.crt"
# 101 itu nomor pengguna Nginx
chown 101:101 "$HASIL/rumah.key" && chmod 400 "$HASIL/rumah.key"
echo "sertifikat baru berlaku setahun"

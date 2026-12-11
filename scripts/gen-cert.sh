#!/usr/bin/env sh
# Ishlatish: ./scripts/gen-cert.sh 192.168.1.10
set -e
SERVER_IP="${1:?Serverning LAN IP manzilini kiriting}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/certs"
docker run --rm -v "$ROOT/certs:/certs" alpine sh -c "apk add --no-cache openssl >/dev/null && \
  openssl req -x509 -nodes -newkey rsa:2048 -days 825 -keyout /certs/server.key -out /certs/server.crt \
  -subj '/CN=TaskFlow' -addext 'subjectAltName=IP:$SERVER_IP,IP:127.0.0.1,DNS:localhost'"
echo "Sertifikat yaratildi: $ROOT/certs"

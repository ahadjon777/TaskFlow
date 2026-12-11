#!/usr/bin/env sh
# Zaxira nusxa: ./scripts/backup.sh   (oxirgi 14 kunlik nusxalar saqlanadi)
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p backups
FILE="backups/taskflow-$(date +%Y%m%d-%H%M).dump"
docker compose exec -T db pg_dump -U taskflow -Fc taskflow > "$FILE"
find backups -name 'taskflow-*.dump' -mtime +14 -delete
echo "Zaxira saqlandi: $FILE"

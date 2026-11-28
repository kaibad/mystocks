#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p backups
FILE="backups/mystocks_$(date +%Y-%m-%d_%H%M%S).sql.gz"

# The db container already has the database name and user from your .env
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "$FILE" || {
  rm -f "$FILE"
  echo "Backup failed. Is the database running? (docker compose up)"
  exit 1
}

echo "Saved $FILE ($(du -h "$FILE" | cut -f1))"
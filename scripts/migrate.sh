#!/usr/bin/env bash
set -euo pipefail
DB_URL="${1:-${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/aland}}"
for f in supabase/migrations/*.sql; do
  echo "Applying $f"
  psql "$DB_URL" -v ON_ERROR_STOP=1 -f "$f"
done

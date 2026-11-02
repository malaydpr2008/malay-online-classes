#!/usr/bin/env bash
# Verify (or create only what is missing) the project's resources on the central database hub.
# Idempotent; never drops or alters anything else. Contract: specs/000-foundation/contracts/tasks.md
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ -f "$ROOT/.env" ]]; then set -a; . "$ROOT/.env"; set +a; fi

PG="${PG_CONTAINER:-postgres}"
REDIS="${REDIS_CONTAINER:-redis}"
NET="shared_data_net"
HUB_DIR="${HUB_DIR:-C:/AI/all-in-one-database/central-database-hub}"
APP="malay_online_classes"
DB="${APP}_db"
ROLE="${APP}_user"
EXTENSIONS=(vector pg_trgm unaccent)

fail() { echo "db-bootstrap: $*" >&2; exit 1; }

# 1. hub containers healthy
for c in "$PG" "$REDIS"; do
  state="$(docker inspect -f '{{.State.Health.Status}}' "$c" 2>/dev/null || true)"
  [[ "$state" == "healthy" ]] || fail "hub container '$c' not running/healthy (state: ${state:-missing}). Start the hub: cd \"$HUB_DIR\" && docker compose up -d"
done

# 2. network exists and both containers are attached
docker network inspect "$NET" >/dev/null 2>&1 || { docker network create "$NET" >/dev/null; echo "created network $NET"; }
for c in "$PG" "$REDIS"; do
  if ! docker network inspect "$NET" -f '{{range .Containers}}{{.Name}} {{end}}' | grep -qw "$c"; then
    docker network connect "$NET" "$c"; echo "connected $c to $NET"
  fi
done

# 3. role + database (password comes from DATABASE_URL, so .env stays the single source of truth)
[[ -n "${DATABASE_URL:-}" ]] || fail "DATABASE_URL missing in .env"
PASS="$(printf '%s' "$DATABASE_URL" | sed -E 's#^[a-z]+://[^:]+:([^@]+)@.*#\1#')"
SUPER="${PG_SUPERUSER:-hub_admin}"
q() { docker exec -i "$PG" psql -U "$SUPER" -d "${2:-postgres}" -Atqc "$1"; }

if [[ -z "$(q "SELECT 1 FROM pg_roles WHERE rolname='${ROLE}'")" || -z "$(q "SELECT 1 FROM pg_database WHERE datname='${DB}'")" ]]; then
  [[ -x "$HUB_DIR/create-app-db.sh" || -f "$HUB_DIR/create-app-db.sh" ]] || fail "missing $HUB_DIR/create-app-db.sh (set HUB_DIR)"
  bash "$HUB_DIR/create-app-db.sh" "$APP" "$PASS" | grep -v '://' || fail "create-app-db.sh failed"
fi

# 4. extensions
available="$(q "SELECT string_agg(name, ' ') FROM pg_available_extensions")"
for ext in "${EXTENSIONS[@]}"; do
  [[ " $available " == *" $ext "* ]] || fail "extension '$ext' not available in the postgres image"
  q "SET client_min_messages=warning; CREATE EXTENSION IF NOT EXISTS ${ext}" "$DB" >/dev/null
done

# 5. the app role can actually log in
docker exec -e PGPASSWORD="$PASS" "$PG" psql -h 127.0.0.1 -U "$ROLE" -d "$DB" -Atqc "SELECT 1" >/dev/null \
  || fail "role $ROLE cannot log in to $DB with the password from DATABASE_URL"

echo "$NET ok · role $ROLE ok · db $DB ok · extensions: ${EXTENSIONS[*]// /, } ok"

# Malay Online Classes task runner — `just` lists everything. Contract: specs/000-foundation/contracts/tasks.md
set dotenv-load := true
set shell := ["bash", "-cu"]
# Git Bash explicitly, so Windows never picks up the WSL bash.exe
set windows-shell := ["C:/Program Files/Git/bin/bash.exe", "-cu"]

export APP_VERSION := `git describe --tags --always --dirty 2>/dev/null || echo dev`

dc := "docker compose --env-file .env -f infra/docker/compose.dev.yml"

# List all recipes
default:
	@just --list --unsorted

# Verify/create network, DB role, database and extensions on the central database hub (idempotent)
db-bootstrap:
	@bash scripts/db-bootstrap.sh

# Build and start the dev stack, wait until healthy, print URLs
dev-up:
	{{dc}} up -d --build --wait --renew-anon-volumes
	@echo ""
	@echo "web/api/worker/beat/tusd/caddy healthy · version $APP_VERSION"
	@echo "  site    http://localhost:${DEV_HTTP_PORT:-8080}/"
	@echo "  health  http://localhost:${DEV_HTTP_PORT:-8080}/api/v1/health/"
	@echo "  admin   http://localhost:${DEV_HTTP_PORT:-8080}/admin/"

# Stop the dev stack (the shared database hub keeps running)
dev-down:
	{{dc}} down

# Show service status
ps:
	{{dc}} ps

# Follow logs of a service (default: api)
logs svc="api":
	{{dc}} logs -f --tail 100 {{svc}}

# Apply database migrations
migrate: _require-up
	{{dc}} exec api python manage.py migrate

# Create migrations (optionally for one app)
makemigrations app="": _require-up
	{{dc}} exec api python manage.py makemigrations {{app}}

# Create/update the dev superuser from DEV_ADMIN_EMAIL / DEV_ADMIN_PASSWORD
seed: _require-up
	{{dc}} exec api python manage.py seed_demo

# Open a Django shell
shell: _require-up
	{{dc}} exec api python manage.py shell

# Regenerate packages/api-client from the Django OpenAPI schema (runs on the host; no stack needed)
gen-client:
	cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file ../../packages/api-client/schema.yml
	pnpm --filter @moc/api-client generate

# Run API tests on the host (web tests are added in US2)
test:
	cd apps/api && uv run pytest

# Print the roadmap brief for a slice, e.g. `just slice 003`
slice num:
	@bash scripts/slice-brief.sh {{num}}

# Placeholder: implemented in slice 014
backup:
	@bash scripts/backup.sh

[private]
_require-up:
	@{{dc}} ps --status running --services 2>/dev/null | grep -qx api || { echo 'environment not running — run "just dev-up" first' >&2; exit 1; }

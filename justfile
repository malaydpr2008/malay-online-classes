# Malay Online Classes task runner. Recipes marked (slice 000) become usable once that slice lands.
set dotenv-load := true
set shell := ["bash", "-cu"]

dev := "docker compose -f infra/docker/compose.dev.yml"

default:
	@just --list

# Start the dev stack with hot reload (slice 000)
dev-up:
	{{dev}} up -d --build

dev-down:
	{{dev}} down

logs svc="api":
	{{dev}} logs -f {{svc}}

migrate:
	{{dev}} exec api python manage.py migrate

makemigrations app="":
	{{dev}} exec api python manage.py makemigrations {{app}}

seed:
	{{dev}} exec api python manage.py seed_demo

# Regenerate the TypeScript API client from the Django OpenAPI schema
gen-client:
	{{dev}} exec api python manage.py spectacular --file /tmp/schema.yml
	{{dev}} cp api:/tmp/schema.yml packages/api-client/schema.yml
	cd packages/api-client && npx openapi-typescript schema.yml -o src/schema.d.ts

test:
	{{dev}} exec api pytest -q
	{{dev}} exec web npm test --silent

lint:
	{{dev}} exec api ruff check . && {{dev}} exec api mypy .
	{{dev}} exec web npm run lint

e2e:
	cd apps/web && npx playwright test

# Print the roadmap brief for a slice, e.g. `just slice 003`
slice num:
	bash scripts/slice-brief.sh {{num}}

backup:
	bash scripts/backup.sh

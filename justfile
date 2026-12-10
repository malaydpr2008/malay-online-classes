# Malay Online Classes task runner — `just` lists everything. Contract: specs/000-foundation/contracts/tasks.md
set dotenv-load := true
set shell := ["bash", "-cu"]
# Git Bash explicitly, so Windows never picks up the WSL bash.exe
set windows-shell := ["C:/Program Files/Git/bin/bash.exe", "-cu"]

export APP_VERSION := `git describe --tags --always --dirty 2>/dev/null || echo dev`

dc := "docker compose --env-file .env -f infra/docker/compose.dev.yml"
# -p: the root .env sets COMPOSE_PROJECT_NAME (dev), which would otherwise override `name: moc-ci`
dc_ci := "docker compose -p moc-ci -f infra/docker/compose.ci.yml"
# Production (slice 014): the server's env file; never on this PC (scripts/prod/guard-host.sh refuses)
prod_env := env_var_or_default("MOC_PROD_ENV_FILE", "/etc/moc/prod.env")
dc_prod := "docker compose -p moc-prod -f infra/docker/compose.prod.yml --env-file " + prod_env
prettier_globs := '"apps/web/**/*.{ts,tsx,mjs,json,css}" "packages/api-client/**/*.{ts,mjs,json}" "*.json" "scripts/*.mjs"'

# List all recipes
default:
	@just --list --unsorted

# ── Environment ─────────────────────────────────────────────────────────────────────────────

# Verify/create network, DB role, database and extensions on the central database hub (idempotent)
db-bootstrap:
	@bash scripts/db-bootstrap.sh

# Build and start the dev stack, wait until healthy, print URLs
dev-up:
	{{dc}} up -d --build --wait --renew-anon-volumes

# The dev API reloader and the polling web compiler don't recover from a mass file change
# (API: ECONNREFUSED; web: a CPU core busy). No image rebuild.
# Restart api/worker/beat/web: run after every branch switch or pull
dev-restart: _require-up
	{{dc}} restart api worker worker-video beat web
	{{dc}} up -d --wait
	@echo ""
	@echo "web/api/worker/worker-video/beat/tusd/caddy healthy · version $APP_VERSION"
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

# ── Database (needs the dev stack) ───────────────────────────────────────────────────────────

# Apply database migrations
migrate: _require-up
	{{dc}} exec api python manage.py migrate

# Create migrations (optionally for one app)
makemigrations app="": _require-up
	{{dc}} exec api python manage.py makemigrations {{app}}

# Create/update the dev superuser from DEV_ADMIN_EMAIL / DEV_ADMIN_PASSWORD
seed: _require-up
	{{dc}} exec api python manage.py seed_demo

# Seed the CMS: home (en+hi), legal pages, navigation, footer, settings (idempotent; --force resets the home)
seed-cms *args: _require-up
	{{dc}} exec api python manage.py seed_cms {{args}}

# Demo subjects, courses (en + hi) and a learning path (run after seed-cms); `--hindi-only [N]`
# adds the one-language samples of slice 018d (N Hindi-only courses more for timing)
seed-courses *args: _require-up
	{{dc}} exec api python manage.py seed_courses {{args}}

# Demo likes and a discussion (slice 006; development and CI only). `--comments N` adds a long one
seed-engagement *args: _require-up
	{{dc}} exec api python manage.py seed_engagement {{args}}

# Test UPI ID test@upi + the Donate page (slice 009; dev/CI only). --no-vpa clears it, --prefill allows amounts
seed-donations *args: _require-up
	{{dc}} exec api python manage.py seed_donations {{args}}

# Workspace demo data: 10/6/3 progress on one course, a failed video, a sync problem (slice 015; dev/CI only).
# --volume adds 10,000 Learners and ~500,000 progress records for `just workspace-load`
seed-workspace *args: _require-up
	{{dc}} exec api python manage.py seed_workspace {{args}}

# Demo members with profile answers (slice 019; `--volume N` for timing)
seed-profiles *args: _require-up
	{{dc}} exec api python manage.py seed_profiles {{args}}

# Demo Telegram chats and a draft post (slice 021; after `seed-profiles`; `--volume N` for timing)
seed-telegram *args: _require-up
	{{dc}} exec api python manage.py seed_telegram {{args}}

# Dashboard and course-report timings, cold and warm (slice 015 SC-002; after `just seed-workspace --volume`)
workspace-load: _require-up
	{{dc}} exec api python manage.py workspace_timing

# Demo blog: publishes both blogs; categories, authors, articles in en / hi / both (slice 018; dev/CI only)
seed-blog *args: _require-up
	{{dc}} exec api python manage.py seed_blog {{args}}

# Blog list and article timings at the current volume (slice 018 SC-002; after `just seed-blog --volume N`)
blog-load: _require-up
	{{dc}} exec api python manage.py blog_timing

# Slice 018d: public read timings in en and hi (catalog, course, lesson, Answers, CMS page, sitemaps; cache misses)
language-load *args: _require-up
	{{dc}} exec api python manage.py language_timing {{args}}

# Slice 018a: page API time with saved blocks vs the same content inlined (/landing-sample; seed_cms --layout-sample)
layout-load: _require-up
	{{dc}} exec api python manage.py layout_timing

# Demo answers: Questions (en + hi), 25 likes, suggestions in every status (slice 007; dev/CI only)
seed-qa *args: _require-up
	{{dc}} exec api python manage.py seed_qa {{args}}

# Demo course synced from a recorded YouTube playlist (slice 007a; dev/CI only; after seed-courses)
seed-ytsync: _require-up
	{{dc}} exec api python manage.py seed_ytsync

# Sync linked YouTube playlists now; dev/CI can replay a recorded variant: just yt-sync --fixtures-variant v2
yt-sync *args: _require-up
	{{dc}} exec api python manage.py ytsync {{args}}

# Live check of a playlist with the real YOUTUBE_API_KEY (unlisted? Hindi? units) — research C1–C3
yt-check url: _require-up
	{{dc}} exec api python manage.py ytsync_check "{{url}}"

# Demo videos (generated clip processed to Ready, a YouTube video, a video course, a masterclass)
seed-videos: _require-up
	{{dc}} exec worker-video python manage.py seed_videos

# Video library status (title, provider, status, progress, error)
video-status: _require-up
	{{dc}} exec api python manage.py video_status

# External share/SEO checks (slice 008): CI stack behind a temporary public tunnel; `just share-tunnel down` ends it
share-tunnel action="up":
	bash scripts/share-tunnel.sh {{action}}

# Render sample preview cards (en + hi) into media/og-check/ and print timings (slice 008)
og-check *args: _require-up
	{{dc}} exec api sh -c "cd /srv/media && python /app/manage.py og_check --out og-check {{args}}"

# Search (slice 010): download the pinned embedding model (checksum-verified) into .cache/models/e5-small
search-model *args:
	sh apps/api/search/fetch_model.sh {{args}}

# Search index: --rebuild, --embed, --status, --prune, --kind K
search-index *args: _require-up
	{{dc}} exec api python manage.py search_index {{args}}

# Search speed (SC-002): p50/p95 at 1 and N clients against a stack with seed_search_volume data
search-load *args:
	python scripts/search-load.py {{args}}

# Relevance check against the judged query set (top-5 hit rate per category)
search-eval *args: _require-up
	{{dc}} exec api python manage.py search_eval {{args}}

# Generate the ffmpeg test clips into .test-clips/ (pytest makes its own; for manual checks)
test-clips *args:
	bash scripts/make-test-clips.sh {{args}}

# Backup performance check when Actions can't run: LCP and script size, base ref against this tree
lcp-compare base="main":
	bash scripts/lcp-compare.sh {{base}}

# Slice 016 (ADR-0015): Mantine's cost on / and /hi, base vs variants A/B/C, in a throwaway worktree (CI stack only)
mantine-measure runs="5":
	bash scripts/experiments/mantine/measure.sh {{runs}}

# Slice 005 load check (SC-006): see the script for its arguments
progress-load *args:
	python scripts/progress-load.py {{args}}

# Make the website refetch all CMS content now (e.g. after a deploy)
cms-revalidate: _require-up
	{{dc}} exec api python manage.py cms_revalidate

# Open a Django shell
shell: _require-up
	{{dc}} exec api python manage.py shell

# ── Code quality (host; no stack needed) ─────────────────────────────────────────────────────

# Regenerate packages/api-client from the Django OpenAPI schema
gen-client:
	cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file ../../packages/api-client/schema.yml
	cd apps/api && uv run python manage.py export_auth_schema --file ../../packages/api-client/auth.json
	pnpm --filter @moc/api-client generate

# Run all unit/API tests (pytest + vitest)
test:
	cd apps/api && uv run pytest
	pnpm --filter web test

# Lint and type-check everything (ruff, mypy, eslint, prettier, tsc)
lint:
	cd apps/api && uv run ruff check . && uv run ruff format --check . && uv run mypy .
	pnpm --filter web lint
	pnpm exec prettier --check {{prettier_globs}}
	pnpm --filter web typecheck

# Auto-fix formatting and fixable lint issues
fmt:
	cd apps/api && uv run ruff check --fix . && uv run ruff format .
	pnpm --filter web exec eslint --fix .
	pnpm exec prettier --write {{prettier_globs}}

# Check that English and Hindi messages have identical keys
i18n-check:
	node scripts/check-i18n.mjs

# E2E smoke tests against a local production build (Playwright starts/stops the server itself)
e2e:
	API_INTERNAL_URL=http://127.0.0.1:${DEV_HTTP_PORT:-8080} MEDIA_ORIGIN=http://127.0.0.1:${DEV_HTTP_PORT:-8080} NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100 SEO_INDEXABLE=true pnpm --filter web build
	pnpm --filter web e2e

# E2E exactly like CI: production images + own Postgres/Redis (compose.ci.yml on :8090)
e2e-ci:
	CI_HTTP_PORT=8090 CI_MAILPIT_PORT=8026 CI_SITE_URL=http://127.0.0.1:8090 {{dc_ci}} up -d --build --wait
	E2E_BASE_URL=http://127.0.0.1:8090 MAILPIT_URL=http://127.0.0.1:8026 sh -c "pnpm --filter web e2e --workers=2 --grep-invert @alone && pnpm --filter web e2e --workers=1 --grep @alone"; status=$?; {{dc_ci}} down -v >/dev/null 2>&1; exit $status

# Screenshots of one page group for the Owner (016a): preview|home-shell|learning|engage|account|states.
# Builds and starts the CI-like stack (left running for the next group; `just ui-shots-down` stops it).
ui-shots group="preview":
	CI_HTTP_PORT=8090 CI_MAILPIT_PORT=8026 CI_SITE_URL=http://127.0.0.1:8090 {{dc_ci}} up -d --build --wait
	UI_SHOTS_GROUP={{group}} E2E_BASE_URL=http://127.0.0.1:8090 MAILPIT_URL=http://127.0.0.1:8026 pnpm --filter web exec playwright test --config e2e/tools/playwright.shots.config.ts
	@echo "Screenshots: .verify/ui-shots/{{group}}/index.html"

ui-shots-down:
	{{dc_ci}} down -v

# 018b: the CI-like stack for `just block-shots`, opened to the host (run it in the dev VM: it has Docker, no
# browsers). `just ui-shots-down` stops it.
shots-up host="10.30.0.2":
	CI_BIND=0.0.0.0 CI_EXTRA_HOSTS=,{{host}} CI_HTTP_PORT=8090 CI_MAILPIT_PORT=8026 CI_SITE_URL=http://{{host}}:8090 {{dc_ci}} up -d --build --wait

# 018b: retakes the block picker's pictures (apps/api/cms/static/cms/block-previews/) from /dev/blocks. Run it where
# Playwright's browsers are (the host), against `just shots-up` in the dev VM; commit the pictures.
block-shots url="http://10.30.0.2:8090":
	cd apps/web && BLOCK_SHOTS_URL={{url}} node_modules/.bin/playwright test --config e2e/tools/playwright.blockshots.config.ts

# Lighthouse gates (simulated scores/budgets + real-throttling LCP) on a local production build
lighthouse:
	API_INTERNAL_URL=http://127.0.0.1:${DEV_HTTP_PORT:-8080} MEDIA_ORIGIN=http://127.0.0.1:${DEV_HTTP_PORT:-8080} NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100 SEO_INDEXABLE=true pnpm --filter web build
	pnpm --filter web lhci

# Ship check with a short summary: ci + e2e-ci (--fast: ci only; --lighthouse: + Lighthouse). Logs in .verify/
verify *args:
	bash scripts/verify.sh {{args}}

# Local mirror of the CI api, web and contract jobs (E2E: run `just e2e`)
ci: lint test i18n-check
	node scripts/check-gate-parity.mjs
	cd apps/api && uv run python manage.py makemigrations --check --dry-run
	NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100 SEO_INDEXABLE=true pnpm --filter web build
	just gen-client
	git diff --exit-code -- packages/api-client || { echo 'packages/api-client is stale — commit the regenerated client' >&2; exit 1; }
	@echo "ci: all local checks passed"

# Deploy gate (slice 014, home-cloud R7): every CI check except Lighthouse on the committed HEAD, in a
# pinned toolbox container with throwaway services. Needs only Docker (with compose), git and just (Linux;
# not on the Windows dev PC). Exit 0 pass, 1 a check failed, 2 setup error.
gate:
	@bash scripts/gate/gate.sh

# ── Production (server only; slice 014, docs/runbooks/production-deploy.md) ─────────────────────

# Build the production images from HEAD on the server and print the new date tag
build-prod:
	@bash scripts/prod/guard-host.sh
	MOC_TAG=$(git rev-parse HEAD) {{dc_prod}} build api worker-video web
	@bash scripts/prod/tag.sh $(git rev-parse HEAD)

# Start (or update to) the given image tag and wait until every service is healthy
up-prod tag:
	@bash scripts/prod/guard-host.sh
	MOC_TAG={{tag}} {{dc_prod}} up -d --wait --remove-orphans
	@# a changed Caddyfile alone doesn't replace the caddy container; a reload drops no connection
	MOC_TAG={{tag}} {{dc_prod}} exec -T caddy caddy reload --config /etc/caddy/Caddyfile.prod --adapter caddyfile || echo "caddy keeps its old settings until it is restarted" >&2
	MOC_TAG={{tag}} {{dc_prod}} ps

# Apply migrations with the given tag (after the server's pre-deploy backup)
migrate-prod tag:
	@bash scripts/prod/guard-host.sh
	MOC_TAG={{tag}} {{dc_prod}} run --rm --no-deps api python manage.py migrate --noinput

# Go back to an earlier tag; refused if its images are gone or the database is ahead of it
rollback tag:
	@bash scripts/prod/guard-host.sh
	@for image in moc-api moc-api-video moc-web; do docker image inspect "$image:{{tag}}" >/dev/null 2>&1 || { echo "rollback: $image:{{tag}} not found" >&2; exit 1; }; done
	MOC_TAG={{tag}} {{dc_prod}} run --rm --no-deps api python manage.py migration_state --check-runnable
	just up-prod {{tag}}

# First deploy: the site's own pages and sections, no demo content
setup-site:
	@bash scripts/prod/guard-host.sh
	docker exec moc-prod-api-1 python manage.py setup_site

# Monthly drill: compare a restored copy with the live database (read-only, counts only)
restore-check target_url:
	@bash scripts/prod/guard-host.sh
	docker exec moc-prod-api-1 python manage.py restore_check --target "{{target_url}}"

# Prove the production stack (throwaway values; any machine with Docker). --unsafe, --rollback, --url URL
prod-smoke *args:
	@bash scripts/prod/smoke.sh {{args}}

# ── Project ──────────────────────────────────────────────────────────────────────────────────

# Print the dev mail catcher URL (all emails in dev land in Mailpit)
mail:
	@echo "Mailpit: http://127.0.0.1:${MAILPIT_HTTP_PORT:-8025}"

# Print the current 6-digit TOTP code for a 2FA secret (testing staff 2FA locally)
totp secret:
	@cd apps/api && uv run python -c "import pyotp, sys; print(pyotp.TOTP(sys.argv[1]).now())" {{secret}}

# Print the roadmap brief for a slice, e.g. `just slice 003`
slice num:
	@bash scripts/slice-brief.sh {{num}}

# Placeholder: implemented in slice 014
backup:
	@bash scripts/backup.sh

[private]
_require-up:
	@{{dc}} ps --status running --services 2>/dev/null | grep -qx api || { echo 'environment not running — run "just dev-up" first' >&2; exit 1; }

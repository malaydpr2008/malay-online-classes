# Deploy-gate steps (slice 014, research R1/R2). Sourced by scripts/gate/gate.sh.
# Each entry is "name|command". Commands run inside the gate image (infra/docker/gate/Dockerfile) with the
# repo clone as the working directory. `e2e` is special: gate.sh starts compose.ci.yml on the host first.
# The same checks as .github/workflows/ci.yml minus Lighthouse; scripts/check-gate-parity.mjs fails when the
# workflow gains a check that is missing here.
# shellcheck disable=SC2034  # GATE_STEPS is read by gate.sh
GATE_STEPS=(
  "parity|node scripts/check-gate-parity.mjs"
  "router-config|sh scripts/check-router.sh"
  "api-lint|cd apps/api && uv run ruff check . && uv run ruff format --check ."
  "api-types|cd apps/api && uv run mypy ."
  "api-migrations|cd apps/api && uv run python manage.py makemigrations --check --dry-run"
  "api-tests|cd apps/api && uv run pytest"
  "api-schema|cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yml"
  "web-lint|pnpm --filter web lint"
  "web-format|pnpm exec prettier --check \"apps/web/**/*.{ts,tsx,mjs,json,css}\" \"packages/api-client/**/*.{ts,mjs,json}\" \"*.json\" \"scripts/*.mjs\""
  "web-types|pnpm --filter web typecheck"
  "web-unit|pnpm --filter web test"
  "i18n|node scripts/check-i18n.mjs"
  "web-build|NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100 pnpm --filter web build"
  "client-fresh|(cd apps/api && uv run python manage.py spectacular --validate --fail-on-warn --file ../../packages/api-client/schema.yml) && (cd apps/api && uv run python manage.py export_auth_schema --file ../../packages/api-client/auth.json) && pnpm --filter @moc/api-client generate && git diff --exit-code -- packages/api-client"
  "e2e|curl --fail --silent --show-error \"\$CI_SITE_URL/api/v1/health/\" && pnpm --filter web e2e --workers=2 --grep-invert @alone && pnpm --filter web e2e --workers=1 --grep @alone"
)

# Host-side commands for the e2e step (kept here so the parity check sees them).
GATE_E2E_UP="docker compose -p moc-gate-e2e -f infra/docker/compose.ci.yml up -d --build --wait"
GATE_E2E_LOGS="docker compose -p moc-gate-e2e -f infra/docker/compose.ci.yml logs --tail 200"
GATE_E2E_DOWN="docker compose -p moc-gate-e2e -f infra/docker/compose.ci.yml down -v --remove-orphans"

#!/usr/bin/env bash
# Production stack smoke test (slice 014, research R14; SC-002, SC-003, SC-009). `just prod-smoke`.
#   (no flag)    build compose.prod.yml images (tag prod-test), start them with throwaway values and a
#                throwaway PostgreSQL (compose.prod-test.yml), then check health, pages, headers, private
#                paths, the maintenance page with web stopped, and recovery from a database outage
#   --unsafe     5 planted unsafe settings; each must stop the API from starting, naming the problem
#   --rollback   roll back to another tag; refused while the database is ahead; healthy again in < 2 min
#   --url URL    only the read-only HTTP checks, against a running site (e.g. the server after a deploy)
# Throwaway secrets live in .prod-smoke/ (git-ignored) and are deleted at the end. Nothing is pushed.
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
MODE="${1:-full}"
URL_ARG="${2:-}"
OUT="$ROOT/.prod-smoke"
PORT="${SMOKE_HTTP_PORT:-8095}"
BASE="http://127.0.0.1:$PORT"
FAILURES=0
export SMOKE_HTTP_PORT="$PORT"

ok() { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; FAILURES=$((FAILURES + 1)); }
check() { if eval "$2"; then ok "$1"; else bad "$1"; fi; }
status() { curl -s -o /dev/null -w '%{http_code}' --max-time 40 "$1"; } # longer than Caddy waits for an upstream
headers() { curl -s -D - -o /dev/null --max-time 20 "$1" | tr -d '\r' | tr 'A-Z' 'a-z'; }
hostpath() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }
rand() { head -c 64 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }

http_checks() { # http_checks <base url>
  local base="$1" h
  echo "HTTP checks against $base"
  check "home page answers 200" '[ "$(status "$base/")" = 200 ]'
  check "Hindi home answers 200" '[ "$(status "$base/hi")" = 200 ]'
  check "courses section answers 200" '[ "$(status "$base/courses")" = 200 ]'
  check "API readiness answers 200" '[ "$(status "$base/api/v1/health/")" = 200 ]'
  for path in / /api/v1/health/; do
    h="$(headers "$base$path")"
    for name in content-security-policy strict-transport-security x-content-type-options referrer-policy \
      x-frame-options permissions-policy; do
      check "$name on $path" 'grep -q "^$name:" <<<"$h"'
    done
    # Cloudflare adds "server: cloudflare" to every answer and its free plan cannot remove it (home-cloud R19)
    check "no Server header of ours on $path" '! grep "^server:" <<<"$h" | grep -qv "^server: cloudflare$"'
  done
  for path in /api/v1/internal/uploads/hook/ /cms-revalidate /media/original_images/x.jpg \
    /media/documents/x.pdf /media/videos/x/master.m3u8; do
    check "404 for $path" '[ "$(status "$base$path")" = 404 ]'
  done
}

if [ "$MODE" = "--url" ]; then
  [ -n "$URL_ARG" ] || { echo "usage: just prod-smoke --url https://example.in" >&2; exit 2; }
  http_checks "${URL_ARG%/}"
  [ "$FAILURES" -eq 0 ] && echo "PROD SMOKE: PASS" || echo "PROD SMOKE: FAIL ($FAILURES)"
  exit $((FAILURES > 0))
fi

ENVF="$OUT/env"
DC="docker compose -p moc-prod-test -f infra/docker/compose.prod.yml -f infra/docker/compose.prod-test.yml --env-file $ENVF"

teardown() {
  $DC down -v --remove-orphans >/dev/null 2>&1
  docker run --rm -v "$(hostpath "$OUT")":/out alpine:3.22 sh -c 'rm -rf /out/media /out/video-originals /out/uploads' >/dev/null 2>&1
  rm -rf "$OUT"
}
trap teardown EXIT

write_env() { # throwaway values only; the file never leaves .prod-smoke/
  local pw secret fernet
  pw="$(rand 32)"
  fernet="$(head -c 32 /dev/urandom | base64 | tr '+/' '-_')"
  secret="$(rand 60)"
  mkdir -p "$OUT/media" "$OUT/video-originals" "$OUT/uploads"
  chmod 777 "$OUT/media" "$OUT/video-originals" "$OUT/uploads" 2>/dev/null
  cat >"$ENVF" <<EOF
MOC_TAG=${MOC_TAG:-prod-test}
SITE_DOMAIN=127.0.0.1
NEXT_PUBLIC_SITE_URL=$BASE
SEO_INDEXABLE=false
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,api
CSRF_TRUSTED_ORIGINS=$BASE
DJANGO_SECRET_KEY=$secret
MFA_ENCRYPTION_KEY=$fernet
CMS_REVALIDATE_SECRET=$(rand 40)
TUSD_HOOK_SECRET=$(rand 40)
DATABASE_URL=postgres://moc:moc@postgres:5432/malay_online_classes_db
REDIS_PASSWORD=$pw
CACHE_URL=redis://:$pw@redis:6379/3
CELERY_BROKER_URL=redis://:$pw@redis:6379/4
EMAIL_URL=smtp+tls://smoke:smoke@smtp.invalid:587
DEFAULT_FROM_EMAIL=Malay Online Classes <no-reply@127.0.0.1>
CLOUDFLARED_TOKEN=smoke-test-never-used
MOC_MEDIA_DIR=$(hostpath "$OUT/media")
MOC_VIDEO_ORIGINALS_DIR=$(hostpath "$OUT/video-originals")
MOC_UPLOADS_DIR=$(hostpath "$OUT/uploads")
EOF
  chmod 600 "$ENVF"
  export MOC_PROD_ENV_FILE
  MOC_PROD_ENV_FILE="$(hostpath "$ENVF")"
}

start_stack() { # build (unless SMOKE_SKIP_BUILD=1), migrate, set up, start; prints seconds to healthy
  if [ "${SMOKE_SKIP_BUILD:-0}" != 1 ]; then
    echo "building prod-test images (slow the first time)"
    $DC build api worker-video web >"$OUT/build.log" 2>&1 || { tail -30 "$OUT/build.log"; echo "build failed"; exit 1; }
  fi
  $DC up -d --wait postgres redis >/dev/null 2>&1 || { echo "postgres/redis failed"; exit 1; }
  $DC run --rm --no-deps api python manage.py migrate --noinput >"$OUT/migrate.log" 2>&1 \
    || { tail -20 "$OUT/migrate.log"; echo "migrate failed"; exit 1; }
  $DC run --rm --no-deps api python manage.py setup_site >"$OUT/setup.log" 2>&1 \
    || { tail -20 "$OUT/setup.log"; echo "setup_site failed"; exit 1; }
  local t0=$SECONDS
  $DC up -d --wait >"$OUT/up.log" 2>&1 || { tail -30 "$OUT/up.log"; $DC ps; echo "stack did not become healthy"; exit 1; }
  echo $((SECONDS - t0))
}

full() {
  echo "PROD SMOKE (full) on $BASE"
  local healthy
  healthy="$(start_stack | tail -1)"
  echo "stack healthy after ${healthy}s (target <= 300s)"
  check "healthy within 5 minutes" '[ "$healthy" -le 300 ]'
  http_checks "$BASE"

  echo "maintenance page"
  $DC stop web >/dev/null 2>&1
  check "503 while web is down" '[ "$(status "$BASE/courses")" = 503 ]'
  check "bilingual maintenance page" 'curl -s "$BASE/courses" | grep -q "हम जल्द ही वापस आएँगे"'
  $DC start web >/dev/null 2>&1
  $DC up -d --wait web >/dev/null 2>&1

  echo "database outage (20 s)"
  local api_id
  api_id="$($DC ps -q api)"
  $DC stop postgres >/dev/null 2>&1
  sleep 3
  check "readiness reports the database down" '[ "$(status "$BASE/api/v1/health/")" != 200 ]'
  check "pages still answer without a router error" '[ "$(status "$BASE/courses")" != 502 ]'
  sleep 17
  $DC start postgres >/dev/null 2>&1
  $DC up -d --wait postgres >/dev/null 2>&1
  local recovered=1
  for _ in $(seq 1 30); do [ "$(status "$BASE/api/v1/health/")" = 200 ] && recovered=0 && break; sleep 2; done
  check "API recovers on its own" '[ "$recovered" = 0 ]'
  check "no container was restarted" '[ "$($DC ps -q api)" = "$api_id" ] && [ "$(docker inspect -f "{{.RestartCount}}" "$api_id")" = 0 ]'
}

unsafe() {
  echo "PROD SMOKE (--unsafe): each planted setting must stop the API"
  [ "${SMOKE_SKIP_BUILD:-0}" = 1 ] || $DC build api >"$OUT/build.log" 2>&1 || { echo "build failed"; exit 1; }
  local cases=(
    "DJANGO_DEBUG=true|DEBUG"
    "EMAIL_URL=smtp://mailpit:1025|EMAIL_URL"
    "ENABLE_DUMMY_SOCIAL=true|ENABLE_DUMMY_SOCIAL"
    "DJANGO_SECRET_KEY=short|SECRET_KEY"
    "CACHE_URL=redis://redis:6379/3|CACHE_URL"
  )
  local entry setting expect output
  for entry in "${cases[@]}"; do
    setting="${entry%%|*}"
    expect="${entry#*|}"
    cp "$ENVF" "$ENVF.ok"
    grep -v "^${setting%%=*}=" "$ENVF.ok" >"$ENVF"
    echo "$setting" >>"$ENVF"
    output="$($DC run --rm --no-deps api python manage.py check 2>&1)"
    local code=$?
    mv "$ENVF.ok" "$ENVF"
    check "refused: $setting" '[ "$code" != 0 ] && grep -q "$expect" <<<"$output"'
  done
  local missing missing_code
  missing="$(MOC_MEDIA_DIR=/nonexistent/moc-media $DC run --rm --no-deps api true 2>&1)"
  missing_code=$?
  check "refused: missing media folder" '[ "$missing_code" != 0 ]'
}

rollback() {
  echo "PROD SMOKE (--rollback)"
  start_stack >/dev/null
  for image in moc-api moc-api-video moc-web; do docker tag "$image:prod-test" "$image:prod-test-previous"; done
  # a newer release's migration in the database: the rollback must be refused
  $DC exec -T postgres psql -U moc -d malay_online_classes_db -qc \
    "insert into django_migrations(app, name, applied) values ('courses', '9999_newer_release', now())" >/dev/null
  local refused refused_code allowed_code
  refused="$(MOC_TAG=prod-test-previous $DC run --rm --no-deps api python manage.py migration_state --check-runnable 2>&1)"
  refused_code=$?
  check "refused while the database is ahead" '[ "$refused_code" != 0 ] && grep -q "9999_newer_release" <<<"$refused"'
  $DC exec -T postgres psql -U moc -d malay_online_classes_db -qc \
    "delete from django_migrations where name = '9999_newer_release'" >/dev/null
  MOC_TAG=prod-test-previous $DC run --rm --no-deps api python manage.py migration_state --check-runnable >/dev/null 2>&1
  allowed_code=$?
  check "allowed when migrations match" '[ "$allowed_code" = 0 ]'
  local t0=$SECONDS
  MOC_TAG=prod-test-previous $DC up -d --wait >/dev/null 2>&1
  local took=$((SECONDS - t0))
  echo "rolled back and healthy after ${took}s (target <= 120s)"
  check "healthy within 2 minutes" '[ "$took" -le 120 ] && [ "$(status "$BASE/api/v1/health/")" = 200 ]'
  for image in moc-api moc-api-video moc-web; do docker rmi "$image:prod-test-previous" >/dev/null 2>&1; done
}

rm -rf "$OUT"
mkdir -p "$OUT"
write_env
case "$MODE" in
  full) full ;;
  --unsafe) unsafe ;;
  --rollback) rollback ;;
  *) echo "usage: just prod-smoke [--unsafe | --rollback | --url URL]" >&2; exit 2 ;;
esac
echo
if [ "$FAILURES" -eq 0 ]; then echo "PROD SMOKE: PASS"; else echo "PROD SMOKE: FAIL ($FAILURES)"; fi
exit $((FAILURES > 0))

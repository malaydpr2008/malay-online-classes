#!/usr/bin/env bash
# Deploy gate (slice 014, home-cloud request R7): `just gate`.
# Checks the committed HEAD on a machine with only Docker (with compose), git and `just`:
#   1. clones HEAD into .gate/work (uncommitted changes are NOT tested: the gate checks a commit)
#   2. builds the pinned toolbox image (infra/docker/gate/Dockerfile)
#   3. starts throwaway Postgres + Redis (compose.ci.yml + compose.gate.yml), never the database hub
#   4. runs every step of scripts/gate/steps.sh in the toolbox; e2e starts the compose.ci.yml stack first
#   5. prints a summary and removes every container, volume and network it started
# Exit: 0 all passed · 1 a step failed · 2 setup error (Docker missing, clone or image build failed).
set -uo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "gate: run inside the repo" >&2; exit 2; }
cd "$ROOT"
command -v docker >/dev/null 2>&1 || { echo "gate: Docker is not installed" >&2; exit 2; }
docker compose version >/dev/null 2>&1 || { echo "gate: the Docker compose plugin is missing" >&2; exit 2; }

SHA="$(git rev-parse HEAD)"
OUT="$ROOT/.gate"
WORK="$OUT/work"
LOGS="$OUT/logs"
IMAGE="moc-gate:${SHA:0:12}"
SVC="docker compose -p moc-gate-svc -f infra/docker/compose.ci.yml -f infra/docker/compose.gate.yml"
START=$SECONDS
# E2E stack ports: 8080/8025 on the gate VM. On a PC that also runs a dev stack (WSL distros share a
# network), pick free ones: GATE_HTTP_PORT=18180 GATE_MAILPIT_PORT=18125 just gate
export CI_HTTP_PORT="${GATE_HTTP_PORT:-8080}"
export CI_MAILPIT_PORT="${GATE_MAILPIT_PORT:-8025}"
export CI_SITE_URL="http://127.0.0.1:$CI_HTTP_PORT"

# shellcheck source=scripts/gate/steps.sh
source "$ROOT/scripts/gate/steps.sh"

box() { # box <log file> <command>: run a command in the toolbox, in the clone, on the host network
  # BOX_DOCKER=1 also gives it the host's Docker socket (e2e only: specs run manage.py in the stack)
  local docker_sock=()
  [ "${BOX_DOCKER:-0}" = 1 ] && docker_sock=(-v /var/run/docker.sock:/var/run/docker.sock)
  docker run --rm --network host "${docker_sock[@]}" \
    -v "$WORK":/work -w /work \
    -v moc-gate-uv:/cache/uv -v moc-gate-pnpm:/cache/pnpm -v moc-gate-model:/cache/model \
    -e CI=true -e CI_GATE=1 \
    -e npm_config_store_dir=/cache/pnpm \
    -e DJANGO_SECRET_KEY=ci-only-not-secret-0123456789-abcdefghijklmnopqrstuvwxyz \
    -e DJANGO_ALLOWED_HOSTS=localhost \
    -e DATABASE_URL=postgres://moc:moc@127.0.0.1:15432/malay_online_classes_db \
    -e CACHE_URL=redis://127.0.0.1:16379/3 \
    -e CELERY_BROKER_URL=redis://127.0.0.1:16379/4 \
    -e REQUIRE_RAQM=true -e REQUIRE_SEARCH_MODEL=true -e SEARCH_MODEL_DIR=/cache/model/e5-small \
    -e CI_SITE_URL="$CI_SITE_URL" -e E2E_BASE_URL="$CI_SITE_URL" \
    -e MAILPIT_URL="http://127.0.0.1:$CI_MAILPIT_PORT" \
    -e E2E_COMPOSE_PROJECT=moc-gate-e2e \
    "$IMAGE" bash -c "$2" >>"$1" 2>&1
}

cleanup() {
  ( cd "$WORK" 2>/dev/null && eval "$GATE_E2E_DOWN" ) >/dev/null 2>&1
  ( cd "$WORK" 2>/dev/null && $SVC down -v --remove-orphans ) >/dev/null 2>&1
  # the toolbox runs as root, so the clone's build output is root-owned: remove it from a container
  [ -d "$WORK" ] && docker run --rm -v "$OUT":/out alpine:3.22 rm -rf /out/work >/dev/null 2>&1
  rm -rf "$WORK" 2>/dev/null
}
trap cleanup EXIT

fmt() { printf '%dm%02ds' $(($1 / 60)) $(($1 % 60)); }

echo "gate: checking $SHA"
cleanup
mkdir -p "$LOGS" && rm -f "$LOGS"/*.log
git clone --quiet --no-hardlinks "$ROOT" "$WORK" && git -C "$WORK" checkout --quiet "$SHA" \
  || { echo "gate: could not clone HEAD" >&2; exit 2; }

PW_VERSION="$(grep -A2 "'@playwright/test':" pnpm-lock.yaml | sed -n 's/ *version: *//p' | head -1)"
PNPM_VERSION="$(sed -n 's/.*"packageManager": *"pnpm@\([^"]*\)".*/\1/p' package.json)"
echo "gate: building the toolbox (Playwright $PW_VERSION, pnpm $PNPM_VERSION)"
docker build --progress=plain -t "$IMAGE" \
  --build-arg PLAYWRIGHT_VERSION="$PW_VERSION" --build-arg PNPM_VERSION="$PNPM_VERSION" \
  "$WORK/infra/docker/gate" >"$LOGS/setup.log" 2>&1 || { echo "gate: toolbox build failed (see $LOGS/setup.log)" >&2; exit 2; }

echo "gate: starting throwaway Postgres and Redis"
( cd "$WORK" && $SVC up -d --wait postgres redis ) >>"$LOGS/setup.log" 2>&1 \
  || { echo "gate: services failed to start (see $LOGS/setup.log)" >&2; exit 2; }

echo "gate: installing dependencies and the search model"
box "$LOGS/setup.log" "(cd apps/api && uv sync --frozen --group dev) && pnpm install --frozen-lockfile && sh apps/api/search/fetch_model.sh /cache/model/e5-small" \
  || { echo "gate: dependency install failed (see $LOGS/setup.log)" >&2; exit 2; }

declare -a NAMES RESULTS TIMES
failed=0
build_ok=1
for entry in "${GATE_STEPS[@]}"; do
  name="${entry%%|*}"
  cmd="${entry#*|}"
  log="$LOGS/$name.log"
  t0=$SECONDS
  result=PASS
  if [ "$name" = e2e ]; then
    if [ "$build_ok" -eq 0 ]; then
      result=SKIP
    else
      echo "gate: e2e (starting the CI stack; this is the slow step)"
      if ( cd "$WORK" && APP_VERSION="$SHA" eval "$GATE_E2E_UP" ) >>"$log" 2>&1 && BOX_DOCKER=1 box "$log" "$cmd"; then
        result=PASS
      else
        result=FAIL
        ( cd "$WORK" && eval "$GATE_E2E_LOGS" ) >>"$log" 2>&1
      fi
      ( cd "$WORK" && eval "$GATE_E2E_DOWN" ) >>"$log" 2>&1
    fi
  else
    echo "gate: $name"
    box "$log" "$cmd" || result=FAIL
  fi
  [ "$result" = FAIL ] && failed=1
  [ "$name" = web-build ] && [ "$result" = FAIL ] && build_ok=0
  NAMES+=("$name"); RESULTS+=("$result"); TIMES+=($((SECONDS - t0)))
done

overall=PASS; [ "$failed" -eq 1 ] && overall=FAIL
echo
echo "GATE $SHA $overall  total $(fmt $((SECONDS - START)))"
for i in "${!NAMES[@]}"; do
  note=""
  [ "${RESULTS[$i]}" = FAIL ] && note="   (see .gate/logs/${NAMES[$i]}.log)"
  printf '  %-4s  %-16s %8s%s\n' "${RESULTS[$i]}" "${NAMES[$i]}" "$(fmt "${TIMES[$i]}")" "$note"
done
exit "$failed"

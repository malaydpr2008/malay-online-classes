#!/usr/bin/env sh
# Validate the production router in both video modes (slice 014, FR-017). Used by the CI contract job and the
# deploy gate. Uses a local `caddy` when present (the gate toolbox), otherwise the same image compose runs.
set -eu
dir="$(cd "$(dirname "$0")/../infra/docker/caddy" && pwd)"
for mode in refuse serve; do
  if command -v caddy >/dev/null 2>&1; then
    MOC_SELF_HOSTED_VIDEO="$mode" caddy validate --config "$dir/Caddyfile.prod" --adapter caddyfile
  else
    docker run --rm -e MOC_SELF_HOSTED_VIDEO="$mode" -v "$dir:/etc/caddy:ro" caddy:2-alpine \
      caddy validate --config /etc/caddy/Caddyfile.prod --adapter caddyfile
  fi >/dev/null 2>&1 || {
    echo "router: Caddyfile.prod is invalid with MOC_SELF_HOSTED_VIDEO=$mode" >&2
    exit 1
  }
done
echo "router: Caddyfile.prod is valid (refuse and serve)"

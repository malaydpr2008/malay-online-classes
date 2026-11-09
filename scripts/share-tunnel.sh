#!/usr/bin/env bash
# External share/SEO checks (slice 008, research R14).
#   just share-tunnel        start a Cloudflare quick tunnel, then the CI stack built for its URL
#   just share-tunnel down   stop everything and remove the stack's data
# The site is public only while this runs. The URL is random (*.trycloudflare.com) and needs no account.
set -euo pipefail
cd "$(dirname "$0")/.."

dc() { docker compose -p moc-ci -f infra/docker/compose.ci.yml --profile tunnel "$@"; }

if [ "${1:-up}" = "down" ]; then
  dc down -v
  echo "tunnel closed; the CI stack and its data are removed"
  exit 0
fi

dc up -d tunnel
url=""
for _ in $(seq 1 60); do
  url=$(dc logs tunnel 2>&1 | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | head -1 || true)
  [ -n "$url" ] && break
  sleep 2
done
if [ -z "$url" ]; then
  echo "share-tunnel: no tunnel URL after 2 minutes (see: docker compose -p moc-ci logs tunnel)" >&2
  exit 1
fi
echo "tunnel: $url"

# The web image bakes the site URL and the indexing switch in at build time.
CI_SITE_URL="$url" CI_SEO_INDEXABLE=true CI_EXTRA_HOSTS=",.trycloudflare.com" CI_HTTP_PORT="${CI_HTTP_PORT:-8090}" CI_MAILPIT_PORT="${CI_MAILPIT_PORT:-8026}" \
  dc up -d --build --wait

cat <<EOF

Public until \`just share-tunnel down\`:
  $url/courses/algebra-basics
  $url/hi/courses/algebra-basics
  $url/courses/shapes-on-video/shapes-video
  $url/masterclass/thinking-with-shapes
  $url/paths/first-steps
  $url/answers/demo-q01
  $url/legal/privacy
  $url/

Check each in:
  Facebook Sharing Debugger  https://developers.facebook.com/tools/debug/
  Rich Results test          https://search.google.com/test/rich-results
  WhatsApp                   paste the link into a chat
Record the results in specs/008-sharing-seo/validation.md.
EOF

#!/usr/bin/env bash
# Backup performance check for when GitHub Actions can't run: real-throttling LCP and script size, for a
# base commit and the working tree, on this one machine against one seeded API. Windows numbers don't match
# CI's, so read the difference between the columns. Identical code differed by about 190 ms on one page (2026-11-05)
# and results jump in steps: treat gaps under 400 ms as noise. Usage: scripts/lcp-compare.sh [base-ref] (default: main)
set -u
BASE_REF="${1:-main}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TREE="$(dirname "$REPO")/lcp-compare-base"
# The course and lesson are where slice 006's like button and discussion sit (006 research R17).
# /answers and a Question page are slice 007's (on a base without them they show "coming soon" or 404).
# /donate is slice 009's (a coming-soon page on older bases). The two searches are slice 010's.
PAGES="/ /hi /courses /hi/courses /courses/algebra-basics /courses/algebra-basics/what-is-a-variable /answers /answers/demo-q01 /donate /search?q=algebra /courses?q=python"
COMPOSE="docker compose -p moc-ci -f $REPO/infra/docker/compose.ci.yml"
export CI_HTTP_PORT=8090 CI_MAILPIT_PORT=8026 CI_SITE_URL=http://127.0.0.1:8090
export API_INTERNAL_URL=http://127.0.0.1:8090 MEDIA_ORIGIN=http://127.0.0.1:8090 NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100

summary() {
  MSYS_NO_PATHCONV=1 python -c '
import glob, json, statistics, sys
rows = []
for name in glob.glob(".lighthouseci/lhr-*.json"):
    audits = json.load(open(name, encoding="utf-8"))["audits"]
    items = audits["resource-summary"]["details"]["items"]
    script = next(i for i in items if i["resourceType"] == "script")
    rows.append((audits["largest-contentful-paint"]["numericValue"], script["transferSize"]))
if rows:
    print("%-12s %-12s LCP median %5d ms  scripts %d B" % (sys.argv[1], sys.argv[2], statistics.median(r[0] for r in rows), rows[0][1]))
else:
    print(sys.argv[1], sys.argv[2], "NO RESULT")
' "$1" "$2"
}

measure() {
  cd "$2/apps/web" || exit 1
  pnpm build >/dev/null 2>&1 || { echo "$1: BUILD FAILED"; return 1; }
  for page in $PAGES; do
    rm -rf .lighthouseci .lighthouseci-lcp
    pnpm exec lhci autorun --config=./lighthouserc.lcp.json --collect.url="http://127.0.0.1:3100$page" >/dev/null 2>&1
    summary "$1" "$page"
  done
}

cleanup() {
  cd "$REPO" || return
  git worktree remove --force "$TREE" >/dev/null 2>&1
  rm -rf "$TREE"
  git worktree prune
  $COMPOSE down -v >/dev/null 2>&1
}
trap cleanup EXIT

$COMPOSE up -d --build --wait >/dev/null 2>&1 || { echo "CI stack failed to start"; exit 1; }
git -C "$REPO" worktree add --detach "$TREE" "$BASE_REF" >/dev/null 2>&1 || { echo "no such ref: $BASE_REF"; exit 1; }
(cd "$TREE" && pnpm install --frozen-lockfile --prefer-offline >/dev/null 2>&1)

echo "Limits on CI: LCP 2000 ms, scripts 153600 B"
measure "$BASE_REF" "$TREE"
measure "this-tree" "$REPO"

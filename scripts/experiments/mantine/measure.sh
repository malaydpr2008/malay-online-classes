#!/usr/bin/env bash
# Mantine on the public site: what would it cost? (slice 016 research R8, contracts/mantine-measurement.md)
# Builds the base and three variants in a throwaway worktree (the repo and apps/web/package.json stay untouched),
# then runs Lighthouse with real throttling (apps/web/lighthouserc.lcp.json) on / and /hi against the CI stack.
# Numbers of record come from the CI stack on Linux (the dev PC's `moc-ci` WSL distro or the gate toolbox).
# Usage: scripts/experiments/mantine/measure.sh [runs]   (or `just mantine-measure [runs]`; default 5)
set -u
RUNS="${1:-5}"
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
HERE="$REPO/scripts/experiments/mantine"
TREE="$(dirname "$REPO")/mantine-measure-tree"
OUT="$REPO/.verify/mantine-measure.tsv"
# Exact versions, current stable when this was written (2026-11-28). Change them only with a new measurement.
MANTINE_VERSION="9.8.2"
PAGES="/ /hi"
COMPOSE="docker compose -p moc-ci -f $REPO/infra/docker/compose.ci.yml"
export CI_HTTP_PORT=8090 CI_MAILPIT_PORT=8026 CI_SITE_URL=http://127.0.0.1:8090
export API_INTERNAL_URL=http://127.0.0.1:8090 MEDIA_ORIGIN=http://127.0.0.1:8090 NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100
export SEO_INDEXABLE=true

# The CI stack is the measurement of record: refuse anywhere else (Windows, a machine without Docker).
case "$(uname -s)" in Linux) ;; *) echo "mantine-measure: run it on Linux with the CI stack (moc-ci WSL or the gate toolbox)" >&2; exit 2 ;; esac
command -v docker >/dev/null 2>&1 || { echo "mantine-measure: needs Docker for the CI stack (compose.ci.yml)" >&2; exit 2; }
[[ "$RUNS" =~ ^[0-9]+$ ]] && ((RUNS > 0)) || { echo "mantine-measure: runs must be a positive number" >&2; exit 2; }

summary() { # variant page → one TSV row from the Lighthouse reports in .lighthouseci/
  python3 - "$1" "$2" "$RUNS" <<'PY'
import glob, json, statistics, sys
variant, page, runs = sys.argv[1:4]
lcp, cls, script, style = [], [], None, None
for name in glob.glob(".lighthouseci/lhr-*.json"):
    audits = json.load(open(name, encoding="utf-8"))["audits"]
    items = {i["resourceType"]: i["transferSize"] for i in audits["resource-summary"]["details"]["items"]}
    lcp.append(audits["largest-contentful-paint"]["numericValue"])
    cls.append(audits["cumulative-layout-shift"]["numericValue"])
    script, style = items.get("script", 0), items.get("stylesheet", 0)
if lcp:
    print(f"{variant}\t{page}\t{script}\t{style}\t{statistics.median(lcp):.0f}\t{max(cls):.3f}\t{len(lcp)}")
else:
    print(f"{variant}\t{page}\tNO RESULT\t\t\t\t0")
PY
}

measure() { # variant
  cd "$TREE/apps/web" || exit 1
  pnpm build >/dev/null 2>&1 || pnpm build >/dev/null 2>&1 || { printf '%s\tBUILD FAILED\n' "$1" | tee -a "$OUT"; return 1; }
  for page in $PAGES; do
    rm -rf .lighthouseci .lighthouseci-lcp
    pnpm exec lhci autorun --config=./lighthouserc.lcp.json --collect.numberOfRuns="$RUNS" \
      --collect.url="http://127.0.0.1:3100$page" >/dev/null 2>&1
    summary "$1" "$page" | tee -a "$OUT"
  done
}

reset_tree() { # back to HEAD with no Mantine, before each variant
  git -C "$TREE" checkout -q -- . && git -C "$TREE" clean -qfd -e node_modules
  (cd "$TREE" && pnpm install --frozen-lockfile --prefer-offline >/dev/null 2>&1)
}

cleanup() {
  cd "$REPO" || return
  git worktree remove --force "$TREE" >/dev/null 2>&1
  rm -rf "$TREE"
  git worktree prune
  $COMPOSE down -v >/dev/null 2>&1
}
trap cleanup EXIT

$COMPOSE up -d --build --wait >/dev/null 2>&1 || { echo "mantine-measure: the CI stack failed to start" >&2; exit 1; }
git -C "$REPO" worktree add --detach "$TREE" HEAD >/dev/null 2>&1 || { echo "mantine-measure: no worktree" >&2; exit 1; }
mkdir -p "$(dirname "$OUT")"
printf 'variant\tpage\tscript_B\tstyle_B\tlcp_median_ms\tcls_max\truns\n' | tee "$OUT"
echo "# $(date -u +%FT%TZ) commit $(git -C "$REPO" rev-parse --short HEAD) mantine $MANTINE_VERSION runs $RUNS" >&2

reset_tree
measure base
for variant in a b c; do
  reset_tree
  (cd "$TREE/apps/web" && pnpm add "@mantine/core@$MANTINE_VERSION" "@mantine/hooks@$MANTINE_VERSION" >/dev/null 2>&1) ||
    { printf '%s\tINSTALL FAILED\n' "${variant^^}" | tee -a "$OUT"; continue; }
  git -C "$TREE" apply "$HERE/variant-$variant.patch" ||
    { printf '%s\tPATCH FAILED\n' "${variant^^}" | tee -a "$OUT"; continue; }
  measure "${variant^^}"
done
echo "Home budget on CI: scripts 153600 B, LCP 2000 ms, CLS 0.1. Written to $OUT" >&2

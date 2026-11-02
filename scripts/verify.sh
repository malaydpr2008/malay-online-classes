#!/usr/bin/env bash
# One command for "is this branch shippable?" with a short summary instead of full logs.
#
#   just verify               # ci (lint, types, tests, i18n, migrations, build, client drift) + e2e-ci
#   just verify --fast        # ci only
#   just verify --lighthouse  # + Lighthouse numbers (/ and /hi). ADVISORY ONLY: Windows builds chunk JS
#                             # differently (~+3.5 KB) and score lower; CI's Linux Lighthouse job is the gate.
#
# Full logs: .verify/<step>.log (git-ignored). Read a log only when its excerpt isn't enough.
set -uo pipefail
cd "$(dirname "$0")/.."

FAST=0 LIGHTHOUSE=0
for arg in "$@"; do
  case "$arg" in
    --fast) FAST=1 ;;
    --lighthouse) LIGHTHOUSE=1 ;;
    *) echo "unknown option: $arg (use --fast or --lighthouse)" >&2; exit 2 ;;
  esac
done

LOGS=.verify
mkdir -p "$LOGS"
FAILED=0

strip() { sed -E 's/\x1b\[[0-9;]*m//g' | tr -d '\r'; }

# Prints the lines worth reading from a failed step's log (at most ~40).
excerpt() {
  local log=$1
  {
    # pytest / ruff / mypy / eslint / tsc / vitest
    grep -E "^(FAILED|ERROR) |^E  +|error TS[0-9]+|: error:|^\s+[0-9]+:[0-9]+\s+error|✗|× |FAIL |would reformat|Found [0-9]+ error|is stale|No changes detected|Migrations for" "$log"
    # Playwright: numbered failures and their first error line
    grep -E "^\s+[0-9]+\) \[|^\s+(Error|TimeoutError|TypeError):|Expected:|Received:|^\s+[0-9]+ (failed|flaky|passed)" "$log"
    # Lighthouse assertions
    grep -E "failure for|found:|all values" "$log"
  } | strip | awk '!seen[$0]++' | head -40
  echo "  … full log: $log"
}

run_step() {
  local name=$1; shift
  local log="$LOGS/$name.log" start=$SECONDS
  printf '%-11s … ' "$name"
  if "$@" >"$log" 2>&1; then
    printf 'PASS (%ss)\n' $((SECONDS - start))
    return 0
  fi
  printf 'FAIL (%ss)\n' $((SECONDS - start))
  excerpt "$log"
  FAILED=1
  return 1
}

run_step ci just ci || { echo "verify: FAILED at ci (later steps skipped)"; exit 1; }

if [ "$FAST" = 0 ]; then
  if run_step e2e just e2e-ci; then
    grep -E "^\s+[0-9]+ (passed|skipped|flaky)" "$LOGS/e2e.log" | strip | sed 's/^ */  /'
  fi
fi

if [ "$LIGHTHOUSE" = 1 ]; then
  # Simulated throttling is CPU-sensitive: pause the dev stack (if running) for honest numbers.
  paused=$(docker ps --format '{{.Names}}' 2>/dev/null | grep -E '^moc-(web|api|worker|beat)-1$' | tr '\n' ' ')
  [ -n "$paused" ] && docker pause $paused >/dev/null
  trap '[ -n "$paused" ] && docker unpause $paused >/dev/null' EXIT
  lighthouse() {
    NEXT_PUBLIC_SITE_URL=http://127.0.0.1:3100 pnpm --filter web build || return 1
    local ok=0
    rm -rf "$LOGS/lh" && mkdir -p "$LOGS/lh"
    for path in / /hi; do
      (cd apps/web && pnpm exec lhci autorun --collect.url="http://127.0.0.1:3100$path") || ok=1
      cp apps/web/.lighthouseci/lhr-*.json "$LOGS/lh/" 2>/dev/null  # autorun clears its folder each time
      (cd apps/web && pnpm exec lhci autorun --config=./lighthouserc.lcp.json --collect.url="http://127.0.0.1:3100$path") || ok=1
    done
    return $ok
  }
  # advisory: report, never fail (see header)
  start=$SECONDS
  if lighthouse >"$LOGS/lighthouse.log" 2>&1; then
    printf '%-11s … PASS (%ss)
' lighthouse $((SECONDS - start))
  else
    printf '%-11s … WARN (%ss, advisory: CI on Linux decides)
' lighthouse $((SECONDS - start))
    grep -E "failure for|found:" "$LOGS/lighthouse.log" | strip | sed 's/^ */    /' | head -12
  fi
  node -e '
    const fs = require("fs"), dir = ".verify/lh";
    const runs = fs.readdirSync(dir).filter(f => /^lhr-.*\.json$/.test(f))
      .map(f => JSON.parse(fs.readFileSync(`${dir}/${f}`, "utf8")));
    const byUrl = {};
    for (const r of runs) (byUrl[r.finalUrl] ??= []).push(r);
    for (const [url, rs] of Object.entries(byUrl)) {
      const med = xs => xs.sort((a, b) => a - b)[Math.floor(xs.length / 2)];
      const a = k => rs.map(r => r.audits[k].numericValue);
      const js = rs[0].audits["resource-summary"].details.items.find(i => i.resourceType === "script").transferSize;
      console.log(`  ${new URL(url).pathname.padEnd(4)} perf ${med(rs.map(r => r.categories.performance.score))}` +
        ` · a11y ${med(rs.map(r => r.categories.accessibility.score))} · JS ${js} B (budget 153600)` +
        ` · CLS ${med(a("cumulative-layout-shift")).toFixed(3)} · simulated LCP ${Math.round(med(a("largest-contentful-paint")))} ms`);
    }' 2>/dev/null || true
fi

[ "$FAILED" = 0 ] && echo "verify: ALL PASSED" || { echo "verify: FAILED"; exit 1; }

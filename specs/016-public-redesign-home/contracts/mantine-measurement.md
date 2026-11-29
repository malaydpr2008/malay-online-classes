# Contract: Mantine measurement and ADR-0015 (Slice 016)

## Command

`just mantine-measure [runs=5]` → `bash scripts/experiments/mantine/measure.sh`. Runs on the CI stack (Linux: the
`moc-ci` WSL distro or the gate toolbox); refuses to run without it, like `scripts/lcp-compare.sh`.

Steps:
1. Create a throwaway worktree of `HEAD` outside the repo; the working tree and `apps/web/package.json` stay untouched.
2. Build and measure the base (no Mantine).
3. For each variant A, B, C (research R8): install the exact versions pinned in the script, apply
   `scripts/experiments/mantine/variant-{a,b,c}.patch`, build, measure.
4. Remove the worktree.

Per variant and page (`/`, `/hi`): Lighthouse with real throttling (`lighthouserc.lcp.json`), `runs` runs. Output, one
row each, also written to `.verify/mantine-measure.tsv`:

```
variant  page  script_B  style_B  lcp_median_ms  cls_max  runs
base     /     153563    …        …              …        5
A        /     …
```

`script_B` and `style_B` are transfer sizes from `resource-summary` (`script`, `stylesheet`), the same measure the home
budget uses (`lighthouserc.json`: script ≤ 153,600 B).

## ADR-0015 "Mantine on the public site" (`docs/adr/0015-mantine-public-site.md`)

Status **Proposed** until the Owner decides. Sections:
1. Context: owner decision of 2026-11-15; budget and current usage.
2. Measurements: the table above (date, commit, Mantine version, runs), how to reproduce.
3. Options A, B, C: bytes over budget, LCP and CLS change, what each allows (which routes can use Mantine components).
4. Recommendation and the proposed home budget (bytes) that goes with it.
5. Consequences: what the adoption slice must do (provider placement, theme mapping to `tokens.css`, AA contrast test,
   CSP unchanged).

## Guard

`apps/web/tests/unit/no-mantine.test.ts` fails if `apps/web/package.json` lists `@mantine/*` or any source file
imports it, until the adoption slice deletes the test (FR-022).

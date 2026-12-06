# Validation Record: Editor comfort (Slice 018b)

## Budgets · before

- Home JS, measured side by side on 2026-12-06 (T001, T024): the branch's CI stack (`just shots-up`) and `main`'s
  web image (`00353c9e`, same build args, beside the same API), `node scripts/home-js.mjs` (gzip of every
  `<script src>`): **main 189,334 B, branch 189,334 B (8 scripts each), identical** for `/` and `/hi`. The staff
  links are server HTML and the inline shell script, so no script file changed. (This script's gzip is not
  Lighthouse's transfer size, which CI gates at 153,600 B; only the comparison counts here.)
- `main` CI run 47650517045 (`00353c9e`, docs only): Lighthouse `hi` (performance 0.85) and `catalog-hi` (0.78,
  LCP 3,087 ms simulated) failed the 0.9 score gate; no code changed since the green run 47625186630, so this is
  runner timing. The failed jobs were rerun on 2026-12-06 and passed (run green, so `main` stays deployable).

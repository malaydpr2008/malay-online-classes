# Validation: Public Redesign & Home Page (Slice 016)

## Where this was checked (2026-11-28)

The slice was built on the owner's Linux laptop, not the Windows dev PC. It has no Docker, so there is no CI stack
(Caddy, Redis, worker-video, Mailpit). A local toolchain was set up under `~/.local` (uv + Python 3.13, Node 24 +
pnpm 12, `just`, Playwright Chromium) with a private Postgres 17 + pgvector cluster on port 55432
(`~/.config/moc-local.env`). The API ran as `runserver` with `config.settings.test`; the web as a production build
(`next build` + `next start`) against it.

| Check | Result |
|---|---|
| `makemigrations --check` | clean (institute 0001–0002; StreamField alters in cms 0014, courses 0013, donations 0006, qa 0006) |
| `gen-client` | regenerated, committed, no diff afterwards |
| ruff, ruff format, mypy (503 files) | clean |
| pytest, slice files (institute, cms seed/site/blocks/links, sharing, setup_site) | 144 passed |
| pytest, full suite | **1,590 passed**, 10 skipped, 0 failed (22 min, one process) |
| ESLint, Prettier, tsc, i18n check | clean |
| Vitest | 459 passed (41 files) |
| E2E, desktop Chromium, `--workers=2` | slice specs all pass: `home-band`, `footer-institute`, `institute-links`, `donations-placement`, `cms-home`, `cms-blocks`, `shell`, 404 in `cms-pages` |

**E2E not runnable here (environment, not regressions):** `cms-pages` content flows call `docker compose exec`;
`donate.spec` "I donated" posts from the browser to `/api`, which needs Caddy in front (CLAUDE.md); the masterclass
prompt needs `seed_videos`. Mobile WebKit was not installed. All of these are owed to CI.

## Performance

**Home scripts, local production build (gzip of every script the page loads, `scripts/home-js.mjs`).** Windows and
this laptop don't match CI, so read the difference between columns, measured the same way on the same machine:

| Page | `main` (`58975d1`) | This branch | Change |
|---|---|---|---|
| `/` | 189,389 B | 189,241 B | −148 B |
| `/hi` | 189,389 B | 189,241 B | −148 B |
| `/courses` | 189,389 B | 189,241 B | −148 B |

No new client component, provider, dependency or shell-script handler reached the home page (research R11); the
Next.js 16.4.6 security patch accounts for the small drop. LCP and CLS with real throttling are **owed to CI**
(`just lighthouse` / the Lighthouse job): `lcp-compare` needs the CI stack.

**Mantine (US5), advisory only.** Script bytes as above: variant A `/` +15,331 B; B and C `/` +0 B; `/me` +22.6 KB
for all three. On the CI stack (`moc-ci`, 2026-11-30, `ea68271`, 5 runs): base 152,824 B; A 168,584 B (over the
153,600 B budget); B 152,830 B with LCP +~240 ms; C 152,830 B, LCP unchanged. The Owner chose shadcn/ui instead
(ADR-0015, accepted 2026-12-02).

## Known issues and decisions

- **Fixes found by running the code:** `HomePage.subpage_types` now lists `InstitutePage`; `seed_cms` refreshes the
  home after adding `/institute` under it (stale tree fields broke the next `add_child`); a CTA banner leaves
  hidden buttons out of its API value (a draft page link was `null` in `buttons` and would crash the web).
- **Additions beyond the task list:** empty block sections take no space (`section[data-block]:has(> div:empty)`);
  `BlockFrame` sets `data-spacing` and consecutive unspaced accent sections keep an even gap; path showcase may be
  empty (the default home places it before any path exists).
- **Older menus and footers:** `seed_cms` turns the URL `/institute` into the page link (it was the "coming soon"
  page; now a 404 until published). Checked on a real pre-slice database: "Linked the institute page in 4 menu(s)
  and footer(s)."
- **Next.js 16.4.3 → 16.4.6** (security advisory), at the owner's request. Dependabot PR #49 carries the same bump
  among others. The upgrade tool's optional `experimental.agentUpgrade` config flag and its telemetry report were
  not applied.
- **Hindi texts** (band, partner record, Menu label) are first drafts for the owner to review in the CMS.

## CI

**This slice merged on the backup gate, not green CI.** PR #52 (`full-ci`) was pushed on 2026-11-28; its run
`46128001635` stayed queued because the self-hosted runner `dev-pc` was offline (the owner's PC was off). Per
CLAUDE.md the backup gate was used:

- `just verify --fast` (= `just ci`): **ALL PASSED** (1,284 s): API 1,590 passed, web 459, lint, types, i18n,
  client up to date. Local E2E as in the table above.
- `lcp-compare` without Docker (same steps on this laptop: `origin/main` vs this tree, one local API, Lighthouse real
  throttling with `lighthouserc.lcp.json`, median of 3, Chromium 1248):

| Page | LCP `main` | LCP 016 | Scripts `main` | Scripts 016 | CLS 016 |
|---|---|---|---|---|---|
| `/` | 856 ms | 871 ms | 152,613 B | **152,458 B** | 0.003 |
| `/hi` | 913 ms | 860 ms | 152,613 B | 152,458 B | 0.003 |
| `/courses` | 828 ms | 838 ms | 152,613 B | 152,458 B | 0.006 |
| last lesson of `algebra-basics` | 835 ms | 841 ms | 186,188 B | 186,048 B | 0.000 |

Scripts stay under the 153,600 B home budget and drop 155 B; LCP differences are within noise (< 400 ms); CLS ≤ 0.1.

**Full CI, owed on `main` (2026-11-28/29).** PR #52's run `46135280085` came back when `dev-pc` did: API (rerun after a
runner dropout), Web and Contract green; all 11 Lighthouse gates passed (the jobs went red only at **Upload reports**,
artifact quota, fixed by #54: 7-day retention, uploads never fail a job). E2E found four real failures, fixed in **#55**:

| Failure | Fix |
|---|---|
| `share.spec` ×2: the footer's "WhatsApp · +91 …" link also matched `name: "WhatsApp"` | scoped to the share sheet |
| `donations-placement` (mobile WebKit, 360 px): the iOS app list made the strip 464 px vs a 308 px card (FR-015) | the compact strip's iOS button opens `/donate` (owner's choice); 295.75 px measured as iPhone 13 |
| `donations-placement` (mobile WebKit): `mouse.wheel` unsupported | `window.scrollBy` |

PR #55's run `46179746978` (`full-ci`): **all 16 checks green** — API, Web, Contract, E2E (174 + 307 passed, 149
skipped by design), 11 Lighthouse legs (masterclass rerun after a runner dropout). The tree merged to `main` as `34cabc0`.

**Runner note:** the API job grew from 22 min to 30–35 min over one day on `dev-pc` (one run hit the 35 min limit;
raised to 45 min in #55), and the runner dropped mid-job three times. The PC, not the suite: restart the `moc-ci` WSL
distro and prune Docker when it slows.

**Still owed:** nothing. T028 done 2026-12-02 (ADR-0015: shadcn/ui, accepted).

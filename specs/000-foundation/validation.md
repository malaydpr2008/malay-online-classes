# Validation Record: Foundation (Slice 000)

## Summary: success criteria (final, 2026-11-02)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 README only → working environment | < 15 min | Fresh GitHub clone, README steps 1–8: **95 s** with Docker's layer cache warm. Without that cache, image builds take about 8 min (455–478 s observed after dependency changes), so still < 15 min | ✅ |
| SC-002 warm start / reload | < 2 min / < 5 s | `dev-up` **37–46 s**; reload web **0.5–1.0 s**, API **2.1 s** | ✅ |
| SC-003 Lighthouse ≥ 90 in all categories, en + hi | ≥ 90 | CI runner: performance 91–98, accessibility 100, best practices 96, CLS 0, LCP 0.9–1.1 s. **SEO 66**: only `is-crawlable`, because the dev placeholder `robots.txt` blocks crawlers. Real robots and sitemap are slice 008, so asserted as a warning until then | ⚠️ SEO deferred to 008 |
| SC-004 en/hi completeness | 0 gaps | `check-i18n`: identical keys; enforced in CI | ✅ |
| SC-005 CI run | < 10 min, green | **9 min 36 s**, all 4 jobs green | ✅ (tight) |
| SC-006 deliberate errors caught | 100% | **5/5** (types, test, client drift, missing migration, missing hi key) caught by the matching check; style errors blocked by pre-commit and CI ruff/ESLint | ✅ |
| SC-007 360 px usable | no horizontal scroll, targets ≥ 44 px | Playwright mobile project asserts both | ✅ |

**Constitution re-check (after implementation):**
- **I:** health in OpenAPI; web uses only `@moc/api-client`.
- **II:** delivered per spec and tasks with validation.
- **III:** tests first per story; CI gate.
- **IV:** en/hi complete.
- **V:** tokens, AA, budgets enforced.
- **VI:** `.env` blocked; least-privilege DB role; prod guard; internal endpoints blocked.
- **VII:** reproducible compose and bootstrap.
- **VIII:** no extra frameworks; badge stripped from production.
- **IX:** `just` recipes and skills.

**PASS**, no exceptions.


Results of the [quickstart.md](quickstart.md) checks. Environment: Windows 11 PC, Docker Desktop
(Compose v5.3), central database hub (`postgres` pgvector/pg17 and `redis` 7 on `shared_data_net`).

## US1: one-command environment (validated 2026-11-02)

| Check | Result | Status |
|---|---|---|
| `just db-bootstrap` | `shared_data_net ok · role malay_online_classes_user ok · db malay_online_classes_db ok · extensions: vector pg_trgm unaccent ok`; a re-run changes nothing | ✅ |
| Cold `just dev-up` (first image build) | Not cleanly timed. The first two runs also hit two bugs, fixed since: `.next` volume permissions and the Caddy healthcheck using IPv6 `localhost`. Image builds took about 3–4 min of the 421 s first run. Re-measure on the next fresh clone (T070) | ⚠️ |
| Warm `just dev-up` | **37 s** and 46 s (target < 2 min) | ✅ |
| `GET /api/v1/health/` via the router | HTTP 200 `ok`; database 8–10 ms, cache 10–12 ms, worker 31 ms after the `limit=1` ping fix | ✅ |
| `GET /api/v1/health/live/` | HTTP 200 `{"status":"ok"}` | ✅ |
| Web reload after an edit | **0.5–1.0 s** (5 runs) with the webpack dev server polling every 300 ms (target < 5 s). Turbopack polling measured about 40 s and was rejected (research R3) | ✅ |
| API reload after an edit | **2.1 s** (Django StatReloader) | ✅ |
| Redis disconnected from `shared_data_net` | HTTP 503 `degraded`, `cache: fail`, `worker: fail` (the broker is Redis), `database: ok`; response in 1.5 s; liveness still 200; recovers automatically on reconnect | ✅ |
| Postgres disconnected | HTTP 503 `down`, `database: fail`; recovers on reconnect | ✅ |
| `just dev-down` | All `moc-*` containers removed; hub `postgres` and `redis` still up and healthy | ✅ |
| Stack-not-running guard | `just migrate` with the stack down → `environment not running — run "just dev-up" first`, exit 1 | ✅ |
| `just migrate` / `just seed` | Migrations applied; dev superuser created (idempotent) | ✅ |
| Internal hook through the router | `POST /api/v1/internal/uploads/hook/` → 404 (blocked by Caddy) | ✅ |
| tus endpoint | `OPTIONS /uploads/` → 200, `Tus-Version: 1.0.0` | ✅ |
| Production settings guard | `config.settings.prod` with `DJANGO_DEBUG=true` → `ImproperlyConfigured: Unsafe production settings` | ✅ |
| Dev stack RAM at idle | about 1.1 GB total (web 760 MB, worker 150 MB, api 120 MB, beat 66 MB, caddy 14 MB, tusd 9 MB); target < 3 GB | ✅ |
| API test suite | 42 passed (user model, health contract, prod settings guard, heartbeat, upload hook) | ✅ |

### Fixes made during validation
- The host DB URL uses `127.0.0.1`, not `localhost`. On Windows, `localhost` tries IPv6 `::1` first and costs about 5 s per connection.
- The web dev image pre-creates `.next` owned by `node`, so its anonymous volume is writable.
- The Caddy healthcheck uses `127.0.0.1`, because Alpine resolves `localhost` to IPv6.
- The worker health ping uses `limit=1`, which brought latency from about 1 s to about 30 ms.
- Web dev uses the polling webpack dev server on Windows (see research R3).

### Open items
- Lint config (ruff line length, import order) is in US4, T057. 24 style findings at line length 100 are pending.

## US2: branded bilingual site shell (validated 2026-11-02)

Run against a production build (`next build` + `next start` on :3100). Running the E2E suite against
the dev server is flaky by nature: it full-reloads while compiling pages under parallel load.

| Check | Result | Status |
|---|---|---|
| Unit tests (Vitest) | 34 passed: i18n parity script, token contrast (AA in both themes, 23 pairs), shell components | ✅ |
| `node scripts/check-i18n.mjs` | en and hi keys identical | ✅ |
| `tsc --noEmit` | clean | ✅ |
| Playwright E2E (desktop Chromium + mobile WebKit at 360 px) | **29 passed**, 3 skipped by design (desktop-only or mobile-only checks); stable over 3 consecutive runs | ✅ |
| └ locales | `/` → en, `/hi` → hi with Devanagari; toggle keeps the path; cookie remembered; only `/` redirects; Accept-Language `hi` sends `/` to `/hi` | ✅ |
| └ theme | dark from first paint (no flash), manual choice persists across reloads | ✅ |
| └ layout | tab bar visible at 360 px, no horizontal scroll, content not covered, tap targets ≥ 44 px; hidden on desktop | ✅ |
| └ keyboard | skip link is the first Tab stop, with a visible focus ring | ✅ |
| └ axe (WCAG 2.2 A/AA) | no serious or critical violations on `/` and `/hi`, light and dark | ✅ |
| └ routes | 6 upcoming sections → 200 coming-soon (en and hi); `/random-xyz`, `/hi/random-xyz`, `/fr/courses` → 404 branded page | ✅ |
| Lighthouse gate 1, simulated (`lighthouserc.json`, median of 3) | Performance **94–96** (`/`), **91–93** (`/hi`); Accessibility **100**; Best practices **96**; CLS **0** | ✅ |
| └ script transfer size | **149 KB** (budget ≤ 150 KB) | ✅ |
| └ LCP (simulated, warning only, at 2.5 s) | `/` 2.57–2.69 s, `/hi` 2.86 s; this localhost estimate counts JS execution (research R14) | ⚠️ |
| Lighthouse gate 2, real throttling (`lighthouserc.lcp.json`): LCP ≤ 2.0 s | `/` **1.30–1.33 s**, `/hi` **1.54–1.61 s** (before CSS inlining: 2.02 s and 2.31 s) | ✅ |
| └ SEO | 66: only `is-crawlable` fails, because the dev placeholder `robots.txt` disallows everything (real robots and sitemap are slice 008). Asserted as a warning | ⚠️ |

### Fixes made during validation
- **Dev HMR was blocked** (Next's cross-origin dev protection), so pages never hydrated through the router. Added `allowedDevOrigins` (loopback plus the `NEXT_PUBLIC_SITE_URL` host).
- **The header language toggle showed on phones:** utility conflict (`hidden` vs the component's `inline-flex`). It is now hidden with a wrapper.
- **Tab bar padding:** the bar is 65 px (64 plus a 1 px border), so main bottom padding is now 4.5 rem plus the safe area.
- **Theme radios** were 1 px sr-only inputs that couldn't be clicked; they are now invisible inputs stretched over each option.
- **Language cookie:** set by the proxy on full page loads only, because Next strips its prefetch headers before the proxy. This prevents English link prefetches from overwriting a Hindi choice.
- **404 rendering:** a locale-aware 404 (reading the request locale) rendered as an empty client-only error shell in production. It is now a static bilingual 404 that is fully server-rendered.
- **Performance work:**
  - Removed TanStack Query from the global providers (it returns with the dev status badge in US3).
  - English pages no longer download the 118 KB Devanagari font (Hindi labels use the system font).
  - Inter is no longer preloaded.
  - Only 4 message namespaces go to the client.
  - next-intl message **precompilation** removes the ICU parser from the browser bundle (−17 KB gzipped).
  - Result: JS 169 → 149 KB, performance 88 → 90–96.
  - **CSS inlined into the HTML** (`experimental.inlineCss`). The separate 7 KB render-blocking stylesheet competed with the JS chunks on slow networks and held first paint back by about 0.7 s. LCP with real throttling went from 2.02/2.31 s to **1.30/1.56 s**.

### Open items
- ~~LCP budget~~ **resolved** (decision 2026-11-02, option 2): LCP ≤ 2.0 s is enforced with real throttling (gate 2, passing), and the simulated LCP is a warning at 2.5 s (research R14).
- T044 deviation: shadcn/ui `dropdown-menu` and `sheet` were not added. The shell uses a native `<dialog>` sheet and a token-based `buttonClasses()` helper, which avoids Radix dependencies and their bundle cost (Principle VIII; home JS budget).

## US3: shared API contract and generated client (validated 2026-11-02)

| Check | Result | Status |
|---|---|---|
| API tests | **50 passed**, including 8 schema-contract tests (paths, operationIds, 200/503 → `ServiceStatus`, enums, liveness shape, internal hook excluded, `/api/schema/` served) | ✅ |
| `manage.py spectacular --validate --fail-on-warn` | valid, no warnings (fixed enum names via `ENUM_NAME_OVERRIDES`) | ✅ |
| `just gen-client` run twice | byte-identical `schema.d.ts`; `git status` clean after regeneration (LF normalised) | ✅ |
| `/api/docs/` (dev) | Swagger UI 200; lists `health_readiness`, `health_liveness` | ✅ |
| Dev footer badge (via `@moc/api-client`) | "API healthy" / "API ठीक है"; API container stopped → "API unavailable" after **31.9 s** with the original 30 s poll. The poll is now **15 s**, so worst case is about 17 s. Recovers by itself | ✅ |
| Badge excluded from production | `@moc/dev-status` resolves to a no-op unless `NEXT_PUBLIC_SHOW_DEV_STATUS=true` (turbopack and webpack alias): **0** production chunks contain the badge or openapi-fetch; JS stays **149 KB** | ✅ |
| Web unit tests | **41 passed** (badge states ok/degraded/down/unavailable, polite status role, production stand-in) | ✅ |
| E2E on the production build | 29 passed | ✅ |
| Lighthouse gates (dev stack paused, as on a CI runner) | both pass. Simulated: `/` 89–92, `/hi` 88–90; real-throttling LCP `/` 1.51–1.62 s, `/hi` **1.97–2.02 s** (median passes) | ⚠️ |

### Notes
- **Measurement noise on this PC:** with the dev stack running (API's polling reloader at about 40% CPU), the simulated `/hi` score drops to 85–89. Even with the stack stopped, blocking time varied from 240 to 930 ms between runs. `/hi` has little margin on this machine. The CI runs (US4) are the authoritative numbers; if `/hi` is tight there too, the next lever is less Devanagari text-layout and hydration work.
- **Design change from tasks.md:** the badge doesn't use TanStack Query (that would add about 13 KB for every visitor). It's a small `useEffect` poller over the generated client, compiled only into dev builds.
- `just gen-client` runs on the host rather than in the container, so CI and developers use the same command (contract tasks.md updated).

## US4: automated quality gate (validated 2026-11-02)

| Check | Result | Status |
|---|---|---|
| Ruff (lint + format) | clean (rules E, F, I, UP, B, DJ, S, SIM, RUF; line length 100) | ✅ |
| Mypy (django-stubs + drf-stubs, `disallow_untyped_defs`) | no issues in 36 files | ✅ |
| ESLint (next core-web-vitals + typescript + full jsx-a11y recommended) | clean | ✅ |
| Prettier (incl. Tailwind class sorting) | all files formatted | ✅ |
| Pre-commit (`pre-commit run --all-files`) | all hooks pass. Staging `.env.local` → **blocked** ("Refusing to commit an .env file") | ✅ |
| `compose.ci.yml` (production images, own Postgres + Redis) | healthy in 42 s (cached build); readiness 200; prod settings guard satisfied; `/admin/` → 404 in prod; **E2E 29/29** against it | ✅ |
| CI workflow lint (`actionlint`) | clean | ✅ |
| CI-style API commands without the local `.env` | `makemigrations --check`: no changes; `spectacular --validate --fail-on-warn`: ok | ✅ |
| GitHub Actions on PR #1 (private repo `malaydpr2008/malay-online-classes`) | **all 4 jobs green** (run 41414659207): api, web and contract about 40 s each in parallel, e2e 8.5 min | ✅ |
| SC-005: full run under 10 min | **9 min 36 s** (E2E: stack build 1.6 min, Playwright 1.1 min, Lighthouse 4.3 min) | ✅ (tight) |
| Lighthouse on the GitHub runner (real-throttling gate) | LCP `/` **0.88–1.07 s**, `/hi` **0.95–1.03 s**; CLS **0**; JS **152.7 KB** | ✅ |
| SC-006: deliberate break → matching check fails | `break/types` → API **Mypy** · `break/test` → API **Tests** · `break/client` → **Contract** ("packages/api-client is out of date. Run 'just gen-client'") · `break/migration` → API **Missing migrations** · `break/i18n` → Web **Unit tests** ("Could not resolve `nav.donate` … for locale `hi`"). In each case every other job stayed green. Throwaway branches deleted afterwards | ✅ 5/5 |
| Style errors | ruff and ESLint run in pre-commit **and** CI with the same config. The local hook blocks them before commit (they weren't pushed, so no hook was bypassed for the test) | ✅ |

### Fixes made during validation
- `typedRoutes` turned off: it doesn't understand next-intl's `app/[locale]` routing and rejected plain paths; all navigation uses next-intl's `Link`.
- Theme toggle: the `setState`-in-effect mount check was replaced by `useSyncExternalStore` (React lint rule; hydration-safe).
- 404 page uses `next/link`. The menu-sheet backdrop click has a documented a11y lint exception (Esc closes the native dialog).
- Root `.dockerignore` added: the web image (built from the repo root) was copying Windows `node_modules` over the Linux ones.
- ESLint pinned to 9 (`eslint-plugin-jsx-a11y` does not support ESLint 10 yet).

### Fixes made in CI (first GitHub runs)
- **Run 1 failed** on script size (156 KB > 150 KB). `next/link` in the root 404 page added a 3.6 KB chunk to every page. Plain `<a>` again (documented lint exception): now 152.7 KB.
- **Run 2 failed** on CLS 0.139 (`/`). Inter's metric-matched fallback relies on Arial, which Linux and Android lack, so the font swap shifted the layout. Fonts now use `display: "optional"` (Inter preloaded again), and the English copy no longer embeds Devanagari. CLS is 0.
- Lighthouse reports are now uploaded (`include-hidden-files`). One CI run per branch: the PR run and the push run share a concurrency group.
- Follow-up: GitHub warns that the v4 actions run on Node 20 (deprecated). Dependabot (github-actions, weekly) will propose the upgrades.

## US5: repeatable task commands (validated 2026-11-02)

| Check | Result | Status |
|---|---|---|
| `just` | lists 21 recipes in groups, each with a description | ✅ |
| `just ci` | **green in 38 s**: ruff, mypy, ESLint, Prettier, tsc, 50 + 41 tests, i18n, `makemigrations --check`, production build, client drift | ✅ |
| `just e2e` | 29 passed in **21 s** total; Playwright starts and stops the production server (port 3100 free afterwards) | ✅ |
| `just e2e-ci` | 29 passed in **68 s** on the production-image stack; stack removed afterwards (0 containers left) | ✅ |
| `just fmt` on clean code | no changes | ✅ |
| Stack-dependent recipes, stack **up** | `migrate` ("No migrations to apply"), `makemigrations` ("No changes detected"), `seed` (idempotent update), `shell` (runs piped code) | ✅ |
| Stack-dependent recipes, stack **down** | `migrate`, `makemigrations`, `seed`, `shell` → `environment not running — run "just dev-up" first`, exit 1 | ✅ |
| Host recipes with the stack down | `test`, `gen-client`, `i18n-check`, `slice 001` all work | ✅ |

### Fixes made during validation
- **pytest ran with dev settings under `just`:** `set dotenv-load` exports `DJANGO_SETTINGS_MODULE=config.settings.dev` from `.env`, and pytest-django prefers the environment variable over the ini setting, so the heartbeat test tried to reach the real Redis broker. `addopts` now passes `--ds=config.settings.test`, which always wins.
- **`just e2e` no longer targets the dev stack** (flaky: the dev server reloads while compiling). It uses a local production build that Playwright manages; `just e2e-ci` reproduces CI exactly.

### Notes
- `just dev-up` after a dependency change rebuilds the web image (about 8 min this time); without dependency changes it takes 37–46 s.
- While validating, the dev stack was found partly stopped (API, web, worker and Caddy not running) after the earlier Lighthouse runs and the API stop/start test. The cause wasn't captured (`dev-down` removed the containers). Watch for it; `just ps` shows the state.
- `just lighthouse` reuses the gate commands already validated in US2/US3 (both gates pass locally and on CI).

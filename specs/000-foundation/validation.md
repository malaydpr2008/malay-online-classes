# Validation Record: Foundation (Slice 000)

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
| Lighthouse (mobile, simulated 4G, median of 3) | Performance **90–96** (`/`), **87–92** (`/hi`); Accessibility **100**; Best practices **96**; CLS **0** | ✅ |
| └ script transfer size | **149 KB** (budget ≤ 150 KB) | ✅ |
| └ LCP (simulated throttling) | `/` **2.47–2.80 s**, `/hi` **2.75–3.17 s** (budget ≤ 2.0 s) | ❌ |
| └ LCP (devtools throttling, a real slowed network) | `/` **2.13–2.15 s**, `/hi` 2.38–2.75 s | ⚠️ |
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

### Open items
- **LCP budget (FR-015 / SC-003) is not met yet.** LCP is now the hero text at first paint (LCP = FCP with real throttling). The simulated metric on localhost still counts script execution. See the Lighthouse notes in the summary. Decision needed: optimise further, or re-baseline how and where LCP is measured (CI on Linux runners).
- T044 deviation: shadcn/ui `dropdown-menu` and `sheet` were not added. The shell uses a native `<dialog>` sheet and a token-based `buttonClasses()` helper, which avoids Radix dependencies and their bundle cost (Principle VIII; home JS budget).

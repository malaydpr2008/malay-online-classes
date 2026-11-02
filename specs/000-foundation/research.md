# Research & Decisions: Foundation (Slice 000)

Each entry: **Decision** · **Rationale** · **Alternatives considered**.
Versions are the target lines. Pin exact patch versions in lockfiles at implementation time.

## R1 · Runtime versions
- **Decision:** Python 3.13, Django 5.2 LTS, DRF 3.16, Node 24 LTS, Next.js 16 (App Router, React 19), TypeScript 5 strict, Tailwind CSS v4.
- **Rationale:** these are LTS lines where they exist (Django 5.2 gets security fixes until April 2028; Node 24 is LTS). The constitution names Django 5. Wagtail 7 LTS supports Django 5.2 for slice 002.
- **Alternatives:** Django 6.0 (not LTS, and it outlives no LTS window we need); Node 22 (older LTS).

## R2 · Package and workspace management
- **Decision:** `uv` for Python (`apps/api/pyproject.toml` + `uv.lock`). **pnpm workspaces** for JS (`apps/web`, `packages/api-client`). The root `package.json` holds only workspace scripts.
- **Rationale:** uv is fast and reproducible and is already installed. pnpm lets `apps/web` (and the future RN app) depend on `@moc/api-client` through the `workspace:*` protocol.
- **Alternatives:** Poetry or pip-tools (slower); npm workspaces (weaker linking and slower); Turborepo or Nx (not needed at two JS packages, per Principle VIII).

## R3 · Dev environment topology (clarified: this Windows PC for now)
- **Decision:** `infra/docker/compose.dev.yml` runs on **Docker Desktop on this Windows PC**, with the repo left at `C:\AI_Projects\Claude_Lab\malay-online-classes` and bind-mounted into the containers. Services: `web` (next dev), `api` (Django runserver), `worker` (Celery with watchfiles auto-reload), `beat`, `tusd`, `caddy`. They join the external network `shared_data_net`, which the central database hub's containers (`postgres`, `redis`) are already on. Only Caddy publishes a port (`${DEV_HTTP_PORT:-8080}`). `node_modules` and `.next` live in named volumes, not on the bind mount.
- **File watching:** Docker Desktop does not pass Windows file-change events into Linux containers reliably, so dev uses **polling**: the Next.js *webpack* dev server with `WATCHPACK_POLLING=300` (`pnpm --filter web dev:poll`), Django's StatReloader (polling by default), and `watchfiles` with `WATCHFILES_FORCE_POLLING=true` for Celery. Measured on 2026-11-02: web 0.5–1.0 s, API about 2 s. Turbopack's poller (`watchOptions.pollIntervalMs`) was tried and rejected: it rescans the whole workspace, so a change took about 40 s and it used 30% CPU at idle. On a Linux host the image's default Turbopack `dev` command uses native file events.
- **Later move:** when the home server is set up (slice 014, or earlier if wanted), the same compose files run there unchanged. The server will run the same database-hub stack (same container and network names), so only `.env` values change.
- **Rationale:** work starts now without waiting for hardware. Everything is containerised, so it's portable.
- **Alternatives:** repo inside the WSL2 filesystem (instant reload, but changes the editing workflow; the user chose to keep the repo where it is); waiting for the home server (blocks progress).

## R4 · Connecting to the central database hub (Postgres + Redis)
- **Decision:** use the **central database hub**, which was recreated on 2026-11-02 at the user's request (the old hub, including its Qdrant and MinIO data, is backed up in the folder `backups/2026-11-02-pre-cleanup` under `all-in-one-database`). The new hub has two services only: `postgres` (`pgvector/pgvector:pg17`) and `redis` (`redis:7-alpine`, password-protected, AOF on). Both listen on `127.0.0.1` only and are on the external network `shared_data_net`. New databases inherit `vector`, `pg_trgm` and `unaccent` from `template1`. The hub's `create-app-db.sh <app>` creates the role `<app>_user` (LOGIN, CREATEDB) and the database `<app>_db`, and is idempotent.
  - Already provisioned: role `malay_online_classes_user`, database `malay_online_classes_db`, extensions `vector`, `pg_trgm`, `unaccent`. Credentials are in the project's git-ignored `.env`.
  - The project's `scripts/db-bootstrap.sh` (`just db-bootstrap`) is a **verify-or-create** step for new machines such as the home server. It checks that the hub containers are healthy and on `shared_data_net`, then calls the hub's `create-app-db.sh malay_online_classes` if the role or database is missing. It never drops or alters anything else.
- **Redis isolation:** DB index `3` = Django cache (`KEY_PREFIX="moc"`), DB `4` = Celery broker and results. URLs include the hub password: `redis://:<REDIS_PASSWORD>@redis:6379/<n>`.
- **Rationale:** FR-002 and FR-003. Least privilege (Principle VI). Extensions need superuser, so the hub creates them, not Django migrations. Pgvector is kept so AI features (semantic search, slice 010) need no infrastructure change.
- **Alternatives:** Django migrations creating extensions (needs a superuser app role); project-owned DB containers (rejected by the spec); keeping Qdrant (pgvector covers our vector needs, per Principle VIII); keeping MinIO (media stays on a filesystem volume per ADR-0002, and can be revisited later).

## R5 · Django project layout and settings
- **Decision:** `apps/api/config/settings/{base,dev,test,prod}.py`, read via `django-environ` from env vars, and `DJANGO_SETTINGS_MODULE` selects the file. `prod.py` adds a system check (tag `deploy`) that **errors** if `DEBUG=True`, `SECRET_KEY` is missing, shorter than 50 chars or starts with `django-insecure`, or `ALLOWED_HOSTS` is empty. `base.py` uses `TIME_ZONE="Asia/Kolkata"`, `USE_TZ=True` and `LANGUAGES=[("en","English"),("hi","हिन्दी")]`.
- **Apps now:** `core` (health, version, shared base models such as `TimeStampedModel`) and `accounts` (custom User). `config/celery.py`.
- **Rationale:** FR-007 and FR-008. Explicit settings per environment are the easiest to reason about.
- **Alternatives:** django-configurations or split-settings (more magic, no gain).

## R6 · Custom user model now
- **Decision:** `accounts.User(AbstractBaseUser, PermissionsMixin)` with email as `USERNAME_FIELD` (stored lower-cased and unique), plus `full_name`, `phone` (optional), `preferred_language` (`en`|`hi`), `is_active`, `is_staff` and `date_joined`. A custom `UserManager`. `AUTH_USER_MODEL = "accounts.User"` from the first migration.
- **Rationale:** swapping the user model after the first migration is notoriously painful. allauth (slice 001) and Wagtail (002) both support this shape.
- **Alternatives:** `AbstractUser` with a dropped username (leaves dead columns behind).

## R7 · Health checks
- **Decision:** `GET /api/v1/health/` is a readiness check. It runs DB `SELECT 1`, a cache set/get round-trip, and Celery `control.ping(timeout=1.0)`. Each check is time-boxed, with the total under 2 s. It returns **200** when everything is ok and **503** otherwise, with per-check status, latency and error detail (the detail is hidden in prod unless the request comes from staff). `GET /api/v1/health/live/` is a liveness check (process only, always 200), used by the Docker healthchecks. Version comes from the `APP_VERSION` env var (set by CI or by `git describe` in `just`).
- **Rationale:** FR-006. Liveness and readiness are split so Docker doesn't restart the API just because Redis is down.
- **Alternatives:** django-health-check (the extra package and its output format are not needed for three checks).

## R8 · API description and generated client
- **Decision:** `drf-spectacular` serves `/api/schema/` (OpenAPI 3.1), with Swagger UI at `/api/docs/` in dev only. The client is `packages/api-client` (`@moc/api-client`): `schema.yml` (committed) → `openapi-typescript` → `src/schema.d.ts`, wrapped by `openapi-fetch` in `src/index.ts` (`createApiClient({ baseUrl, headers })`). `just gen-client` runs `manage.py spectacular --validate --fail-on-warn` and then the TS generation. CI regenerates both and fails on `git diff --exit-code`.
- **Rationale:** FR-017 and FR-018. openapi-fetch is about 6 KB, has fully typed paths and works in React Native.
- **Alternatives:** orval or openapi-generator (heavier output, generated hooks lock us into one data library).

## R9 · Frontend shell stack
- **Decision:**
  - **i18n:** `next-intl` with `localePrefix: "as-needed"` (en is the default with no prefix; `/hi`). Messages are in `apps/web/messages/{en,hi}.json`. Middleware detects the locale from a cookie and then `Accept-Language`, but **never redirects** a bare English URL to `/hi`, so shared links stay stable. Each page sets `<html lang>` and `hreflang` alternates.
  - **Theme:** `next-themes` (class strategy with an inline script, so there is no flash). Values are light, dark and system, stored in localStorage.
  - **Styling:** Tailwind v4 with tokens as CSS variables in `src/styles/tokens.css` (`@theme`). shadcn/ui primitives are copied in and restyled with the tokens.
  - **Fonts:** `next/font/google` for Inter and Noto Sans Devanagari. They are downloaded at build time and served from our origin (self-hosted), with `display: swap` and Latin and Devanagari subsets only.
  - **Data:** TanStack Query provider (used by the client-side footer status). Server components call the API client directly.
- **Rationale:** FR-010 to FR-016. All server-first, so the home page JS stays under 150 KB.
- **Alternatives:** react-i18next (weaker App Router support); CSS-in-JS (runtime cost).

## R10 · Design tokens (initial)
- **Decision:** semantic tokens: `--color-bg`, `--color-surface`, `--color-surface-2`, `--color-text`, `--color-text-muted`, `--color-border`, `--color-primary` (ink navy `#0B1B3F`), `--color-accent` (saffron `#F59E0B`, used for CTAs; text on it uses `--color-on-accent` = navy for contrast), `--color-success` (emerald `#059669`), `--color-warning`, `--color-danger`, `--color-focus`. Radii are `sm 8 / md 12 / lg 16 / xl 24`. Shadows `sm/md/lg` are layered and soft. Spacing is the 4 px Tailwind scale. Fluid type scale from `--text-xs` to `--text-5xl` via `clamp()`. Motion `--dur-fast 150ms / --dur 200ms / --dur-slow 250ms`, zeroed under `prefers-reduced-motion`. Dark-theme values are defined for every colour token. Contrast is verified to AA by a Vitest test that computes the ratios for text/bg pairs.
- **Rationale:** FR-010 and FR-014. The contrast test keeps the palette honest whenever it is tuned.

## R11 · Internal router (Caddy, dev)
- **Decision:** Caddy routes `/api/*`, `/admin/*` (Django admin until Wagtail arrives), `/static/*` → `api:8000`; `/uploads/*` → `tusd:8080`; `/media/*` → the file server on the `media` volume; everything else → `web:3000` (including HMR websockets). The browser uses same-origin `/api`. Server components use `API_INTERNAL_URL=http://api:8000`.
- **Rationale:** same-origin requests avoid CORS and cookie problems in slice 001, and match prod.
- **Alternatives:** Nginx (more config); Next.js rewrites (would couple web to routing).

## R12 · Upload service placeholder
- **Decision:** the `tusproject/tusd:v2` container with `-base-path /uploads/`, file store on the `uploads` volume, `-max-size` from env, and the HTTP post-finish hook pointing to `http://api:8000/api/v1/internal/uploads/hook/`. The hook endpoint is a stub that returns 200 and logs. Its health is checked via `GET /uploads/` OPTIONS in the healthcheck.
- **Rationale:** FR-009. Real handling arrives in slice 004.

## R13 · Background jobs
- **Decision:** Celery 5.5 with the Redis broker (DB 4). `worker` runs with concurrency 2 (`-Q default`; the `video` queue with concurrency 1 is added in slice 004). `beat` runs a `core.heartbeat` task every 60 s that writes `moc:worker:last_heartbeat`, which gives a cheap second signal in the health detail. Auto-reload in dev via `watchfiles`.
- **Rationale:** FR-009 and FR-006.

## R14 · Testing
- **Decision:**
  - **API:** pytest + pytest-django, `factory_boy`, coverage. The test DB is `test_malay_online_classes_db`, created by `malay_online_classes_user` (it has CREATEDB). The test settings use a locmem cache and `CELERY_TASK_ALWAYS_EAGER`.
  - **Web:** Vitest + Testing Library (components, contrast test, i18n key parity).
  - **E2E:** Playwright (Chromium + mobile WebKit emulation), covering US2 scenarios 1–4, the not-found and coming-soon pages, and health.
  - **Performance and a11y:** Lighthouse CI (`@lhci/cli`) on `/` and `/hi` with assertions for ≥ 0.9 per category and `total-byte-weight` / script budgets. `@axe-core/playwright` runs in the E2E smoke tests.
- **Rationale:** FR-019, FR-021, SC-003 and SC-006.

- **Lighthouse measurement (decided 2026-11-02):** two gates.
  - `lighthouserc.lcp.json` uses **devtools throttling**, which actually slows the network and CPU, and **fails** if LCP is over 2.0 s. It is the gate for FR-015 and SC-003.
  - `lighthouserc.json` uses **simulated throttling** and fails on category scores below 0.9, CLS over 0.1 or script size over 150 KB. LCP there is only a **warning** at 2.5 s (Google's "good" threshold). On localhost the simulated estimate counts script execution that a real slow network would not, so it reads about 0.6–1.3 s higher than the real-throttling measurement.
  - `pnpm --filter web lhci` runs both.

## R15 · CI (clarified: GitHub private + Actions)
- **Decision:** `.github/workflows/ci.yml` runs on push and PR, with concurrency cancel-in-progress. Jobs:
  1. `api`: services `pgvector/pgvector:pg17` and `redis:7`; uv sync; `ruff check`, `ruff format --check`, `mypy`; `makemigrations --check --dry-run`; `pytest`; `spectacular --validate`.
  2. `web`: pnpm install (cached); `eslint`, `prettier --check`, `tsc --noEmit`; `vitest`; `node scripts/check-i18n.mjs`; `next build`.
  3. `contract` (needs `api`): regenerate the schema and client, then `git diff --exit-code packages/api-client`.
  4. `e2e` (needs `web`, `api`): starts `infra/docker/compose.ci.yml` (the dev images plus throwaway Postgres+pgvector and Redis, prod-mode web build), then runs Playwright and LHCI, and uploads reports as artifacts.

  Target is < 10 min wall clock (jobs 1, 2 and 4 run in parallel where possible). Dependabot covers pip (uv), npm, Docker and Actions.
- **Rationale:** FR-019, SC-005 and SC-006. CI never touches the local database hub (per the clarification).

## R16 · Pre-commit
- **Decision:** the `pre-commit` framework (installed via `uv tool install pre-commit`) with hooks for ruff (fix) + ruff-format, end-of-file/trailing-whitespace, check-yaml/json, detect-private-key, a block on committing `.env` files, and a local hook running `pnpm lint-staged` (eslint --fix and prettier on staged web files).
- **Rationale:** FR-020. One tool for both languages.
- **Alternatives:** husky + lint-staged only (doesn't cover Python); lefthook (one more binary).

## R17 · Task runner
- **Decision:** keep the `justfile` (`just` is installed on the server via apt/prebuilt). Recipes: `default` (list), `db-bootstrap`, `dev-up`, `dev-down`, `logs`, `ps`, `migrate`, `makemigrations`, `seed`, `shell`, `gen-client`, `test`, `lint`, `fmt`, `e2e`, `i18n-check`, `ci` (local mirror of CI), `slice`. Recipes that need the running stack check `docker compose ps` first and print "environment not running — run `just dev-up` first".
- **Rationale:** FR-022, US5 scenario 2, Principle IX.

## R18 · App version
- **Decision:** `APP_VERSION` = `git describe --tags --always --dirty`, injected by `just dev-up` and by CI. Shown in health and in the dev footer status.

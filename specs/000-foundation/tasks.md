---
description: "Task list for Slice 000 · Foundation"
---

# Tasks: Foundation (Slice 000)

**Input**: Design documents from `specs/000-foundation/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: **Included.** They are required by Constitution Principle III (test-first for domain
logic, an acceptance test per story) and spec FR-021. Test tasks come before implementation in
each story. Write them first and confirm they fail.

**Organization**: tasks are grouped by user story, so each story can be implemented and
demonstrated on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US5 from spec.md. Setup, Foundational and Polish tasks have no story label.

## Path Conventions

Monorepo (see plan.md § Project Structure): `apps/api/` (Django), `apps/web/` (Next.js),
`packages/api-client/`, `infra/docker/`, `scripts/`, `.github/`. The dev host is this Windows PC
(Docker Desktop) with the central database hub on `shared_data_net` (research R3/R4).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: workspace skeleton and tooling config that every story needs.

- [X] T001 Remove the `.gitkeep` placeholders and create the folders `apps/api/`, `apps/web/`, `packages/api-client/src/`, `infra/docker/caddy/`, `.github/workflows/` according to plan.md
- [X] T002 Create the root pnpm workspace: `package.json` (private, `packageManager: pnpm@10`, `engines.node: ">=24"`, scripts that delegate to the workspaces) and `pnpm-workspace.yaml` (`apps/web`, `packages/*`)
- [X] T003 [P] Create the uv project `apps/api/pyproject.toml` (Python 3.13). Deps: django~=5.2, djangorestframework~=3.16, django-environ, drf-spectacular, celery[redis]~=5.5, django-redis, psycopg[binary]~=3.2, argon2-cffi. Dev group: pytest, pytest-django, factory-boy, coverage, ruff, mypy, django-stubs, djangorestframework-stubs, watchfiles. Then run `uv lock` to produce `apps/api/uv.lock`
- [X] T004 [P] Scaffold Next.js 16 in `apps/web/` (App Router, TypeScript strict, `src/` dir, no default boilerplate pages). Add deps next-intl, next-themes, @tanstack/react-query, lucide-react, tailwindcss v4 + @tailwindcss/postcss; dev deps vitest, @testing-library/react, jsdom, @playwright/test, @axe-core/playwright, @lhci/cli
- [X] T005 [P] Create the `packages/api-client/package.json` (`@moc/api-client`, ESM, deps openapi-fetch, dev dep openapi-typescript) and `packages/api-client/tsconfig.json`
- [X] T006 [P] Create `.env.example` at the repo root with every key in [contracts/env.md](contracts/env.md), each with a comment and a safe placeholder (no real secrets). The existing local `.env` already holds the hub DB and Redis URLs. Append the missing dev keys to it
- [X] T007 [P] Add `.dockerignore` files at `apps/api/.dockerignore` and `apps/web/.dockerignore` (exclude `.venv`, `node_modules`, `.next`, `.env*`, test output)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: the Django project with the custom User model and a bootable Next.js app. The User model MUST exist before the first migration (FR-007, research R6).

**⚠️ CRITICAL**: no user story work starts until this phase is complete.

- [X] T008 Create the Django project `apps/api/manage.py`, `apps/api/config/{__init__,urls,wsgi,asgi}.py` with the URL root `api/v1/` and the dev-only `admin/`
- [X] T009 Create the settings split `apps/api/config/settings/{__init__,base,dev,test}.py` using django-environ. `base.py`: `TIME_ZONE="Asia/Kolkata"`, `USE_TZ=True`, `LANGUAGES=[("en","English"),("hi","हिन्दी")]`, `AUTH_USER_MODEL="accounts.User"`, Argon2 as the first password hasher, `DATABASES` from `DATABASE_URL`, `CACHES` from `CACHE_URL` (django-redis, `KEY_PREFIX="moc"`), `CELERY_BROKER_URL`, DRF defaults. `test.py`: locmem cache, `CELERY_TASK_ALWAYS_EAGER=True`
- [X] T010 [P] Write tests first in `apps/api/accounts/tests/test_user_model.py`: the email is "normalised to lower case on save" and "unique, case-insensitive" (creating `A@x.com` after `a@x.com` fails); `create_user` rejects an empty email; `create_superuser` forces `is_staff=is_superuser=True`; `phone` is optional, and when present must match `^\+[1-9]\d{7,14}$`; `preferred_language` defaults to `en` with choices `en`·`hi`
- [X] T011 Implement `accounts.User(AbstractBaseUser, PermissionsMixin)` in `apps/api/accounts/models.py`. Fields: `email` (max 254, `USERNAME_FIELD`, unique index on `Lower(email)`), `full_name` (char 150, blank), `phone` (char 20, blank, E.164 validator), `preferred_language` (char 2, choices en/hi, default `en`), `is_active` (default True), `is_staff` (default False), `date_joined` (default now). Add `UserManager` in `apps/api/accounts/managers.py` and `apps/api/accounts/apps.py`
- [X] T012 [P] Register the User admin in `apps/api/accounts/admin.py` (search email/name; filters is_staff, is_active, preferred_language)
- [X] T013 [P] Create the abstract `TimeStampedModel` (`created_at` auto_now_add, `updated_at` auto_now) in `apps/api/core/models.py` and the `core` app config `apps/api/core/apps.py`
- [X] T014 Generate the initial migrations `apps/api/accounts/migrations/0001_initial.py` (run against the hub DB `malay_online_classes_db` via `DATABASE_URL_HOST`). Make T010 pass with `uv run pytest`
- [X] T015 [P] Create the Celery app `apps/api/config/celery.py` (autodiscover tasks, broker from settings) and load it in `apps/api/config/__init__.py`
- [X] T016 [P] Create the minimal Next.js root `apps/web/src/app/layout.tsx` and `apps/web/src/app/page.tsx` placeholder, plus `apps/web/next.config.ts` (`output: "standalone"`, typed routes). Confirm it builds with `pnpm --filter web build`

**Checkpoint**: `uv run pytest` passes for the User model; `pnpm --filter web build` succeeds.

---

## Phase 3: User Story 1 - One-command development environment (Priority: P1) 🎯 MVP

**Goal**: `just dev-up` starts web, api, worker, beat, tusd and caddy on the hub network, with hot reload and a health API.

**Independent Test**: [quickstart.md](quickstart.md) § US1. Second `just dev-up` < 2 min; `curl http://localhost:8080/api/v1/health/` → 200 `ok`; disconnect Redis → 503 `degraded` naming the cache; `just dev-down` leaves the hub running.

### Tests for User Story 1 ⚠️

- [X] T017 [P] [US1] Write a contract test in `apps/api/core/tests/test_health.py`: `GET /api/v1/health/` returns 200 with the `ServiceStatus` shape from [contracts/health.openapi.yaml](contracts/health.openapi.yaml) when everything is ok; returns 503 with `status: "down"` when the database check fails, and `"degraded"` when the cache or worker fails (mock the checks); `detail` is present only when DEBUG or the requester is staff; `GET /api/v1/health/live/` always returns 200 `{"status":"ok"}`
- [X] T018 [P] [US1] Write a settings-guard test in `apps/api/core/tests/test_prod_checks.py`: the deploy check errors when `DEBUG=True`, when `SECRET_KEY` is missing, shorter than 50 chars or starts with `django-insecure`, or when `ALLOWED_HOSTS` is empty (FR-008)
- [X] T019 [P] [US1] Write a heartbeat test in `apps/api/core/tests/test_tasks.py`: `core.heartbeat` writes `moc:worker:last_heartbeat` with a TTL of 300 s

### Implementation for User Story 1

- [X] T020 [US1] Implement the health checks in `apps/api/core/health.py`: DB `SELECT 1`, cache set/get of `moc:health:probe` (TTL 10 s), and Celery `control.ping(timeout=1.0)`, each time-boxed with latency in ms and a total under 2 s. Aggregate: `ok` if all pass, `down` if the DB fails, otherwise `degraded`
- [X] T021 [US1] Implement the views and URLs in `apps/api/core/views.py` and `apps/api/core/urls.py` (`health/`, `health/live/`; AllowAny; 200 vs 503; `version` from `APP_VERSION`; `time` in UTC ISO-8601). Include them under `api/v1/` in `apps/api/config/urls.py`. Make T017 pass
- [X] T022 [P] [US1] Implement the prod settings in `apps/api/config/settings/prod.py` and the deploy system check in `apps/api/core/checks.py`. Make T018 pass
- [X] T023 [P] [US1] Implement the `core.heartbeat` task in `apps/api/core/tasks.py` and the beat schedule (every 60 s) in `apps/api/config/settings/base.py`. Make T019 pass
- [X] T024 [P] [US1] Add a stub upload hook `POST /api/v1/internal/uploads/hook/` in `apps/api/core/views.py`. It logs and returns 200, and accepts only requests from the internal network (shared-secret header from `TUSD_HOOK_SECRET`)
- [X] T025 [P] [US1] Add a management command `apps/api/core/management/commands/seed_demo.py` that creates or updates the dev superuser from `DEV_ADMIN_EMAIL`/`DEV_ADMIN_PASSWORD` (idempotent)
- [X] T026 [P] [US1] Create `apps/api/Dockerfile` (multi-stage: `base` with uv and Python 3.13-slim; `dev` target that runs `manage.py runserver 0.0.0.0:8000`; `prod` target with gunicorn; runs as a non-root user)
- [X] T027 [P] [US1] Create `apps/web/Dockerfile` (multi-stage: `dev` target with `pnpm dev` and `WATCHPACK_POLLING=true`; `prod` target from the standalone output; Node 24-slim; non-root)
- [X] T028 [P] [US1] Create `infra/docker/caddy/Caddyfile.dev`: route `/api/*`, `/admin/*`, `/static/*` → `api:8000`; `/uploads/*` → `tusd:8080`; `/media/*` → file_server on the `media` volume; everything else → `web:3000` (websocket HMR supported); gzip/zstd
- [X] T029 [US1] Create `infra/docker/compose.dev.yml`:
  - Services: `web`, `api`, `worker` (`watchfiles --force-polling` wrapping `celery worker -c 2`), `beat`, `tusd` (`tusproject/tusd:v2`, `-base-path /uploads/`, `-max-size ${TUS_MAX_SIZE}`, http hook → api), `caddy`. Use `env_file: ../../.env`, `${VAR:?msg}` guards for required keys, and the external network `shared_data_net`.
  - Bind-mount the source with named volumes for `node_modules`, `.next` and `.venv`. Volumes `media` and `uploads`.
  - Only caddy publishes `${DEV_BIND_IP:-127.0.0.1}:${DEV_HTTP_PORT:-8080}:80`.
  - Healthchecks: api → `/api/v1/health/live/`, web → `/`, caddy, tusd. Polling env vars per research R3.
- [X] T030 [US1] Create `scripts/db-bootstrap.sh`, which verifies or creates (idempotent, never drops) per [contracts/tasks.md](contracts/tasks.md):
  - the hub `postgres` and `redis` containers are healthy, otherwise exit 1 with a clear reason;
  - `shared_data_net` exists and both containers are on it;
  - the role and DB exist, otherwise call `C:/AI/all-in-one-database/central-database-hub/create-app-db.sh malay_online_classes <password from DATABASE_URL>` (the hub path is configurable via `HUB_DIR`);
  - the extensions `vector`, `pg_trgm` and `unaccent` are present.

  Prints the one-line summary from quickstart.md.
- [X] T031 [US1] Extend the `justfile` with the recipes `db-bootstrap`, `dev-up` (inject `APP_VERSION` from `git describe --tags --always --dirty`, `up -d --build --wait`, print the URLs), `dev-down`, `ps`, `logs`, `migrate`, `makemigrations`, `seed`, `shell`, per [contracts/tasks.md](contracts/tasks.md)
- [X] T032 [US1] Validate US1 by running quickstart.md § US1 end to end on this PC, timing the first and second `dev-up`, checking the reload-after-edit time for web and api, the Redis disconnect → 503 `degraded`, and that `dev-down` leaves the hub up. Record the results in `specs/000-foundation/validation.md`

**Checkpoint**: the platform runs with one command, and health reports the hub dependencies correctly. MVP done.

---

## Phase 4: User Story 2 - Branded bilingual site shell (Priority: P2)

**Goal**: a premium en/hi shell with design tokens, themes, mobile tab bar, coming-soon and not-found pages, meeting the a11y and performance budgets.

**Independent Test**: [quickstart.md](quickstart.md) § US2. `/` and `/hi` render correctly; the language and theme toggles persist; 360 px layout; keyboard flow; `/courses` → coming soon; an unknown path → 404.

### Tests for User Story 2 ⚠️

- [X] T033 [P] [US2] Write `scripts/check-i18n.mjs`: exits 1 and lists the missing keys when the key sets of `apps/web/messages/en.json` and `hi.json` differ (nested keys flattened). Write a Vitest unit test for it in `apps/web/tests/unit/check-i18n.test.ts`
- [X] T034 [P] [US2] Write a Vitest contrast test in `apps/web/tests/unit/tokens-contrast.test.ts`. It parses `src/styles/tokens.css` and asserts WCAG AA ratios (≥ 4.5 normal text, ≥ 3 large text and UI) for the text/bg, text-muted/bg, text/surface, on-accent/accent and primary/bg pairs in **both** themes (FR-014, research R10)
- [X] T035 [P] [US2] Write Vitest component tests in `apps/web/tests/unit/shell.test.tsx`: the skip link is the first focusable element; nav items mark `aria-current="page"`; LanguageToggle links to the same path in the other locale; the MobileTabBar renders 5 items with labels
- [X] T036 [P] [US2] Write a Playwright config `apps/web/playwright.config.ts` (projects: desktop Chromium, mobile WebKit 360×780; baseURL from `E2E_BASE_URL`, default `http://localhost:8080`) and smoke tests `apps/web/e2e/shell.spec.ts` covering US2 scenarios 1–6 per [contracts/web-routes.md](contracts/web-routes.md): `html[lang]`, Hindi text on `/hi`, the toggle keeps the path and sets the cookie, dark mode with no flash (`emulateMedia`), the theme persists, the tab bar is visible at 360 px with no horizontal scroll, `/courses` → 200 coming soon, `/random-xyz` → 404, and an axe-core scan with no serious or critical violations on `/` and `/hi` in both themes
- [X] T037 [P] [US2] Add Lighthouse CI config `apps/web/lighthouserc.json`: URLs `/` and `/hi`, 3 runs, mobile preset; assert the performance, accessibility, best-practices and SEO categories ≥ 0.9, LCP ≤ 2000 ms, and script transfer size ≤ 150 KB (FR-015, SC-003)

### Implementation for User Story 2

- [X] T038 [P] [US2] Create the design tokens `apps/web/src/styles/tokens.css` (Tailwind v4 `@theme`) per research R10: semantic colours (primary `#0B1B3F`, accent `#F59E0B`, on-accent navy, success `#059669`, warning, danger, focus, bg, surface, surface-2, text, text-muted, border) for light and `.dark`, radii (8/12/16/24), soft layered shadows, a fluid `clamp()` type scale, motion durations zeroed under `prefers-reduced-motion`. Add `apps/web/src/styles/globals.css` (base, focus ring, Devanagari line-height 1.75 for `:lang(hi)`). Make T034 pass
- [X] T039 [P] [US2] Configure the fonts in `apps/web/src/app/fonts.ts`: `next/font/google` Inter (latin) and Noto Sans Devanagari (devanagari), with `display: "swap"`, exposed as CSS variables (FR-013)
- [X] T040 [US2] Configure next-intl per [contracts/web-routes.md](contracts/web-routes.md) in `apps/web/src/i18n/routing.ts` (locales `en`,`hi`; default `en`; `localePrefix: "as-needed"`), `apps/web/src/i18n/request.ts`, `apps/web/src/i18n/navigation.ts`, and `apps/web/src/middleware.ts` (detect from cookie → Accept-Language **only for `/`**; never redirect deep links)
- [X] T041 [P] [US2] Write `apps/web/messages/en.json` and `apps/web/messages/hi.json` with every key namespace in [contracts/web-routes.md](contracts/web-routes.md) (common, nav, theme, language, home, comingSoon, notFound, footer.devStatus.*). Use natural Hindi copy, not literal translation. Make T033 pass
- [X] T042 [US2] Build the locale layout `apps/web/src/app/[locale]/layout.tsx`: `<html lang>`, fonts, ThemeProvider (next-themes, `attribute="class"`, `defaultTheme="system"`), NextIntlClientProvider (only the client namespaces), QueryClientProvider, `generateMetadata` with `alternates.languages` (en, hi, x-default) and canonical URLs from `NEXT_PUBLIC_SITE_URL` (FR-016). Remove the T016 placeholder root page
- [X] T043 [P] [US2] Build the shell components in `apps/web/src/components/shell/`: `SkipLink.tsx`, `Header.tsx` (wordmark, nav, toggles, Sign in), `MobileTabBar.tsx` (≤ 768 px, safe-area padding, 44 px targets), `MenuSheet.tsx`, `LanguageToggle.tsx`, `ThemeToggle.tsx` (light/dark/system), `Footer.tsx`. Use tokens only, keep server components except the toggles and the sheet. Make T035 pass
- [X] T044 [P] [US2] Add the shadcn/ui primitives used by the shell, `apps/web/src/components/ui/{button,dropdown-menu,sheet}.tsx`, restyled with the tokens, plus `apps/web/components.json`
- [X] T045 [US2] Build the home placeholder `apps/web/src/app/[locale]/page.tsx`: hero (headline, subline, CTAs → `/courses`, `/institute`) and a coming-soon strip. The LCP element is text, there are no client components above the fold
- [X] T046 [P] [US2] Add the upcoming-routes config `apps/web/src/config/upcoming-routes.ts` (`/courses`, `/answers`, `/institute`, `/donate`, `/me/learning`, `/auth/login`) and the coming-soon page `apps/web/src/app/[locale]/[...slug]/page.tsx`. It returns the coming-soon page for listed paths and calls `notFound()` otherwise
- [X] T047 [P] [US2] Add the branded not-found pages `apps/web/src/app/[locale]/not-found.tsx` and `apps/web/src/app/not-found.tsx` (root fallback, English), each with a link home
- [X] T048 [US2] *(both Lighthouse gates pass; LCP measured with real throttling, see research R14)* Run `just e2e` and LHCI locally against the dev stack in prod mode (`next build && next start` via `infra/docker/compose.ci.yml` or locally). Fix issues until T036 and T037 pass. Record the scores in `specs/000-foundation/validation.md`

**Checkpoint**: the shell is complete in en/hi, light/dark, desktop/mobile, with a11y and performance budgets met.

---

## Phase 5: User Story 3 - Shared API contract and generated client (Priority: P3)

**Goal**: the OpenAPI schema → `@moc/api-client`, which the web app uses to read health.

**Independent Test**: [quickstart.md](quickstart.md) § US3. `just gen-client` makes no diff on re-run; the footer badge reflects API health; `/api/docs/` lists both operations.

### Tests for User Story 3 ⚠️

- [X] T049 [P] [US3] Write a schema test in `apps/api/core/tests/test_schema.py`: the generated OpenAPI (`SpectacularAPIView`) validates, and contains `health_readiness` (200 and 503 → `ServiceStatus`) and `health_liveness` with the property names and enums from [contracts/health.openapi.yaml](contracts/health.openapi.yaml)
- [X] T050 [P] [US3] Write a Vitest test in `apps/web/tests/unit/dev-status.test.tsx`: `DevStatus` shows ok, degraded, down and "API unavailable" (fetch rejects) states with the i18n labels; it renders nothing when `NEXT_PUBLIC_SHOW_DEV_STATUS` is not `true`

### Implementation for User Story 3

- [X] T051 [US3] Configure drf-spectacular in `apps/api/config/settings/base.py` (title, version `1.0.0`, OpenAPI 3.1, `COMPONENT_SPLIT_REQUEST`). Add `/api/schema/` and dev-only `/api/docs/` (Swagger UI) in `apps/api/config/urls.py`
- [X] T052 [US3] Add `extend_schema` annotations and serializers (`ServiceStatusSerializer`, `CheckResultSerializer`, `LivenessSerializer`) in `apps/api/core/serializers.py` and `apps/api/core/views.py`, so operationIds and shapes match the contract. Make T049 pass
- [X] T053 [US3] Implement the client package: `packages/api-client/scripts/generate.mjs` (schema.yml → `src/schema.d.ts` via openapi-typescript, with deterministic output), `packages/api-client/src/index.ts` (`createApiClient({ baseUrl, headers })` wrapping openapi-fetch, re-exporting the `paths` and `components` types). Commit `packages/api-client/schema.yml` and the generated `src/schema.d.ts`
- [X] T054 [US3] Replace the `gen-client` recipe in the `justfile`: `manage.py spectacular --validate --fail-on-warn --file` → `packages/api-client/schema.yml`, then `pnpm --filter @moc/api-client generate`. Re-run it and confirm `git diff --exit-code packages/api-client` is clean (US3 scenario 2)
- [X] T055 [P] [US3] Create the web API helper `apps/web/src/lib/api.ts`: a server-side client with `API_INTERNAL_URL` and a browser client with a same-origin base URL. Add `@moc/api-client` (`workspace:*`) to `apps/web/package.json`
- [X] T056 [US3] Build the `DevStatus` client island `apps/web/src/components/shell/DevStatus.tsx` (TanStack Query, polls `/api/v1/health/` every 30 s, coloured badge plus a text label) and render it in `Footer.tsx` only when `NEXT_PUBLIC_SHOW_DEV_STATUS=true`. Make T050 pass

**Checkpoint**: the contract-first pipeline works end to end.

---

## Phase 6: User Story 4 - Automated quality gate (Priority: P3)

**Goal**: pre-commit locally, GitHub Actions on every push and PR, catching every kind of error listed in SC-006.

**Independent Test**: [quickstart.md](quickstart.md) § US4. Push a clean branch → green in < 10 min; each deliberate breakage → the matching job fails.

### Implementation for User Story 4

- [X] T057 [P] [US4] Configure Python lint and types in `apps/api/pyproject.toml`: ruff (line 100; rules E,F,I,UP,B,DJ,S,SIM; per-file test ignores), ruff format, mypy (strict-ish with the django-stubs/drf-stubs plugins, `config.settings.test`), and pytest-django options (`DJANGO_SETTINGS_MODULE=config.settings.test`, `--reuse-db`)
- [X] T058 [P] [US4] Configure web lint in `apps/web/eslint.config.mjs` (next core-web-vitals + typescript + jsx-a11y), `.prettierrc.json` at the repo root, `apps/web/vitest.config.ts` (jsdom), and the `apps/web/package.json` scripts `lint`, `typecheck`, `test`, `e2e`, `i18n:check`, `lhci`
- [X] T059 [P] [US4] Create `.pre-commit-config.yaml` per research R16: ruff (`--fix`) and ruff-format for `apps/api`; trailing-whitespace, end-of-file-fixer, check-yaml, check-json, detect-private-key, check-added-large-files (500 KB); a local hook that **blocks `.env*` files except `.env.example`**; a local hook running `pnpm lint-staged` (eslint --fix and prettier on staged web and package files). Add the `lint-staged` config to the root `package.json`
- [X] T060 [P] [US4] Create `infra/docker/compose.ci.yml`: the same app images, plus a throwaway `pgvector/pgvector:pg17` (with an init that creates the `vector`, `pg_trgm` and `unaccent` extensions) and `redis:7-alpine` on a private network. Web runs in prod mode (`next start`). It never references `shared_data_net`
- [X] T061 [US4] Create `.github/workflows/ci.yml` per research R15, triggered on push and pull_request, with concurrency cancel-in-progress. Jobs:
  - `api`: pgvector and redis services; uv cache; ruff check and format --check, mypy, `makemigrations --check --dry-run`, pytest with coverage, `spectacular --validate`.
  - `web`: pnpm cache; eslint, prettier --check, tsc, vitest, `node scripts/check-i18n.mjs`, next build.
  - `contract` (needs api): regenerate schema and client, then `git diff --exit-code packages/api-client`.
  - `e2e` (needs api and web): `docker compose -f infra/docker/compose.ci.yml up -d --wait`, migrate, Playwright, LHCI; upload reports as artifacts.
- [X] T062 [P] [US4] Create `.github/dependabot.yml` (weekly: uv/pip in `apps/api`, npm at the root, docker in `apps/*`, github-actions)
- [X] T063 [US4] Validate the gate: create the private GitHub repo and push (needs the Maintainer's confirmation and auth via `gh`). Confirm all jobs are green and the run takes < 10 min. On a throwaway branch, push one deliberate break per kind (style, failing test, build error, stale client, missing migration, missing hi key) and confirm the matching job fails. Confirm a pre-commit attempt to add `.env.local` is blocked. Record the results in `specs/000-foundation/validation.md`

**Checkpoint**: the merge gate is enforced. SC-005 and SC-006 are verified.

---

## Phase 7: User Story 5 - Repeatable task commands (Priority: P4)

**Goal**: the complete `just` recipe set from [contracts/tasks.md](contracts/tasks.md), each with a description and a guard.

**Independent Test**: [quickstart.md](quickstart.md) § US5. `just` lists every recipe; recipes that need the stack fail clearly when it is down.

### Implementation for User Story 5

- [ ] T064 [US5] Add a stack-running guard to the `justfile` (a private `_require-up` recipe that checks `docker compose ps --status running api` and prints `environment not running — run "just dev-up" first`, then exits 1) and apply it to every ● recipe
- [ ] T065 [US5] Complete the remaining recipes in the `justfile`: `test` (in containers when up, otherwise on the host: `uv run pytest`, `pnpm -r test`), `lint`, `fmt`, `i18n-check`, `e2e`, `ci` (local mirror of the CI jobs except e2e), `slice`. Give every recipe a doc comment
- [ ] T066 [US5] Validate: run `just` and every recipe against a running and a stopped stack, per quickstart.md § US5. Record the results in `specs/000-foundation/validation.md`

**Checkpoint**: all task commands work and are self-describing.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T067 [P] Update `README.md` with the prerequisites (Docker Desktop, just, uv, Node 24 + corepack, the hub) and getting started in ≤ 10 steps (FR-023)
- [ ] T068 [P] Update `CLAUDE.md` (commands, paths, hub notes) and the `new-cms-block` and `new-api-resource` skills in `.claude/skills/`, so their file paths match what was actually built
- [ ] T069 [P] Remove the obsolete placeholder text in `scripts/backup.sh` (keep it as the slice 014 stub) and make sure every script has LF endings and is executable
- [ ] T070 Measure SC-001: follow only the README on a fresh clone into a temporary folder (reusing the hub) and time it to a working shell. Record the result in `specs/000-foundation/validation.md`
- [ ] T071 Run the full [quickstart.md](quickstart.md) once more. Confirm SC-001–SC-007 against `validation.md`, re-run the Constitution Check in plan.md, and set slice 000 to ✅ in `docs/08-slice-roadmap.md`

---

## Dependencies & Execution Order

### Phase Dependencies
- **Setup (Phase 1)** → **Foundational (Phase 2)** → user stories.
- **US1 (P1)** depends only on Foundational. It is the MVP and should be finished first, because the other stories' validation runs inside its stack.
- **US2 (P2)** depends on Foundational. Implementation can run in parallel with US1, but T048 (e2e/LHCI) needs the US1 stack (T029).
- **US3 (P3)** depends on US1 (health endpoints T020–T021) for the schema. T056 also depends on US2's `Footer.tsx` (T043).
- **US4 (P3)** depends on US1–US3 existing, since CI runs their tests. T057–T060 can start any time after Setup.
- **US5 (P4)** extends the recipes added in US1 and US3.
- **Polish** comes after all stories.

### Within Each Story
Tests first, and they must fail, then models/config, then views/components, then integration, then validation.

### Parallel Opportunities
- Setup: T003–T007 in parallel after T001–T002.
- Foundational: T010, T012, T013, T015 and T016 in parallel. T011 depends on T010; T014 on T011.
- US1: T017–T019 together; then T022–T028 in parallel; T029 needs T026–T028; T030–T031 after T029.
- US2: T033–T037 together; T038, T039, T041, T043 (after T038), T044, T046 and T047 in parallel.
- US4: T057–T060 and T062 in parallel.

## Parallel Example: User Story 1

```text
# Tests together (they must fail first):
T017 health contract test · T018 prod settings guard test · T019 heartbeat test

# Then independent implementation files together:
T022 prod settings + checks · T023 heartbeat task · T024 upload hook stub · T025 seed command
T026 api Dockerfile · T027 web Dockerfile · T028 Caddyfile.dev
```

## Implementation Strategy

### MVP first (US1)
Phases 1 → 2 → 3. Stop and validate with quickstart § US1. This gives a running platform with health reporting, which is already demoable.

### Incremental delivery
1. US1 → running stack (MVP)
2. US2 → visible branded bilingual shell (first thing to show the owner)
3. US3 → contract and client pipeline
4. US4 → CI gate (from here on, every merge must be green)
5. US5 → full task commands
6. Polish → README timing, docs, roadmap ✅

### Commit cadence
Commit after each task or logical group, using Conventional Commits (`feat(api): …`, `feat(web): …`, `ci: …`, `chore: …`), on branch `000-foundation`. Open a PR to `main` once US4 is in place.

## Notes
- [P] = different files with no unfinished dependency.
- Never commit `.env`. The pre-commit hook enforces this from T059 onwards.
- **T063 is outward-facing** (it creates a GitHub repo and pushes code), so it needs the Maintainer's explicit go-ahead.
- Validation results for every story go in `specs/000-foundation/validation.md` (created at T032).

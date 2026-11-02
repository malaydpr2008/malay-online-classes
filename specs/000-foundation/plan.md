# Implementation Plan: Foundation (Slice 000)

**Branch**: `000-foundation` | **Date**: 2026-11-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/000-foundation/spec.md`

## Summary

Deliver the platform skeleton that every later slice builds on:
- a hot-reloading Docker dev stack (on this Windows PC for now, portable to the home Ubuntu server), attached to the
  central database hub's Postgres+pgvector and Redis containers through the external network `shared_data_net`;
- a Django 5.2 API with a custom User model, split settings, a readiness/liveness health API and
  an OpenAPI schema;
- a Next.js 16 bilingual (en/hi) branded shell with design tokens, light/dark themes, a mobile tab
  bar, and coming-soon and not-found pages;
- a generated TypeScript API client;
- pre-commit hooks, GitHub Actions CI (lint, types, tests, build, migration check, client drift,
  i18n parity, Playwright and Lighthouse budgets) and `just` task recipes.

Decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2 LTS, DRF 3.16); TypeScript 5 strict on Node 24 LTS (Next.js 16, React 19)

**Primary Dependencies**:
- API: django-environ, drf-spectacular, celery[redis] 5.5, django-redis, psycopg[binary] 3, argon2-cffi, gunicorn (prod only), watchfiles (dev)
- Web: next-intl, next-themes, Tailwind CSS v4, shadcn/ui (copied primitives), @tanstack/react-query, lucide-react
- Client: openapi-typescript, openapi-fetch
- Infra: Caddy 2, tusd v2, Docker Compose v2

**Storage**: existing PostgreSQL (pgvector) → DB `malay_online_classes_db`, role `malay_online_classes_user`, extensions `vector`, `pg_trgm`, `unaccent`. Existing Redis → DB 3 (cache, prefix `moc`) and DB 4 (Celery). Docker volumes `media` and `uploads`.

**Testing**: pytest + pytest-django + factory_boy; Vitest + Testing Library; Playwright + axe-core; Lighthouse CI

**Target Platform**: dev on Docker Desktop (Windows 11, WSL2 backend) now and on the Ubuntu home server later; prod on the Ubuntu home server; GitHub-hosted Ubuntu runners for CI; browsers: last 2 versions of Chrome/Edge/Firefox/Safari, Android Chrome, iOS Safari 16+

**Project Type**: web application (Next.js frontend + Django API) in a monorepo, with shared generated client package

**Performance Goals**: home LCP < 2.0 s (Lighthouse mobile, simulated 4G); first-load JS < 150 KB; Lighthouse ≥ 90 in all categories; health endpoint < 2 s worst case; warm `dev-up` < 2 min; reload after edit < 5 s (polling)

**Constraints**: only Caddy publishes a port; no secrets in git; the app role has no superuser rights; must coexist with other apps on the shared Postgres/Redis; total dev stack RAM < 3 GB idle

**Scale/Scope**: about 6 services, 2 Django apps (`core`, `accounts`), 1 shell layout plus 3 page types (home placeholder, coming-soon, not-found), about 40 i18n keys

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | How this slice complies | Status |
|---|---|---|---|
| I | API-first, one backend | Health is an API endpoint in OpenAPI. The web calls it only via `@moc/api-client`. The client is RN-compatible (openapi-fetch) | ✅ |
| II | Vertical slices via Spec Kit | This spec, plan and tasks; demoable via `just dev-up` + `/` + `/api/v1/health/` | ✅ |
| III | Test-first where it matters | Health, settings guard, user manager, contrast and i18n parity tests are written before the code. E2E smoke tests for US2. CI gate | ✅ |
| IV | Bilingual & structured | All shell strings in `messages/en.json` and `hi.json`, with a parity check in CI. Block library not in scope (slice 002) | ✅ |
| V | Premium, accessible, fast | Tokens only, AA contrast test, axe smoke, Lighthouse budgets enforced in CI | ✅ |
| VI | Secure & private by default | `.env` never committed (gitignore + pre-commit hook), least-privilege DB role, prod settings guard, LAN-only port, private-key detection | ✅ |
| VII | Self-hosted, reproducible ops | Same compose files on the dev PC and the home server, idempotent DB bootstrap, documented RAM budget | ✅ |
| VIII | Simplicity | No Turborepo/Nx, no health-check package, no Wagtail yet. Tusd and Caddy are included only because the spec requires them (FR-009, FR-001) | ✅ |
| IX | Automate repetition | justfile recipes, `db-bootstrap.sh`, `check-i18n.mjs`, `just ci` mirror of CI | ✅ |

**Gate result:** PASS, no violations. Re-check after design: PASS (the contracts and data model add no new projects or patterns).

**Post-implementation re-check (2026-11-02): PASS.** Deviations from this plan are recorded in `research.md` (file watching, Lighthouse gates) and `validation.md`. They are: no TanStack Query or shadcn Radix primitives yet (bundle budget); `typedRoutes` off (next-intl); a static bilingual 404; fonts with `display: optional`; and `just e2e` against a local production build.

## Project Structure

### Documentation (this feature)

```text
specs/000-foundation/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1–R18
├── data-model.md        # User model + health status shape
├── quickstart.md        # Validation guide (end-to-end)
├── contracts/
│   ├── health.openapi.yaml   # /api/v1/health/, /api/v1/health/live/
│   ├── web-routes.md         # Shell routes, locales, UI behaviour contract
│   ├── env.md                # .env settings contract
│   └── tasks.md              # just recipe contract
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
apps/
├── api/                         # Django 5.2 (uv project)
│   ├── pyproject.toml / uv.lock # ruff, mypy, pytest config included
│   ├── Dockerfile               # multi-stage: dev target + prod target
│   ├── manage.py
│   ├── config/
│   │   ├── settings/{base,dev,test,prod}.py
│   │   ├── urls.py              # /api/v1/, /api/schema/, /api/docs/ (dev), /admin/
│   │   ├── celery.py
│   │   └── wsgi.py / asgi.py
│   ├── core/                    # health views, version, TimeStampedModel, heartbeat task, prod checks
│   │   └── tests/
│   └── accounts/                # custom User + manager + admin
│       └── tests/
└── web/                         # Next.js 16 (pnpm workspace)
    ├── package.json / next.config.ts / tsconfig.json / Dockerfile
    ├── messages/{en,hi}.json
    ├── src/
    │   ├── app/[locale]/{layout.tsx,page.tsx,not-found.tsx,coming-soon/[...slug]/page.tsx}
    │   ├── i18n/{routing.ts,request.ts}  + middleware.ts
    │   ├── components/shell/{Header,Footer,MobileTabBar,LanguageToggle,ThemeToggle,SkipLink,DevStatus}.tsx
    │   ├── components/ui/       # shadcn primitives (button, dropdown-menu, sheet)
    │   ├── lib/api.ts           # createApiClient wrapper (server/internal vs browser base URL)
    │   └── styles/{tokens.css,globals.css}
    ├── tests/unit/              # vitest: contrast, i18n parity, components
    ├── e2e/                     # playwright smoke + axe
    └── lighthouserc.json
packages/
└── api-client/                  # @moc/api-client: schema.yml, src/schema.d.ts (generated), src/index.ts
infra/docker/
├── compose.dev.yml              # web, api, worker, beat, tusd, caddy  (external net shared_data_net)
├── compose.ci.yml               # + throwaway postgres(pgvector) & redis, prod-mode web
└── caddy/Caddyfile.dev
scripts/
├── db-bootstrap.sh              # network + role + db + extensions (idempotent)
├── check-i18n.mjs               # en/hi key parity
├── slice-brief.sh               # (exists)
└── backup.sh                    # (placeholder, slice 014)
.github/
├── workflows/ci.yml
└── dependabot.yml
.pre-commit-config.yaml
.env.example
package.json / pnpm-workspace.yaml   # root workspace scripts only
justfile                         # (exists — extended)
```

**Structure Decision**: a monorepo web application with `apps/api` (Django) and `apps/web`
(Next.js), plus the shared `packages/api-client`, following ADR-0005. Infrastructure lives in
`infra/docker`. The future RN app will be added as `apps/mobile` and consume
`@moc/api-client`.

## Design Notes (Phase 1 summary)

- **Data model:** [data-model.md](data-model.md). The only persisted entity is `User`. `ServiceStatus` is a response shape.
- **Contracts:** [contracts/](contracts/). The health API, web routes and behaviour, the env settings and the task recipes.
- **Validation:** [quickstart.md](quickstart.md). It maps each user story to runnable checks.
- **Request flow:** browser → Caddy `:8080` → `web:3000` (pages) or `api:8000` (`/api`). Next server components → `http://api:8000` directly via `API_INTERNAL_URL`.
- **Failure behaviour:**
  - If Postgres or Redis is unreachable, `api` still starts. Liveness returns 200 and readiness returns 503 naming the dependency, which satisfies US1 scenario 4.
  - `web` renders the shell without the API. The dev status badge shows "API unavailable".
  - If `.env` is missing a required value, `environ` raises `ImproperlyConfigured` naming the variable. Compose `${VAR:?message}` guards cover the compose-level settings.

## Risks

| Risk | Mitigation |
|---|---|
| Next.js 16 / Tailwind v4 / next-intl version incompatibilities | Pin versions in the lockfile. The e2e smoke test catches regressions. Fall back to Next 15 if a blocker appears (record it as an ADR) |
| Shared Postgres has no pgvector in the installed image version | `db-bootstrap.sh` checks `pg_available_extensions` and stops with a clear message |
| Lighthouse scores are noisy in CI | 3 runs, median assertion; budgets at 0.9 rather than 0.95 |
| Hot reload is slow on large bind mounts | Exclude `node_modules` and `.next` via named volumes |

## Complexity Tracking

No constitution violations, so none.

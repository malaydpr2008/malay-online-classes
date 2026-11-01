# Malay Online Classes — Agent Guide

A free bilingual (en/hi) course platform plus offline institute management. Developed on this Windows PC
(Docker Desktop); production will be a home Ubuntu server. The constitution is at `.specify/memory/constitution.md` and wins
over everything else.

## Stack
- `apps/web`: Next.js (App Router, TS strict), Tailwind, shadcn/ui, next-intl, TanStack Query
- `apps/api`: Django 5 + DRF + Wagtail (headless) + allauth headless + Celery
- `packages/api-client`: **generated** from OpenAPI (`just gen-client`). Never hand-edit it.
- `infra/docker`: compose files. Postgres (pgvector) and Redis come from the **central database hub** (`C:\AI\all-in-one-database\central-database-hub`) on the network `shared_data_net`. DB `malay_online_classes_db`; Redis DB 3 = cache, DB 4 = Celery. Never touch other databases on the hub.

## Read before touching
| Area | Doc |
|---|---|
| Courses, lessons, catalog, player, progress, engagement, Q&A | `docs/02-course-structure.md` |
| Models / relations | `docs/03-domain-model.md` |
| Permissions | `docs/04-roles-permissions.md` |
| Routes, nav, visual language | `docs/05-information-architecture.md` |
| CMS blocks | `docs/06-cms-blocks.md` |
| Institute (fees, attendance…) | `docs/07-institute.md` |
| What to build next | `docs/08-slice-roadmap.md` |
| Server, backups, deploy | `docs/09-ops.md` |
| Why a choice was made | `docs/adr/` |

## Workflow
1. Work slice by slice with Spec Kit: use the `slice-kickoff` skill, or run `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
2. Specs live in `specs/NNN-name/`. Branch name = spec folder name.
3. Update the slice status in `docs/08-slice-roadmap.md` when a slice moves stage.

## Conventions
- Business rules live in the backend (permissions, like threshold, fee math). The UI never re-implements them.
- All UI strings go through next-intl (`messages/en.json` and `messages/hi.json`). Add both languages.
- Money is integer **paise**. Timezone is `Asia/Kolkata` for display and UTC in the DB.
- One StreamField block = one React component (use the `new-cms-block` skill).
- New API resource → use the `new-api-resource` skill (model, serializer, viewset, permissions, tests).
- Python: Ruff + mypy, pytest. TS: ESLint + Prettier, Vitest, Playwright for E2E.
- Conventional Commits. Never commit `.env` files or media.

## Commands (justfile; prefer these over ad-hoc commands to save tokens)
`just dev-up` · `just dev-down` · `just logs <svc>` · `just migrate` · `just makemigrations` ·
`just seed` · `just gen-client` · `just test` · `just lint` · `just e2e` · `just slice <NNN>` (prints a slice's roadmap brief) · `just backup`

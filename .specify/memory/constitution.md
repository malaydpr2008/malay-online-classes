<!--
Sync Impact Report
- Version change: template → 1.0.0 (initial ratification)
- Principles added: I–IX (all new)
- Sections added: Technology & Platform Constraints; Development Workflow & Quality Gates; Governance
- Templates requiring updates: none (plan/spec/tasks templates read this file at runtime) ✅
- Deferred TODOs: none

Amendment 1.1.0 (2026-11-05, slice 005): Principle I gains two narrow exceptions (inline shell script;
display-only rule mirror for Visitors' on-device data). Rationale: specs/005-learner-progress/research.md R1, R6;
ADR-0010. No principle removed. Dependent docs updated: CLAUDE.md.

Amendment 1.2.0 (2026-11-05): quality gates gain a backup for when CI cannot run (Actions limits or billing), at
the owner's direction: work must not stop for that. Dependent docs updated: CLAUDE.md, slice-wrapup skill.
-->

# Malay Online Classes Constitution

## Core Principles

### I. API-First, One Backend
Every capability is exposed through the Django REST API and documented in the OpenAPI schema
(`drf-spectacular`) **before** a UI consumes it. The Next.js web app and the future React Native
app MUST use the same endpoints through the generated TypeScript client in `packages/api-client`.
UI-only business logic is forbidden: rules such as permissions, like thresholds and fee math live
in the backend.
Two narrow exceptions, and only these: (a) the inline shell script
(`components/shell/enhance-script.ts`) can't import the client, so it MAY use plain `fetch`, and a
test MUST check its API paths against the OpenAPI schema; (b) a Visitor's device MAY mirror backend
rules to display on-device data that has no server record, with thresholds supplied by the API,
and the backend MUST re-decide everything when that data reaches it.
*Rationale:* the mobile app is planned, and duplicated rules drift. The exceptions exist because the
shell script ships as HTML outside the home JS budget, and anonymous data never reaches the server.

### II. Vertical Slices via Spec Kit (NON-NEGOTIABLE)
Work is delivered as vertical slices (DB → API → UI → tests) following
`docs/08-slice-roadmap.md`. Each slice goes through `/speckit-specify` → (`/speckit-clarify`) →
`/speckit-plan` → `/speckit-tasks` → `/speckit-implement`. No feature code is merged without
a spec in `specs/NNN-*/`. Each slice MUST be demoable on its own in the docker dev stack.

### III. Test-First Where It Matters
Domain logic (permissions, course structure, progress, engagement thresholds, fees, receipts)
MUST be covered by pytest tests written before or alongside the code. Every user story in a spec
needs at least one acceptance test (pytest API test or Playwright E2E). CI MUST be green to merge.

### IV. Content Is Bilingual and Structured
All user-facing UI strings go through i18n (`next-intl`; en + hi). CMS pages and lessons are
built from the shared StreamField block library (`docs/06-cms-blocks.md`). Raw HTML blobs are
not allowed. Each backend block has exactly one matching frontend component.

### V. Premium, Accessible, Fast
UI MUST use the design tokens and components of the design system. Accessibility target is
WCAG 2.2 AA (keyboard, contrast, captions). Performance budgets: home and catalog LCP < 2.0 s on
mid-range mobile over 4G, and < 150 KB of first-load JS on the home page. Public pages use
SSG/ISR. A slice that regresses a budget is not done.

### VI. Secure and Private by Default
Least-privilege roles (`docs/04-roles-permissions.md`). Staff accounts use 2FA. Every admin
mutation is audit-logged. Secrets live only in `.env` files that are never committed. Uploads are
validated, and original media is never served publicly. Personal data, especially minors' data
in the institute module, follows India's DPDP Act 2023: consent, purpose limitation,
export/delete on request.

### VII. Self-Hosted, Reproducible Operations
Everything runs in Docker on the home Ubuntu server. Dev and prod use compose files in
`infra/docker/`. Exposure is only through the Cloudflare Tunnel, with no open router ports.
Backups (DB + media) are automated and restore-tested. Any new service MUST justify its RAM/CPU
cost against the i7-4770K / 32 GB budget.

### VIII. Simplicity and Boring Technology
Prefer Django/Wagtail built-ins and well-maintained packages over custom frameworks. YAGNI: build
what the current slice needs, and design extension points (e.g. video providers, payment methods)
as small interfaces rather than speculative features. Added complexity MUST be justified in the
plan's Complexity Tracking table.

### IX. Automate Repetition
Repeated work (scaffolding blocks or API resources, client generation, migrations, seeding,
checks) MUST be turned into `just` recipes, `scripts/`, or Claude skills in `.claude/skills/`,
so that each repetition costs few tokens and gives consistent results.

## Technology & Platform Constraints

- **Frontend:** Next.js (App Router, TypeScript strict), Tailwind CSS, shadcn/ui, next-intl,
  TanStack Query.
- **Backend:** Python 3.13, Django 5 + DRF, Wagtail (headless CMS), django-allauth (headless:
  email, Google, Facebook), Celery + Redis.
- **Data:** PostgreSQL with pgvector (existing container), Redis (existing container). The
  databases are `moc_dev` and `moc_prod`.
- **Media:** hybrid video providers (`self` HLS via ffmpeg, `youtube`, `bunny`). Uploads go
  through tus in chunks of ≤ 50 MB because of the Cloudflare body limit.
- **Edge:** cloudflared → Caddy → services.
- **Languages:** English and Hindi from day one.
- **Monetization:** courses are free. Donations are by UPI only. Institute fees are recorded
  manually (no gateway) until an explicit future slice adds one.

## Development Workflow & Quality Gates

1. Branch per slice: `NNN-slice-name`. Conventional Commits.
2. Before merge: lint (Ruff, mypy, ESLint, Prettier), unit and API tests, Playwright smoke,
   OpenAPI client regenerated with no diff, migrations checked (`makemigrations --check`).
   If CI **cannot run** because of GitHub Actions limits or billing, work continues on the backup gate:
   every check above run locally, plus the performance comparison (`just lcp-compare`), recorded in
   the slice's `validation.md`, with the full CI run owed once Actions works. A test or budget that
   fails, on CI or locally, always blocks the merge: the backup never excuses a failure.
3. The definition of done for a slice: acceptance criteria pass in the docker dev stack, docs
   are updated, en and hi strings are present, a11y and performance are spot-checked, and the
   roadmap status is updated.
4. Architectural decisions are recorded as ADRs in `docs/adr/`.

## Governance

This constitution supersedes other practices. Amendments need a documented rationale, a version
bump (MAJOR: removing or redefining a principle; MINOR: adding a principle or section; PATCH:
wording), and an update to dependent docs. Every `/speckit-plan` MUST include a Constitution
Check against principles I–IX. Runtime guidance for agents lives in `CLAUDE.md`.

**Version**: 1.2.0 | **Ratified**: 2026-11-02 | **Last Amended**: 2026-11-05

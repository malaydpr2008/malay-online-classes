# Malay Online Classes — Agent Guide (Gemini / Antigravity)

A free bilingual (en/hi) course platform plus offline institute management, live at `https://malayonlineclasses.in` on the home Ubuntu server. The constitution is at `.specify/memory/constitution.md` and wins over everything else. Keep `GEMINI.md` (strictly under 24 KB) and `CLAUDE.md` in sync when conventions change.

## Stack
- `apps/web`: Next.js 16 (App Router, TS strict), Tailwind v4 tokens (`src/styles/tokens.css`), next-intl (en/hi, `src/proxy.ts`).
- `apps/api`: Django 5.2 + DRF + drf-spectacular + Celery + django-allauth headless (accounts, MFA) + Wagtail 8.1 headless (`cms` app, wagtail-localize).
- `packages/api-client`: **generated** from OpenAPI (`just gen-client`). Never hand-edit `src/schema.d.ts` / `schema.yml`.
- `infra/docker`: `compose.dev.yml` (dev, hot reload), `compose.ci.yml` (prod images + own DB for CI / `just e2e-ci`), `compose.prod.yml` (production).
- On the Windows dev PC, Postgres (pgvector) and Redis come from `central-database-hub` on `shared_data_net` (DB `malay_online_classes_db`, Redis DB 3 cache / DB 4 Celery; never touch other hub DBs). Production uses host PostgreSQL 17 via `DATABASE_URL` + Redis inside `compose.prod.yml`.

## Read before touching
| Area | Doc |
|---|---|
| Courses, lessons, catalog, player, progress, engagement, Q&A | `docs/02-course-structure.md` |
| Models / relations | `docs/03-domain-model.md` |
| Permissions | `docs/04-roles-permissions.md` |
| Routes, nav, visual language, staff workspace | `docs/05-information-architecture.md` |
| CMS blocks | `docs/06-cms-blocks.md` |
| Institute (fees, attendance…) | `docs/07-institute.md` |
| What to build next | `docs/08-slice-roadmap.md` |
| Server, backups, deploy | `docs/09-ops.md` |
| Decisions / research | `docs/adr/`, `specs/000-foundation/research.md` |
| Measured results / known issues | `specs/*/validation.md` |

## Workflow & Skills (automatic, don't wait to be asked)
1. Work slice by slice with Spec Kit: specs live in `specs/NNN-name/`, branch = spec folder name. Open a PR to `main`; CI/gate must be green. Record measurements in `validation.md` and update `docs/08-slice-roadmap.md`.
2. Skills in `.agents/skills/` (mirrored from `.claude/skills/`):
   - `/slice-kickoff NNN`: start/continue a slice (`specify → clarify → plan → tasks → analyze`, then implement story by story after approval).
   - `/new-api-resource <app> <Model>`: new Django model/endpoint + schema + generated TS client.
   - `/new-cms-block <Block>`: new or changed Wagtail StreamField block + Next.js component.
   - `/ui-review <route>`: design, i18n, a11y, and performance review.
   - `/slice-wrapup`: converge → verify → `validation.md` → docs → PR → merge.
   - `/speckit-clarify`, `/speckit-analyze`: mid-slice spec/plan checks.

## Token discipline & CI
- Check work with `just verify` (`--fast` while iterating); read printed summaries first and open `.verify/*.log` only when needed. Read docs/files by section (`bash scripts/slice-brief.sh NNN`), not whole. Run long checks in one background command.
- Work through a slice's stories without pausing for "continue" (commit per story); stop only for spec approval or missing keys/credentials.
- GitHub PRs/merges are delegated: decide and report, merge only on green CI.
  - The repo is public; GitHub Actions runs on GitHub-hosted Ubuntu runners (never add a self-hosted runner). Add label `full-ci` once before merging for E2E + Lighthouse; every push to `main` runs them too.
  - If Actions can't run (a GitHub outage), use the backup gate: `just verify`, `just lcp-compare` (or server `hc-gate` on the Ubuntu server), record in `validation.md`, merge, and report. A real test/budget failure always blocks merge. Local E2E runs at `--workers=2`.
  - **What goes live (home-cloud D21, Contract version 6):** a `main` commit whose push run of `ci.yml` passed on GitHub-hosted runners; the server's `hc-gate` reads it and deploys. Develop in the server's dev VM (`sudo hc-dev hub up`, then `just dev-up`; one website at a time). Keep `just gate` passing on clean Linux (no database hub, no Windows paths).

## Core Conventions
- Business rules live in the backend (permissions, like threshold, fee math); UI never re-implements them.
- Web calls API only via `@/lib/api` (`serverApi()` / `browserApi()`) wrapping `@moc/api-client`.
- All UI strings go through next-intl (`apps/web/messages/en.json` and `hi.json`; `just i18n-check`). Client components receive only namespaces in `src/components/shell/LocaleDocument.tsx`.
- Locale links: `Link` from `@/i18n/navigation` (never `next/link` in shared components). Shell links to auth/account routes and course/path cards use `prefetch={false}` to protect the home JS budget (~153,563 B of 153,600 B).
- Design tokens only (`bg-surface`, `text-muted`, `bg-accent`…); AA contrast enforced by `tests/unit/tokens-contrast.test.ts`.
- **Performance budgets (CI-enforced):** home JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s (`just lighthouse`). Avoid new global client providers/deps.
- Money is integer **paise**. Timezone: `Asia/Kolkata` display, UTC in DB.
- Python: Ruff + mypy (typed defs), pytest. TS: ESLint (incl. jsx-a11y) + Prettier, Vitest, Playwright.
- Conventional Commits. Never commit `.env` files or media (pre-commit blocks `.env*`).

## Domain & Slice Rules
- **Accounts & auth (001):** allauth headless (`/_allauth/browser/v1/...`) via `@/lib/auth`; header asks `GET /api/v1/me/session/` (200 with `user: null`). Own account API (`/api/v1/me/...`) via `@/lib/me`. Auth/account pages use `AuthMessages` / `AccountShell` outside the shared shell. Handle 401 `needsReauth()` with `<ReauthForm>`. Roles are Django groups (`accounts/roles.py`, `manage.py grant_role`); never set `is_staff`/`is_superuser` directly. Staff 2FA policy (`accounts.policy.staff_admin_allowed()`) guards `/admin/` and `/cms-admin/`. `AuthEvent` and `ConsentRecord` are append-only (`accounts.audit.record()`). Emails: bilingual `.txt` templates under `accounts/templates/` via Celery (Mailpit in dev/CI).
- **CMS (002):** Wagtail admin at `/cms-admin/` (user/group editing stays in `/admin/`). Web reads via `/api/v1/cms/*` (`@/lib/cms`, ISR cache tag `cms`, revalidated via `POST /cms-revalidate` + `CMS_REVALIDATE_SECRET`; builds work without API). Blocks in `apps/api/cms/blocks/*` generate OpenAPI (`just gen-client`). **CMS blocks are server components with NO client components** (Next bundles any client component into the home chunk); use native HTML (`<details>`, `popover`) or `data-enhance="…"` handled by `components/shell/enhance-script.ts` (never `<script>` inside blocks; use `suppressHydrationWarning`). Optional block text needs `default=""`. Gallery: `/dev/blocks`. `just seed-cms` · `just cms-revalidate`.
- **Courses (003):** `CoursesIndexPage → CoursePage → ChapterPage → LessonPage` + translatable snippets (`Subject`, `Tag`, `Instructor`, `LearningPath`). Read public courses only through `courses.public` (`public_courses()`, `public_lessons()`). Totals recomputed by signals. Lesson URLs skip chapters (`/courses/{course}/{lesson}`); renames create redirects (`courses/redirects.py`; call `resolveRedirect()` before `notFound()`). KaTeX runs server-only (`@/lib/math`, MathML; inline `\( … \)`). Code tokenized by Pygments in API. Documents served only via `/api/v1/documents/{id}/{name}` (Caddy refuses `/media/documents/`). `just seed-courses`.
- **Video (004):** `VideoAsset` snippet; uploads: ticket API → `tusd` hooks (`videos/hooks.py`) → private `video_originals` → `videos.process` on `video` queue (`worker-video`, ffmpeg) → `media/videos/{token}/`. Public data is a `Playable` (`videos/playable.py`, `courses/video.py`). Web: `components/video/*` (`VideoStage` facade → `Player` → `hls.ts` | `youtube.ts`; `moc:video-seek`/`time` events; `server-labels.ts`). Blocks/trailers never import the player (`data-enhance="video"` opens `/embed/video/{token}?locale=` iframe). `just seed-videos` · `just video-status` · `just test-clips`.
- **Progress (005):** `apps/api/learning/` (`services`, `progress`, `lists`, `bookmarks`), addressed by `translation_key`. Public pages stay ISR (ADR-0010); home/catalog personal state lives in the shell script via `window.mocSession` (don't re-fetch `/me/session/`). Route-local UI: `components/progress/*` and `lib/progress/store` (never imported in `blocks/` or `shell/`). Visitor progress stays in `moc-progress` localStorage (course/lesson pages only).
- **Engagement (006):** `apps/api/engagement/` (`targets`, `likes`, `services`, `selectors`, `profanity`, `names`, `permissions`, `tasks`, `wagtail_hooks`). Public like counts always pass `likes.public_count` (`null` below threshold). Comments use allow-listed dicts in `selectors.payload` (`names.short_name` only; no full name/email/avatar). `Comment.__str__` must never contain text. Route-local `DiscussionLoader` dynamically imports `./Discussion` (guard test). `just seed-engagement` (E2E never likes `algebra-basics` or `python-for-beginners`).
- **Q&A (007, `apps/api/qa/`):** Public reads only via `qa.public.public_questions()`. Suggestions mutate only through `qa.services`. Route-local UI (`components/qa/client/*`, `lib/qa/*`) imported only by `/answers/ask` and `/me/questions`. `just seed-qa`.
- **YouTube sync (007a, `apps/api/ytsync/`):** `PlaylistLink` → `client.py` → `sync.run()` (single transaction) + `writer.py`. YouTube owns English title, `about_video`, poster, duration, chapter order; site owns chapters, Hindi, publishing, slugs. Dev/CI replay `YOUTUBE_FIXTURES` (forced off in prod). `just seed-ytsync` · `just yt-sync` · `just yt-check URL`.
- **Sharing & SEO (008, `apps/api/sharing/`):** Preview cards rendered by API (`render.py`, Pillow + Raqm/`libraqm0`; `REQUIRE_RAQM=true` in CI/prod), served at `/og/{kind}/{key}/{locale}-{version}.jpg` via Caddy. Routes use `pageMetadata()` (`@/lib/seo`) + `<JsonLd>` (`@/lib/jsonld`, one FAQPage per page). `SEO_INDEXABLE=true` only in prod/CI/tunnel. `ShareBar` + `ShareEnhancer` only on course/masterclass/lesson/path/question pages; `ShareEvent` is strictly anonymous. `just og-check` · `just share-tunnel`.
- **Donations (009, `apps/api/donations/`):** UPI links come from `donations.upi` + Site settings; QR drawn server-side (`@/lib/qr`, no amount). `/donate/tell-us` is the only route with the report form (`components/donations/client`, anonymous, 5/hr). Supporters wall shows opt-in approved names only, never amounts. `just seed-donations`.
- **Search (010, `apps/api/search/`):** `search.engine.search()` fuses lexical (tsvector + typo lexicon + Hindi stop words) + semantic (`e5-small` pgvector RRF), always filtered by `results.public_subset`. Change thresholds only with `just search-eval`. Search modal uses `@modal` slot in `app/[locale]/(site)/` and must not share lucide icons with shell client components (guard test). `just search-model` · `just search-index` · `just search-eval` · `just search-load`.
- **Staff workspace (015, `apps/api/workspace/`):** Listed before `wagtail.admin` so its templates win. Queues register via `workspace.attention.register(...)`; new top-level menu items must be grouped in `workspace/menu.py` (`test_every_item_is_grouped`). Numbers come from `workspace.metrics` (totals only, `MIN_LEARNERS=5`, never expose individual learner data to staff). Lookups/exports record audit events without PII text. `just seed-workspace` · `just workspace-load`.

## Production, Ops (slice 014) & Server Coordination
- Production runs on the Ubuntu server via `malaydpr2008/home-cloud`; coordinate contract changes via `home-cloud/docs/07-coordination.md` (Contract wins over `docs/09-ops.md`).
- **Router (`caddy/Caddyfile.prod`):** shared by prod and CI; no security headers on `/_next/static/*`; E2E (`e2e/helpers/test.ts`) fails on CSP violations; Caddy forwards one `X-Forwarded-For` (`CF-Connecting-IP`).
- **`just gate`:** runs every CI check except Lighthouse in pinned toolbox (`infra/docker/gate/Dockerfile`). Any CI check added to `ci.yml` must also go in `scripts/gate/steps.sh` (`check-gate-parity.mjs` enforces parity).
- Production ops recipes (`build-prod`, `up-prod`, `migrate-prod`, `rollback`, `setup-site`, `restore-check`) are server-only (`scripts/prod/guard-host.sh`). **On the Ubuntu server host, deploy/rollback only through `hc-apps`** (never raw `just up-prod`/`rollback`, which drop the tunnel).
- Demo seeds refuse production (`core.seeding.refuse_in_production`). Email uses Brevo SMTP (`EMAIL_URL`); production refuses test hosts and logs masked addresses only.

## Environment Gotchas & Commands
- **Windows dev PC:** use `127.0.0.1` (not `localhost`); after branch switch/pull run `just dev-restart`; new web deps need `just dev-up`; run `just e2e` against production build.
- **Ubuntu server clone (`/home/malay-dixit/AI_Lab/malay-online-classes`):** full read/write HTTPS clone (2026-11-20); host has no local `docker`/`node`/`uv` — run full gate checks via `sudo hc-gate` (or inside an Incus VM).
- **Commands (`justfile`):** `just verify [--fast|--lighthouse]` · `just ci` · `just gate` · `just dev-up/dev-restart/dev-down/ps/logs` · `just migrate/makemigrations` · `just seed/seed-cms/seed-courses/seed-engagement/seed-qa/seed-workspace` · `just cms-revalidate` · `just shell` · `just gen-client` · `just test` · `just lint` · `just fmt` · `just i18n-check` · `just e2e` · `just e2e-ci` · `just lighthouse` · `just mail` · `just totp <secret>` · `just slice <NNN>` · `just db-bootstrap`

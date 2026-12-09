# Malay Online Classes

Free video and text courses in English and Hindi, plus management of the institute's offline
classes. Self-hosted with Docker.

## Status
- **Slice 000 (Foundation):** dev stack, health API, bilingual site shell, generated API client and CI.
- **Slice 001 (Accounts & auth):** email sign-up with a 6-digit code, Google/Facebook sign-in,
  profile, roles, mandatory 2FA for staff, and privacy rights (consent record, data export,
  account deletion).
- **Slice 002 (CMS core + Home):** Wagtail headless CMS at `/cms-admin/` (staff 2FA, review workflow),
  home page and pages built from 17 blocks in English and Hindi, previews, navigation/footer/announcements,
  changes live within 10 s.
- **Slice 003 (Course structure & catalog):** courses → chapters → text lessons authored in the CMS, course
  pages and a lesson reader in English and Hindi, a catalog with shareable filters, subject pages, learning
  paths, teaching blocks (code, maths, tables, tabs, downloads) and redirects for renamed pages.
- **Slice 004 (Video pipeline & player):** a video library with resumable uploads (up to 5 GB) processed into
  adaptive HLS (360p–1080p), YouTube videos, and one accessible player for both: speed, quality, captions,
  chapter markers, transcript, keyboard shortcuts, picture-in-picture. Video lessons, masterclass pages,
  course trailers and a library Video embed block.
- **Slice 005 (Learner progress):** resume on any device, automatic completion, course progress, a visitor's
  on-device progress merged at sign-in, My Learning, "Continue learning", progress rings, Save and Most watched.
- **Slice 006 (Engagement):** likes with a public count from 25, public discussions with replies, reports, a moderation
  queue with an English and Hindi word list, and instructor tools and email.

Feature slices follow [docs/08-slice-roadmap.md](docs/08-slice-roadmap.md).
- **Slice 007 (Video Q&A):** answered questions with a video answer at `/answers`, in English and Hindi, with word
  search, subject and topic filters and related questions; learners suggest questions and follow them in "My
  questions", staff work the queue in `/cms-admin/`, and the learner is emailed when it's answered. Likes and comments
  work on answers, and a Q&A highlights block shows the latest answers on the home page.
- **Slice 007a (YouTube playlist sync):** a series course or chapter can follow a YouTube playlist. New videos arrive as
  draft lessons, edits on YouTube (title, description as "About this video", thumbnail, order) reach the site after
  the daily sync or "Sync now", and videos that disappear are hidden and reported to the editor. Hindi and publishing
  stay with the website; about 1 % of the free YouTube allowance a day.
- **Slice 008 (Sharing & SEO):** shared links show branded 1200×630 cards (drawn in English and Hindi), a Share button
  on courses, lessons, paths and answers (WhatsApp, Facebook, copy link, the phone's share sheet, "start at" for videos)
  with anonymous share counts for Admins, plus robots.txt, sitemaps, hreflang, canonical URLs and structured data
  (Course, Video, FAQ, Breadcrumb, Organization).
- **Slice 009 (Donations + Goals/About):** a Donate page with a UPI card (pay button that opens UPI apps on Android, one
  button per app on iPhone, a QR for computers, copyable UPI ID, suggested amounts), goal progress and a timeline; an
  optional anonymous "I donated" form; a supporters wall that shows only donors an Admin approved (never amounts); an
  About page with the teachers; gentle donation prompts on home and course pages.
- **Slice 010 (Search & recommendations):** a search icon (or `/`) opens a search dialog on any page: courses, lessons,
  answers and paths in English and Hindi, tolerant of typos and able to find English lessons from a Hindi query (a small
  multilingual model runs on our own server). The catalog and answers lists search as you type; asking a question shows
  answers that already exist; courses, Questions and lessons suggest related content.
- **Slice 014 (Production ops, app side):** everything the home server needs to run the site from a tested commit:
  the production stack and its variables template, a hardened router (security headers, a content security policy
  the whole E2E suite enforces, private paths closed, a bilingual "back shortly" page), build/start/migrate/rollback
  recipes, `just gate` for the server's own deploy gate, a read-only backup restore check, and Brevo email. The
  server side (tunnel, backups, alerts) follows in the home-cloud repo.
- **Slice 016 (Public redesign & home page):** the home page introduces the partner institute, Shreeji Tutorials,
  in one band (what is taught, three numbers, the two teachers, next batches, a "WhatsApp us" button with a message
  in the page's language). Its contact is one translated "Partner institute" record shown in the footer; menu,
  hero and band links to `/institute` stay hidden until that page is published. Donations stay small (compact
  strip, one line at the end of a course). The Mantine measurement led to ADR-0015 (shadcn/ui on our tokens).
- **Slice 016a (Site-wide visual refresh):** every public page is built from one component kit
  (`apps/web/src/components/ui/`, shadcn/ui-style on our design tokens, no new dependency): buttons, cards, fields,
  notices, tabs, tables, progress, skeletons, empty states with original line drawings, dialogs. Preview at
  `/dev/ui` (dev/CI builds). Guards keep colours in the tokens and forms on the kit; an axe sweep covers every route
  in English and Hindi, light and dark. Home JS stayed within budget (the shell takes kit classes as strings).
- **Slice 017 (Shreeji Tutorials page):** `/institute` in English and Hindi, composed from owner facts and published
  once by the site setup: hero with WhatsApp and Call, achievements, both teachers, five programs, an FAQ and a
  Visit us block (address, hours, directions link; no embedded map). `/institute/gallery` holds photos, student
  work (filter by program, guardian-consent tick for photos of students) and films that load only on tap.
- **Slice 018 (Blog):** `/blog` in English and Hindi with articles in one language or both (language badge and
  notice), categories, tags, authors, numbered pages and an RSS feed per language. Writers draft from templates
  and submit; Reviewers publish or schedule. Likes, comments, search, share cards, sitemap and a home "From the
  blog" row. The blog stays a draft, links hidden, until the Owner publishes it. Measured at 5,000 articles.
- **Slice 018a (Layout tools):** editors arrange pages without code inside the design system: Section bands in six
  layouts (background photo, alignment), saved blocks reused across pages and articles (reviewed, en/hi), button
  styles and sizes with icons, a Button row, and plain/outlined/elevated cards. Existing pages look the same.
- **Slice 018b (Editor comfort):** staff open the admin, or the page they are reading, from the website in one
  click; every block in the picker explains itself with a sentence and a picture, every page type says what it is
  for; authors, categories and other snippets get their Hindi copy at once; Hindi titles get English slugs.
- **Slice 018c (Workspace comfort):** a new page can start from an About, Contact, Subject or Campaign layout in
  its language; every list in the workspace searches (Announcements also filter by when they show); the dashboard
  lists Hindi pages whose English a person has published since, and opens with one-click quick actions, each shown
  only to people who may use it.
- **Slice 018d (No lost content):** a page, course, lesson or Question written in only one language is public for
  both readers, at one address, listed once everywhere (catalog, search, sitemaps, home blocks, My Learning) with
  the language notice; editors preview a draft of every page type in its real layout; a test guards every public
  read so no language is dropped again.

## Getting started

**Prerequisites**
- Docker (Docker Desktop on Windows, Docker Engine + Compose v2 on Linux), `git`
- [`uv`](https://docs.astral.sh/uv/) and Node 24 with corepack (`corepack enable`)
- `just` (`uv tool install rust-just`) and `pre-commit` (`uv tool install pre-commit`)
- The **central database hub** running: Postgres (pgvector) + Redis on the Docker network
  `shared_data_net` (see `C:\AI\all-in-one-database\central-database-hub\README.md`)

**Steps**
1. `git clone https://github.com/malaydpr2008/malay-online-classes.git && cd malay-online-classes`
2. `cp .env.example .env`, then fill in the values marked `change-me` / `<password>`. The keys are explained in [specs/000-foundation/contracts/env.md](specs/000-foundation/contracts/env.md).
3. `just db-bootstrap`: checks the hub and creates the role, database and extensions if missing.
4. `pnpm install && (cd apps/api && uv sync --group dev)`: host tooling for tests, lint and the generated client.
5. `pre-commit install`
6. `just dev-up`: builds and starts web, API, worker, beat, uploads and the router, then waits until healthy.
7. `just migrate && just seed`: database tables plus a dev Super Admin from `DEV_ADMIN_EMAIL` / `DEV_ADMIN_PASSWORD`.
8. Open <http://localhost:8080> (English) and <http://localhost:8080/hi> (Hindi). The API health check is at `/api/v1/health/`, and API docs at `/api/docs/`.
9. Admin: sign in at `/auth/login`, then open `/admin/`. Staff must set up two-step verification first
   (you are sent to `/me/security`); any authenticator app works, or `just totp <secret>`.

The first `just dev-up` builds the images (several minutes); later starts take under a minute.

## Accounts in development
- **Emails** (verification and reset codes, notices) never leave the machine: Mailpit catches them at
  <http://127.0.0.1:8025> (`just mail`).
- **Roles:** grant them in the admin (Users → Roles), or `just shell` →
  `python manage.py grant_role someone@example.com Teacher`. Never set `is_staff` / `is_superuser` by hand;
  they follow the roles.
- **Google / Facebook sign-in:** see [docs/runbooks/social-login-setup.md](docs/runbooks/social-login-setup.md).
  Without keys, the buttons are simply hidden.

## Everyday commands
Run `just` to list them all.

| Command | What it does |
|---|---|
| `just dev-up` / `just dev-down` / `just ps` / `just logs api` | Start / stop / status / logs of the dev stack (the hub keeps running) |
| `just ci` | Local copy of CI: lint, types, tests, translations, migrations check, build, client drift |
| `just test` · `just lint` · `just fmt` | Tests · checks · auto-format |
| `just e2e` · `just e2e-ci` · `just lighthouse` | Browser tests (local production build / CI stack) · Lighthouse gates |
| `just gen-client` | Regenerate `packages/api-client` after an API change (CI fails if it is stale) |
| `just migrate` · `just makemigrations` · `just seed` · `just shell` | Database and Django tasks (need `just dev-up`) |
| `just mail` · `just totp <secret>` | Mailpit URL · current 2FA code for a TOTP secret |
| `just slice 003` | Print a slice's brief from the roadmap |

## Project layout
```
apps/web            Next.js site (en/hi), design tokens, shell
apps/api            Django + DRF API (health, accounts; Wagtail CMS from slice 002)
packages/api-client typed client generated from the OpenAPI schema
infra/docker        compose.dev.yml (dev), compose.ci.yml (CI), Caddy router
specs/              Spec Kit specs per slice (spec, plan, tasks, validation)
docs/               product & architecture docs, ADRs
```

## Documentation
| | |
|---|---|
| [Vision & scope](docs/00-vision.md) | [Architecture](docs/01-architecture.md) · [ADRs](docs/adr/) |
| [Course structure design](docs/02-course-structure.md) | [Domain model](docs/03-domain-model.md) |
| [Roles & permissions](docs/04-roles-permissions.md) | [Information architecture & design](docs/05-information-architecture.md) |
| [CMS block library](docs/06-cms-blocks.md) | [Institute management](docs/07-institute.md) |
| [Slice roadmap](docs/08-slice-roadmap.md) | [Operations](docs/09-ops.md) |
| [Constitution](.specify/memory/constitution.md) | [Agent guide](CLAUDE.md) |

## Troubleshooting
- **`environment not running`:** run `just dev-up` first (database commands run inside the stack).
- **`hub container 'postgres' not running`:** start the hub (`docker compose up -d` in its folder).
- **Port 8080 in use:** set `DEV_HTTP_PORT` in `.env`.
- **Slow first page in dev:** pages compile on first request. Use `just e2e` for production-speed checks.

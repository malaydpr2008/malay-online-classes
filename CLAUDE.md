# Malay Online Classes — Agent Guide

A free bilingual (en/hi) course platform plus offline institute management. Developed on the home Ubuntu server
inside its dev VM (home-cloud S22, since 2026-12-03; it also runs production in a separate VM). The constitution is at `.specify/memory/constitution.md` and wins
over everything else.

## Stack
- `apps/web`: Next.js 16 (App Router, TS strict), Tailwind v4 tokens (`src/styles/tokens.css`), next-intl (en/hi, `src/proxy.ts`), next-themes
- `apps/api`: Django 5.2 + DRF + drf-spectacular + Celery + django-allauth headless (accounts, MFA) + Wagtail 8.1 headless (`cms` app, wagtail-localize)
- `packages/api-client`: **generated** from OpenAPI (`just gen-client`). Never hand-edit `src/schema.d.ts` / `schema.yml`.
- `infra/docker`: `compose.dev.yml` (dev, hot reload), `compose.ci.yml` (production images and their own DB, used by CI / `just e2e-ci`).
- In dev, Postgres (pgvector) and Redis come from the **database hub** (in the server's dev VM: `sudo hc-dev hub up`, home-cloud G2; formerly `C:\AI\all-in-one-database\central-database-hub` on the first PC) on the network `shared_data_net`. DB `malay_online_classes_db`; Redis DB 3 = cache, DB 4 = Celery. Never touch other databases on the hub.

## Read before touching
| Area | Doc |
|---|---|
| Courses, lessons, catalog, player, progress, engagement, Q&A | `docs/02-course-structure.md` |
| Models / relations | `docs/03-domain-model.md` |
| Permissions | `docs/04-roles-permissions.md` |
| Routes, nav, visual language | `docs/05-information-architecture.md` |
| CMS blocks | `docs/06-cms-blocks.md` |
| Staff workspace (dashboard, menu, reports) | `docs/05-information-architecture.md` § Staff workspace, `docs/04-roles-permissions.md` |
| Product requirements (start here for a new idea) | `docs/12-prd.md` |
| Shreeji Tutorials institute service, formerly Vidya Setu (registration, documents, attendance) | `docs/11-vidya-setu.md`, ADR-0020 |
| Facts about Shreeji Tutorials | `docs/07-institute.md` |
| Member profiles, Telegram bot and workspace | `docs/10-profile-and-telegram.md` |
| What to build next | `docs/08-slice-roadmap.md` |
| Server, backups, deploy | `docs/09-ops.md` |
| Why a choice was made | `docs/adr/`, `specs/000-foundation/research.md` |
| Measured results / known issues | `specs/*/validation.md` |

## Workflow
1. Work slice by slice with Spec Kit: use the `slice-kickoff` skill, or run `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
2. Specs live in `specs/NNN-name/`. Branch name = spec folder name. Open a PR to `main`; CI must be green.
3. Record measurements in the slice's `validation.md`; update the slice status in `docs/08-slice-roadmap.md`.

## Skills: when to use them (automatic, don't wait to be asked)
| Situation | Use |
|---|---|
| "start/next slice", "kick off NNN" | `/slice-kickoff NNN` (spec → plan → tasks; then implement story by story) |
| A slice needs a new model or endpoint | `/new-api-resource <app> <Model>` |
| Adding or changing a CMS or lesson block | `/new-cms-block <Block>` |
| A page or component is visually done | `/ui-review <route>` |
| All tasks of a slice done, or "wrap up / ship / merge" | `/slice-wrapup` (converge → verify → validation → PR → merge) |
| Spec or plan questions mid-slice | `/speckit-clarify`, `/speckit-analyze` |

## Token discipline (quality first: never skip a check, just read less)
- Check work with `just verify` (`--fast` while iterating). Lighthouse and the JS budget are decided by CI on Linux; local `--lighthouse` is advisory because Windows builds chunk differently. It prints PASS/FAIL plus the failing lines. Open `.verify/*.log` only when the excerpt isn't enough. Don't tail raw test output.
- Read files by section (`offset`/`limit`, `grep -n`), not whole. Read a doc from the table below only when touching its area. Use `bash scripts/slice-brief.sh NNN`, not the whole roadmap.
- Long runs (`just verify`, CI watch) go in one background command. Don't poll.
- Edit with targeted replacements; don't rewrite files to change a few lines.
- Work through a slice's stories without stopping for "continue" (commit per story). Stop only for real decisions: spec approval, missing keys or credentials.
- One slice per session: the specs, `validation.md` and this file carry the state between sessions.
- GitHub (PRs, merges, Actions) is delegated: decide and report, don't ask. Merge only on green CI.
  The repo is public and CI runs on GitHub-hosted Ubuntu runners (free; jobs run in parallel, each on a fresh VM).
  **Never add a self-hosted runner** (on a public repo, fork PRs could run code on it). E2E and Lighthouse take the
  longest: they run for a PR labelled `full-ci`, a manual run, and every push to `main`. Add the label once, when the
  slice is otherwise ready, not on every push.
  Check locally before pushing, batch pushes, and never rerun without reading the failure.
  **If Actions can't run** (a GitHub outage: jobs stop in seconds with no steps, or stay queued), don't stop and don't ask: use the backup gate. `just verify`, then `just lcp-compare`, record it in `validation.md` (format:
  `specs/005-learner-progress/validation.md` § CI), merge, tell the owner, and owe the full CI run on `main`.
  A real failure in a test or budget always blocks the merge.
  Local E2E runs at `--workers=2` (`just e2e-ci`). More overloads the 2-worker CI API and gives false failures.

## Conventions
- Business rules live in the backend (permissions, like threshold, fee math). The UI never re-implements them.
- The web app calls the API only through `@/lib/api` (`serverApi()` / `browserApi()`), which wraps `@moc/api-client`.
- All UI strings go through next-intl (`apps/web/messages/en.json` and `hi.json`). Add both languages (`just i18n-check`). Client components only receive the namespaces listed in `src/components/shell/LocaleDocument.tsx`.
- Locale-aware links: `Link` from `@/i18n/navigation` (never `next/link` in shared components; it adds a chunk to every page).
- Shell links (header, tab bar, menu) to auth or account routes, and course and path cards, use `prefetch={false}`. Otherwise their chunks are prefetched on every page and break the home JS budget (CI measures ~153,563 B of 153,600 B after slice 001).
- Use design tokens only (`bg-surface`, `text-muted`, `bg-accent`…). AA contrast is enforced by `tests/unit/tokens-contrast.test.ts`.
- **Performance budgets are enforced in CI:** home JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s with real throttling (`just lighthouse`). Each check takes the **median of 3 passes** (`aggregationMethod: median`), so one stalled pass on a busy CI runner can't fail a page alone, but a page slow in two passes still fails. Avoid new global client providers or dependencies on every page.
- Money is integer **paise**. Timezone is `Asia/Kolkata` for display and UTC in the DB.
- One StreamField block = one React component (use the `new-cms-block` skill).
- New API resource → use the `new-api-resource` skill (model, serializer, viewset, permissions, tests).
- Python: Ruff + mypy (typed defs), pytest. TS: ESLint (incl. jsx-a11y) + Prettier, Vitest, Playwright.
- Conventional Commits. Never commit `.env` files or media (a pre-commit hook blocks `.env*`).

## Accounts & auth (slice 001)
- Auth flows go through allauth headless (`/_allauth/browser/v1/...`), called only via `@/lib/auth` (`createAuthClient`).
  The header asks `GET /api/v1/me/session/` (200 with `user: null` for visitors; allauth's session endpoint answers 401).
  Our own account API (`/api/v1/me/...`) is called via `@/lib/me`. The contract is `specs/001-accounts-auth/contracts/`.
- Auth and account pages are client components wrapped in `AuthMessages` (scoped messages) and kept out of the shared shell.
  Signed-in pages use `AccountShell` (it redirects anonymous users to `/auth/login?next=…` and provides `useMe()`).
- Security changes can answer 401 "reauthenticate": check `needsReauth()`, show `<ReauthForm>`, then retry.
- Roles are Django groups (`accounts/roles.py`). `is_staff` and `is_superuser` follow the groups, so never set them directly.
  Grant roles in the admin or with `manage.py grant_role`.
- Staff policy: `accounts.policy.staff_admin_allowed()` (staff + TOTP + MFA used this session) guards `/admin/`.
  `cms.admin_policy` applies the same rule to `/cms-admin/`.
- Audit: `accounts.audit.record()`. `AuthEvent` and `ConsentRecord` are append-only. Emails are bilingual `.txt` templates
  under `accounts/templates/`, rendered in the user's language and sent by Celery. Mailpit catches them in dev and CI.

## CMS (slice 002)
- Wagtail admin at `/cms-admin/` (same staff 2FA policy as `/admin/`; user/group editing only in `/admin/`).
  Content reaches the web only via `/api/v1/cms/*`, read in `@/lib/cms` (`getPage`, `getSiteChrome`, `getPreview`).
- CMS pages render in `app/[locale]/(site)/[[...slug]]` (ISR). Every CMS read carries the cache tag `cms`; publishing
  calls the internal `POST /cms-revalidate` (secret `CMS_REVALIDATE_SECRET`). Builds work without an API.
- Block shapes are generated from `apps/api/cms/blocks/*` into OpenAPI (`just gen-client`). New block → `/new-cms-block`.
  Blocks are server components with **no client components**: Next bundles every client component of the CMS route
  into its entry chunk (even via `dynamic()`), i.e. onto the home page. Use native HTML (`<details>`, `popover`), or
  mark the element `data-enhance="…"` and add a handler to the shell script `components/shell/enhance-script.ts`
  (tabs, copy, catalog, dismiss, video). **Never put a `<script>` in a block or page**: React does not run scripts it
  inserts (client-side navigation) and warns. Add `suppressHydrationWarning` to elements the shell script changes.
- The shell script also applies the theme (no next-themes; `ThemeToggle` stores `theme`) and the reader text size
  before first paint, and hides dismissed announcements. It ships as HTML (a `Providers` prop), not in the JS budget.
- Paths follow the item, not the English tree (slice 018d): `/x` and `/hi/x` are one item, its lead's slug; the other
  language falls back both ways with a notice (`core.addresses`).
- Optional block text needs `default=""` (wagtail-localize can't extract `None`). Gallery: `/dev/blocks` (dev/CI builds).
- `just seed-cms` (home, legal, nav, footer; idempotent) · `just cms-revalidate` (force the site to refetch).

## Courses (slice 003)
- `apps/api/courses/`: `CoursesIndexPage → CoursePage → ChapterPage → LessonPage` (Wagtail pages) and translatable
  snippets Subject, Tag, Instructor, LearningPath. Structure (subject, tags, instructors, resources, order) is
  synchronised across languages; the API localises snippets via `translation_key`.
- **Public rule:** read courses only through `courses.public` (`public_courses()`, `public_lessons()`): live course
  + live chapter + live lesson, under a live section of its own language, one lead row per course (slice 018d). Totals (`lesson_count`, `total_minutes`) are recomputed by signals; never edit them.
- Lesson URLs skip the chapter (`/courses/{course}/{lesson}`); renames and moves create redirects
  (`courses/redirects.py`, ADR-0008). Routes call `resolveRedirect()` before `notFound()`.
- The web reads courses via `@/lib/courses` (tag `cms`). Client components are route-local
  (`components/courses/client/*`: reader controls) and get their labels as props; CMS blocks stay
  server-only (enhanced by the shell script).
- KaTeX runs on the server only (`@/lib/math`, MathML output, ESLint blocks other imports). Inline maths in rich
  text is written `\( … \)`. Code is tokenised by Pygments in the API.
- Documents are served only via `/api/v1/documents/{id}/{name}` when public content uses them; Caddy refuses
  `/media/documents/`.
- `just seed-courses` (after `seed-cms`; idempotent). New web dependencies need `just dev-up` (the dev container keeps
  its own `node_modules`).

## Video (slice 004)
- `apps/api/videos/`: `VideoAsset` snippet ("Videos" admin menu: upload page with tus-js-client, "Add YouTube
  video", live status, Retry, "Replace with upload", provider switch). Uploads: ticket API → tusd hooks
  (`videos/hooks.py`) → private `video_originals` volume → `videos.process` on the `video` queue
  (`worker-video`, ffmpeg) → `media/videos/{token}/`. Lessons, totals and the website follow via `videos.signals`.
- Public data is a **Playable** (`videos/playable.py`, `courses/video.py`): lesson API `lesson.video`, course
  `trailer`, `/api/v1/masterclasses/{slug}/`, `/api/v1/videos/embed/{token}/` (published content only).
- Web: `components/video/*` (route-local). `VideoStage` (poster facade, prefetches the player when idle) →
  `Player` → provider (`providers/hls.ts` | `providers/youtube.ts`). Lists talk to the player through
  `moc:video-seek` / `moc:video-time` window events. Player labels come from `server-labels.ts` (messages are
  precompiled; keep `VIDEO_PLACEHOLDERS` in step, a unit test checks it).
- Blocks and trailers never import the player: a poster link with `data-enhance="video"` opens
  `/embed/video/{token}?locale=` in an iframe (own document outside `[locale]`, skipped by the proxy).
- Playback E2E runs in the `desktop-chrome` Playwright project (bundled Chromium has no H.264); WebKit builds
  without MSE/native HLS skip playback. `just seed-videos` (worker-video) · `just video-status` · `just test-clips`.

## Progress (slice 005)
- `apps/api/learning/`: `services` (report, merge, complete: the rules), `progress` (course progress, always derived,
  public lessons only), `lists` (My Learning, rows, paths), `bookmarks`. Content is addressed by `key` (the page's
  `translation_key`), shared by language versions. Thresholds reach clients as `lesson.auto_complete_at`.
- ADR-0010: public pages stay ISR. Home and catalog personal work (session, merge, rings, "Continue learning") is in
  the shell script, as plain DOM code; keep it small. `window.mocSession` is the one session request per page load
  (it resolves after the merge). Don't fetch `/me/session/` again.
- Route-local UI: `components/progress/*` and `lib/progress/store` (one small external store per page). Never import
  them from `blocks/` or `components/shell/` (ESLint). Labels come from `components/progress/server-labels.ts`.
- A Visitor's progress is on the device only (`lib/progress/local`, key `moc-progress`), shown on course and lesson
  pages only. New signed-in writes go to the API, never to that key.
- Block #34 only appears where editors place it: `just seed-cms --force` resets a home page to the default composition.
- E2E sign-ups need a raised limit (CI settings only). `scripts/progress-load.py` / `just progress-load` is the load check.

## Engagement (slice 006)
- `apps/api/engagement/`: `targets` (what can be liked or discussed: `(kind, key)` → English page; slice 007 adds
  `question` here), `likes`, `services` (the rules for writing and moderating), `selectors` (reads, the queue), `profanity`,
  `names`, `permissions`, `tasks` (the instructor's email), `wagtail_hooks` (the queue at `/cms-admin/`).
- **Every public like count passes `likes.public_count`:** the API sends `null` below the threshold, and the UI shows a
  number only when it gets one. Cards get theirs in `courses.api.course_cards`.
- Comments are built as allow-listed dicts in `selectors.payload`. Never serialise a `Comment` or a `User` directly: the
  public name is `names.short_name`, and full names, emails and avatars must not reach a response.
- `Comment.__str__` must never include the text: it is the audit log's label (research R15).
- Route-local UI: `components/engagement/*` and `lib/engagement/*` (ESLint keeps them out of blocks and the shell).
  `DiscussionLoader` calls `import("./Discussion")` in an effect, so nothing else may import the discussion statically (a
  unit test checks). A lesson has two loaders, its mobile tab and desktop; only the showing one wakes.
  Loader, loading state and loaded discussion share the `DiscussionSkeleton` slots (action, body min-height), so
  an empty or short discussion arrives without moving the footer: keep new states inside them.
- `just seed-engagement` (after `seed-courses`): `algebra-basics` has 24 likes, `python-for-beginners` 25. `--comments N`
  adds a long discussion, `--link-instructor EMAIL` links the seeded instructor. E2E presses Like on a lesson, never on
  those two courses, because tests run in parallel.

## Q&A (slice 007, `apps/api/qa/`)
- A Question is a page under the Answers section; `qa.public.public_questions()` is the only public read (live, English
  source, playable video). Suggestions change only through `qa.services` (locked read, then save, so auditlog records it).
- Engagement treats Questions as kind `question` (`engagement/targets.py`); `Target.course` is None for them.
- Route-local UI: `components/qa/client/*` and `lib/qa/*` (ESLint, plus a unit test that only `/answers/ask` and
  `/me/questions` import them). Cards and block 8 are server markup.
- `just seed-qa` (after `seed-videos`): 30 Questions (`demo-q01` has 25 likes and a Hindi version), suggestions in every
  status by `asker@seed.example.com`. `--questions N` adds volume for timing.

## YouTube sync (slice 007a, `apps/api/ytsync/`, ADR-0013)
- A `PlaylistLink` joins a YouTube playlist to a series course (new videos go to its landing chapter) or a chapter.
  `client.py` makes three read-only calls (1 unit each) with `YOUTUBE_API_KEY`; `sync.run()` fetches everything first,
  then applies it in one transaction. `writer.py` holds the rules for create/adopt, live+draft writes and order.
- Ownership: YouTube owns the English title, `LessonPage.about_video`, poster, duration and order in a chapter (read-only
  in the admin while synced); the website owns chapters, Hindi, publishing and slugs. The sync never publishes new
  lessons and never writes Hindi (except one first Hindi draft from YouTube's own translation, `hindi.py`).
- Unavailable videos set `VideoAsset.youtube_available=False`; left-the-playlist lessons are excluded by
  `courses.public.VISIBLE_LESSON`. Both are hidden, not unpublished. Rules for admin actions live in `services.py`.
- Dev/CI never call YouTube: `YOUTUBE_FIXTURES` replays `ytsync/fixtures/{variant}/` (prod settings force it off).
  `just seed-ytsync` (after `seed-courses`) · `just yt-sync [--fixtures-variant v2|v3|v4|v5]` · `just yt-check URL`
  (live key). Tests use `ytsync/tests/factories.py` (`run`, `Generated` for volume) and never real HTTP.

## Sharing & SEO (slice 008, `apps/api/sharing/`)
- **Preview cards are drawn by the API** (`sharing/cards.py` inputs + version, `render.py` Pillow + Raqm), not
  `next/og`: satori can't shape Devanagari (research R1). Every payload's `seo.image` comes from the API (a card,
  or a CMS page's uploaded social image); the web never picks images. Card URLs `/og/{kind}/{key}/{locale}-{version}.jpg`
  change with the content; Caddy serves `media/og/` and only misses reach the API. Raqm needs `libraqm0`
  (API image, CI apt); `REQUIRE_RAQM` makes it an error in prod/CI. Hindi golden image: `og_check --golden`.
- Every public route's `generateMetadata` uses `pageMetadata()` from `@/lib/seo` (Next replaces `openGraph`,
  it doesn't merge). Pass the API's `translations` and `fallback`: hreflang only where both languages exist.
- Structured data: builders in `@/lib/jsonld`, rendered with `<JsonLd>` (server only). One FAQPage per page
  (`withoutFaqSchema`). Playables expose `embed_url` (VideoObject `embedUrl`).
- `SEO_INDEXABLE` (build time) is `true` only for production, the CI image/Lighthouse job and the tunnel; off means
  robots `Disallow: /` and `X-Robots-Tag: noindex`. Sitemaps: `/sitemap.xml` → `/sitemaps/{section}.xml`, entries
  from `/api/v1/seo/sitemap/` (the public rules live in `sharing/sitemap.py`).
- `ShareBar` (server) + `components/sharing/client/ShareEnhancer` (island) only on course, masterclass, lesson,
  path and Question pages (ESLint + `sharing-guards.test.ts`). `ShareEvent` is anonymous; never add user, IP or URL.
- `just og-check` (sample cards + timings) · `just share-tunnel` / `just share-tunnel down` (public URL for the
  Facebook / WhatsApp / Rich Results checks; closes when you say so).

## Donations (slice 009, `apps/api/donations/`)
- Every UPI link (generic `upi://pay`, iOS per-app links, amount links) comes from `donations.upi` and Site settings
  (UPI ID, payee, note, "Prefill amounts", off by default: personal UPI IDs often block prefilled amounts). The web
  never builds one. The QR is drawn on the web server (`@/lib/qr`, `uqr`) and never carries an amount.
- Block #24 is server HTML: pay buttons on touch devices (`touch:` variant), QR on the others; the shell script's `upi`
  handler swaps in the iOS app buttons and copies `utm_*` onto the "I donated" link (a plain `<a>`, not `Link`).
- `/donate` is its own route over the single `DonatePage` (slug `donate`, reserved for that type). The "I donated" form
  lives only on `/donate/tell-us` (`components/donations/client`, guard test); reports are anonymous (no account,
  contact data or IP) and limited to 5/hour (raised only in dev/CI settings for E2E).
- The supporters wall (block #35) shows a report only when the donor opted in, gave a name and an Admin approved it in
  `/cms-admin/` → Donations; never an amount. Review rules live in `donations.services` (audit-logged).
- Seeds never invent: goals start at ₹0 raised, About has no partner logos. `just seed-donations` (dev/CI: test UPI ID
  `test@upi` + sample reports; `--no-vpa`, `--prefill`). Real-phone UPI checks happen at wrap-up via `just share-tunnel`.
- Browser writes need a router in front: local `just e2e` (`next start`) can't reach `/api`; use the CI-like stack.

## Search (slice 010, `apps/api/search/`, ADR-0014)
- `search.engine.search()` is the only search entry (global search, catalog `q`, `/answers` `q`): word matches
  (`lexical`: per-language tsvector, lexicon typo correction by edit distance, Hindi stop words) fused by RRF with
  meaning matches (`semantic`, e5-small embeddings in pgvector; counted only when the best reaches `SEMANTIC_MIN` and
  within `SEMANTIC_MARGIN` of it). Candidates always pass the public rules (`results.public_subset`): the index never
  decides visibility. Related lists and similar questions live in `search.related`.
- Indexing follows publish/unpublish/move/delete and snippet/video/playlist saves (`search.signals`); embeddings come
  from the worker (`search.embed_pending`, also every 2 min from beat). Tests use the fake embedder and
  `SEARCH["ON_COMMIT"]=False`; one `model`-marked test needs the real model (CI sets `REQUIRE_SEARCH_MODEL`).
- Thresholds are measured, not guessed: change them only with `just search-eval` (judged set,
  `search/eval/queries.yaml`) on the CI stack's clean seed, and record the result in the slice's `validation.md`.
- Web: every page route lives in `app/[locale]/(site)/` so the `@modal` slot (the search dialog, an intercepted
  `/search`) belongs to a light layout. Search UI is route-local (`components/search/client/*`, `lib/search/*`, guard
  test) and must not import a lucide icon a shell client component uses (a shared icon grows every page; guard test).
- `just search-model` (pinned download) · `just search-index [--rebuild --embed --status --prune]` ·
  `just search-eval` · `just search-load` (after `manage.py seed_search_volume`; dev/CI only).

## Staff workspace (slice 015, `apps/api/workspace/`)
- The Wagtail admin is the one staff workspace; `/admin/` stays for users and roles. `workspace` is listed **before**
  `wagtail.admin`, so its `templates/wagtailadmin/*` (logo, title, favicon, the dashboard `home.html`) win.
- **Waiting work has one registry:** an app that owns a queue calls `workspace.attention.register(key, label, icon,
  order, count, allowed, url)` in its `wagtail_hooks.py`, built on its own selector and permission. The dashboard and
  the menu counts read `attention.counts(request)` (once per request). The institute slices add their kinds the same way.
- **Menu:** `workspace/menu.py` (`GROUPS`, `ORDER`) regroups what each user already sees; items keep their own
  `is_shown`. A new top-level item must be placed there (`test_every_item_is_grouped` fails otherwise).
- **Numbers** come only from `workspace.metrics` (signed-in Learners, public lessons via `learning.progress`, cached
  5 minutes; periods are whole Indian days, `workspace.periods`). Never show one Learner's progress, bookmarks or likes
  to staff (slice 005 FR-027): reports are totals, and rates need `MIN_LEARNERS` (5).
- Report pages are `WorkspacePage` views (GET only, one permission each, `workspace/models.py`). Instructors are scoped
  by `workspace.scope.courses_for`, but have no admin access yet (the owner decides; a grant, not a code change). Look-ups and downloads call `accounts.audit.record` (`learner_viewed`,
  `report_exported`). The audit page labels records by kind and number, never by their text.
- Colours live in `workspace/branding.py` and `static/workspace/workspace.css` (a test keeps them in step and at AA).
- `just seed-workspace` (after `seed-courses`; 10/6/3 progress on `algebra-basics`, a failed video, a sync problem;
  `--volume` for timing) · `just workspace-load` (cold and warm timings).

## Home & partner institute (slice 016, `apps/api/institute/`)
- Shreeji Tutorials is the partner institute. `/institute` is an `InstitutePage` (draft until slice 017 publishes it);
  every link to it is a **page-chooser link**, never the URL `/institute`, so it hides while the page is a draft
  (`seed_cms` upgrades old URL links). The fallback `PRIMARY_NAV` never lists it.
- Its contact lives only in the translatable **Partner institute** record (Settings menu), apart from `SiteSettings`.
  WhatsApp URLs come only from `institute.api` (a `LinkBlock` with `whatsapp: true`, or `SiteChrome.institute`);
  the web never builds one. Hours are formatted on the server (`@/lib/hours`).
- Owner facts (record, the two teachers, band texts) live in `institute/content.py`, shared by `seed_cms` and
  `setup_site`.
- **UI library: shadcn/ui on our tokens** (ADR-0015, accepted 2026-12-02; Mantine rejected, `no-mantine.test.ts` stays).

## A clearer site (slice 026b)
- The header shows the CMS menu in groups (`config/nav.ts` `groupNav`: Learn = courses, paths, answers; Read =
  scriptures, blog), built on the server and drawn by `shell/NavMenu` (native `popover`, `aria-expanded` from its
  toggle event). The phone Menu uses `menuSections` (headed lists, then Settings). Groups are fixed in code; the CMS
  picks links and labels. Empty sections leave the menus from `SiteChrome.sections` (`cms.api.site_sections`, each
  from its section's public rule); Courses always stays.
- Site-wide text size: `moc-text-size` → `<html data-text-size="lg|xl">` (shell script, before first paint),
  `shell/TextSizeToggle`; Display panel in the header, Settings in the Menu. No site-wide subheader: a section bar
  (`institute/InstituteSectionBar`) on the Shreeji Tutorials pages. Menus, panels and footer text ≥ 16 px.

## Shreeji Tutorials page (slice 017)
- `/institute` is composed from library blocks by `institute.content.institute_body()` (owner facts only; a test holds
  every text against an allow-list). `ensure_institute_pages()` publishes it **once** (en + hi) while it has never been
  published (`first_published_at`); after that only people change it (`seed_cms --force` resets, dev only).
  `seed_cms` also upgrades a home page that **no person ever saved** to the current default (production's pre-016 home).
- New default content reaches production through `setup_site`, which every deploy runs after its health checks
  (home-cloud Contract 7, R29; a failure alerts but keeps the new version). By hand: `sudo hc-apps setup`.
- Block #28 Contact & map and `LinkBlock` `call` read the Partner institute record (`tel_href`, `directions_href` from
  `institute.api`). **No embedded map** (no map origin in the CSP): "Get directions" links to Google Maps.
- `/institute/gallery` (`InstituteGalleryPage`, draft until the owner publishes it) holds the photos, student work
  (with a `program` from `INSTITUTE_PROGRAMS`) and films; block #36 on `/institute` shows its live collections. The
  program filter is radios + CSS in `globals.css` (one rule per program key; a unit test checks them). A photo marked
  "shows students" can't be saved without the guardian-consent tick; the API never returns those flags.
- A live page under an unpublished page is not public (`cms.paths.find_live_page`, sitemap). The floating WhatsApp
  button (`components/institute/InstituteWhatsApp`) renders only for the two institute page types.
- `seed_cms --gallery-sample` (dev/CI only; the CI stack runs it) publishes generated sample photos and a film.

## Component kit (slice 016a, `apps/web/src/components/ui/`)
- Every public page is built from the kit: `Button`/`buttonClasses`, `Card`/`cardClasses` (the look only: layout is
  the caller's), `Badge`, `Alert`, `Field`+`Label`/`Help`/`ErrorText`, `Input`/`Textarea`/`Select`, `Checkbox`/
  `Radio`/`Switch`, `Tabs`, `Table`, `Progress`/`ProgressRing`, `Skeleton`, `EmptyState` + `illustrations`,
  `SectionHeading`, `Dialog` (native `<dialog>`), `Popover`. Preview: `/dev/ui` (dev/CI builds).
- **No runtime dependency.** `cn()` only joins strings: it does not resolve conflicting utilities, so pass
  `className` for layout only and choose alternative classes in the component (never append a conflicting one).
- Kit files in `ui/` are server components (no `"use client"`, no hooks). **Shell client components never import
  the kit**: the server `Header`/`SiteShell` compute kit classes and pass strings (importing `ui/button` into
  `AccountMenu` cost every page ~600 B). Radix-type pieces would go in `ui/client/`, route-local only (ESLint).
- Guards: `ui-tokens-guard.test.ts` (no colour literals or palette classes outside `tokens.css`),
  `ui-kit-guard.test.ts` (server-only kit, every component on `/dev/ui`, no raw form controls outside the kit, one
  `CourseCard`, shell client components kit-free). Allow-lists hold only permanent, explained exceptions.
- One course card (`components/courses/CourseCard.tsx`, `data-ui="course-card"`) everywhere courses are listed.
- Owner reviews: `just ui-shots <group>` (CI stack; groups in `e2e/helpers/routes.ts`) writes screenshots to
  `.verify/ui-shots/`. `e2e/ui-a11y.spec.ts` runs axe on every route in en/hi × light/dark.

## Blog (slice 018, `apps/api/blog/`, ADR-0016)
- `BlogIndexPage` (one per language, slug `blog`, created as **drafts** by `seed_cms`/`setup_site`; the Owner publishes
  them) → `ArticlePage`. Snippets `BlogCategory` (translatable), `Author` (optional link to a user or an Instructor);
  tags are the course `Tag`. `reading_minutes` (Hindi reads slower) and `published_at` are set on save, never edited.
- **Public rule:** read only through `blog.public` (`public_articles()`, `listed(language)`, `article_for`,
  `related`): live article under a live blog of its own language. Lists hold one row per `translation_key`, the
  reader's version or the other one (`fallback`, language badge). An article may be English only, Hindi only
  (created in the Hindi blog, `/hi/blog/{slug}`) or both; hreflang only for both. A draft blog hides its lists,
  articles, feed, sitemap section, nav link (a page-chooser link) and the home "From the blog" row (block #37).
- Writers (`accounts.roles.WRITER`) create and edit their own articles only and submit to the root workflow
  "Review before publishing"; Reviewers publish. Scheduled go-live runs from beat (`cms.publish_scheduled`, every
  minute). "New article (English/Hindi)" sits in the Blog menu; "Articles to review" is an attention kind.
- Engagement kind `article` (likes, comments, linked authors get the comment email in their language); search kind
  `article`; cards `article` and `blog` (`sharing.cards`); sitemap section `blog`; RSS `/blog/feed.xml` and
  `/hi/blog/feed.xml` (rewritten to `app/feeds/blog/[locale]`, latest 50 of that blog: the other language stands in where one is missing, as on the list pages).
- Web: routes under `app/[locale]/(site)/blog/` (list pages `/page/N`, `/category|tag|author/{slug}`), reads via
  `@/lib/blog`. `components/blog/*` are server components; blocks and the shell may import only `ArticleCard` and
  `ArticleList` (ESLint, `blog-guards.test.ts`). One `ArticleCard` everywhere articles are listed.
- `just seed-blog` (after `seed-cms`; `--volume N` adds generated `vol-` articles for timing, `--index` re-indexes
  search) · `just blog-load` (API timings at the current volume).

## Layout tools (slice 018a, `cms/blocks/section.py`, `saved.py`, `button_row.py`)
- Section #38 (layouts `1 · 1-1 · 2-1 · 1-2 · 1-1-1 · 1-1-1-1`, container queries), Saved block #39, Button row #40,
  button styles (`solid · outline · ghost · link`, S/M/L, icon from `BUTTON_ICONS`; keep `blocks/icons.ts` in step) and
  card styles (`plain · outlined · elevated`, default elevated). Legacy buttons: `primary` reads as solid/lg/arrow-right,
  `secondary` as outline/lg (`CtaBlock._upgrade`); never write the old values.
- Bodies subclass `LibraryStreamBlock` (`cms/blocks/streams.py`): a child whose representation is `None` is left out,
  and saved-block placements are swapped for the block they hold (`saved.resolve_placements`; all saved blocks of a
  body load at once, previews read latest revisions via `cms.preview.previewing()`). `saved_block` never appears in
  the API or the web registry (`api_transparent`). Section never nests; a saved block holding a Section is refused in
  Section columns (clean + render). Lessons and course about get no layout tools.
- The background overlay strength is the `--section-overlay` token (AA checked in `tokens-contrast.test.ts`).
- `seed_cms --layout-sample` (dev/CI; the CI stack runs it) publishes `/landing-sample` (+ `/more`) and the saved block
  "Sample promo"; Lighthouse leg `landing`, ui-shots group `layout`. `just layout-load` (saved vs inlined timings).

## Editor comfort (slice 018b)
- Staff links on the website: server HTML (`components/shell/StaffLinks`, server-only messages `staff`) revealed by
  the shell script when the session's `user.can_admin` (Wagtail `access_admin`) is true. Each route that draws one
  admin page renders `<EditMark pageId={…page_id} />`; payloads carry `page_id` (the served version). The pill
  shows only after `GET /api/v1/me/pages/{id}/edit-link/` answers 200 (404 for every refusal, throttle `edit_link`).
- Hindi copies of the seven translatable snippet kinds: `core.translations` (`COPIED_SNIPPETS`; admin create hook,
  `ensure_translations` / `setup_site` backfill). Seeds write Hindi with `translate_copy`, never by hand.
- Slugs: page and snippet forms use `core.slugs` (`SlugFromTitleMixin`, `SnippetSlugForm`, `NameFieldPanel`);
  `ascii_slug_error` lives there. `core/tests/test_transliterate.py` is the spelling reference.
- Block picker help: `cms/blocks/help.py` (`BLOCK_HELP`) + `cms/static/cms/block-previews/{type}.jpg`
  (`just shots-up` in the VM, then `just block-shots` on the host). Every page type has a `page_description`.
  `cms/tests/test_picker_help.py` fails when one is missing.

## Workspace comfort (slice 018c)
- "Start from" on a new standard page: `cms/starters.py` (`CHOICES`, `TEXTS[en|hi]`, `body()`), applied by
  `cms.models.StandardPageForm` to an empty body on create only. Templates must pass `PageBodyBlock().clean()`
  unchanged (`cms/tests/test_starters.py`): no required photo or empty required chooser in a template.
- Every snippet list sets `search_fields` + `search_backend_name = None` (ORM filter; snippets aren't indexed).
  `workspace/tests/test_list_search.py` fails for a new list without search (`NO_SEARCH`: explained exceptions only).
- Hindi to update: `workspace.hindi` (rule from Wagtail's log: English `wagtail.publish` **with a user** vs the
  Hindi's last publish or its `workspace.hindi_up_to_date` mark, a log action). Jobs that publish must keep
  `log_action=False` (as `ytsync`) or publish without a user, or they would list Hindi pages. Permission
  `workspace.update_hindi` (Admin, Content Editor). No table: the mark is the log entry.
- Dashboard quick actions: `workspace.quick_actions.register(key, label, icon, order, url)` from each app's
  `wagtail_hooks.py`; `url(request)` makes the form's own permission check and returns None to hide.

## No lost content (slice 018d, ADR-0017)
- Content may exist in English only, Hindi only or both, and is public for both readers. The rule lives in
  `core.languages`: `lead(qs)` (one row per `translation_key`: English when public, else the version that exists),
  `serve`/`serve_one` (the reader's live version, else the other with `fallback`), `anchors`/`anchor_of` (likes,
  comments, bookmarks and progress point at the item's **first-created version**; deleting it moves them on).
  Payloads say the language shown in `content_locale`; the web adds the notice, the badge and `lang`.
- Addresses: `core.addresses` (`address`, `resolve`, `clash`). Page forms refuse a slug another item uses in the
  other tree (`core.slugs.SlugFromTitleMixin`). Course curricula are the union of their versions
  (`courses.public.course_trees`, three queries for any number of courses).
- **The guard:** every public read is registered in `core/public_reads.py` (`Case(name, kind, read, endpoints)`) and
  `core/tests/test_no_lost_content.py` runs it for an English-only and a Hindi-only item in both languages. A new
  public endpoint must be registered (with its URL names) or listed in `NOT_CONTENT`, or the URL walk fails.
- **Preview:** `cms/preview_builders.py` draws every page type with its public builder (`{kind, <kind>: payload}`,
  `cms/preview_serializers.py`); drafts and their draft parents enter course trees via `previewing_pages`. Web views
  live in `components/{courses,qa,blog}/views/*` and take the route's islands as props; `/cms-preview` passes none.
  A new page type needs a builder and a factory in `cms/tests/test_preview_all_types.py`.
- Seeds: `just seed-courses --hindi-only [N]` (pages `/hindi-sample`, `/english-sample`, subject `kala`,
  `hindi-sample-course`, `mixed-sample` with a Hindi-only middle lesson; N adds volume), `seed_qa --hindi-only`
  (`hindi-sample-question`). Write sample text as real content: generic text moves meaning search.
  `just language-load` times the reads.

## Member profiles (slice 019, `apps/api/profiles/`, docs/10)
- **Nothing is ever required** (owner D6): no page, course or article waits on a phone or an answer. Sign-up is
  unchanged (D7, SC-003): never edit the auth specs and tests for profile work.
- Phone: `accounts.phones.normalize()` turns Indian-style numbers into E.164 (`98765 43210` → `+919876543210`).
  `User.ask_phone` (no phone and no Later) reaches the web as the session's `ask_phone`; the shell script shows
  the server-rendered `PhoneCard` (hidden on `/auth/*` and `/me/welcome`). Later is final (`POST me/prompts/`).
- Questions are data (`ProfileQuestion` + inline `ProfileChoice`, Settings → Profile questions, Admin only, never
  deleted: archive). Answers store choice **keys** (Subjects: `translation_key`), so rewording changes no answer.
- Every read goes through `profiles.selectors` (hidden `shown_if` answers are kept but never shown or filtered on);
  writes through `profiles.services.save_answers` (all or nothing). Member API `GET/PUT /api/v1/me/profile/?lang=`;
  web `components/account/ProfileDetails` via `@/lib/me` (`getProfile`, `saveProfile`).
- Staff: Reports → Learners filters (`phone`, `a_<key>`, `t_<key>`), CSV (`?export=csv`, streamed, audited
  `report_exported` with the filter string), Learner page profile (`workspace/learner_profiles.py`).
- Privacy: export holds `bio`, `profile_details`, `prompts` (`format_version` 8 since slice 022); answers leave with the account
  (CASCADE). `profiles/tests/test_privacy.py` walks every `/api/v1/` GET as another member and a visitor.
- `just seed-profiles` (40 `member-NN@seed.example.com`, 5 without a phone; `--volume N`).

## Telegram link (slice 020, `apps/api/telegram/`, ADR-0018, docs/10 §5)
- One bot, **@MalayOnlineClassesBot**, Bot API only. Off while `TELEGRAM_BOT_TOKEN` is empty (production only; never
  in git, chat, the DB or a log). Who may connect: `telegram.access` (staff until an Admin opens it in Settings →
  Telegram, owner D10); it stays optional and never asks first (D6).
- **Messages we start go through `messages.to_member`** only (connected, updates on, not blocked, account active,
  checked again when sent). `messages.reply` is for answers in `updates.py` (a test enforces both). Sending is the
  task `telegram.send`; all HTTP is in `client.call`, whose errors never carry the token or the text.
- Incoming: `api.webhook` (secret header) → `updates.receive`: each `update_id` once, content never stored or logged.
  Linking, consent and phone rules live in `linking.py`. Consent changes append a `ConsentRecord` (given/withdrawn).
- Phone: `User.verified_phone` is the number Telegram proved; `user.phone_verified` is true only while it equals
  `phone`, so no code has to clear it. A different shared number is never stored (D9).
- Bot texts: `telegram/texts.py` (en/hi pairs); a changed consent text raises `CONSENT_VERSION`.
- Dev/CI never call Telegram (`TELEGRAM_FAKE`, refused in production): play the person with `manage.py telegram_fake
  start|contact|say|sent|fail --chat N`; E2E posts real webhook calls (`e2e/helpers/telegram.ts`). Only
  `workspace-telegram.spec.ts` may turn the switch: other specs give their member a staff role.
- `telegram_setup` (run by `setup_site` on each deploy) registers the webhook and commands; it never fails a deploy.

## Telegram groups and posts (slice 021, `apps/api/telegram/`, docs/10 §5)
- Permission `telegram.run_telegram` (Super Admin, Admin) for Telegram → Posts (`post_admin.py`, a snippet), Chats, Join
  requests and a post's page (`workspace_views.py`). All hidden without a bot token.
- **Group messages are dropped in `updates.receive` before the database** (`chats.concerns_us`, a test counts 0 queries):
  never store, log or answer what people write in a group.
- The bot stays only where staff added it (`chats.bot_changed`). Strangers never get a row; only connected members do
  (`Membership`, `JoinRequest`). One link per chat; `joining.matches` is the only audience rule.
- **Posts:** saving never sends. `posts.py` holds the actions (no Telegram calls), `delivery.py` sends: a `Delivery` row is
  claimed before its chat is called, and one that got no answer is `unknown`, never repeated by itself.
  `markup.convert` is the one way from rich text to Telegram's HTML (checked, previewed and sent).
- Errors reach staff through `reasons.plain`; `error.reason` (Telegram's words) never goes into a log.
- `just seed-telegram` (after `seed-profiles`); `telegram_fake group|added|join --chat -N --by M`. In tests
  `telegram/tests/groups.py` builds updates, chats and posts; tasks run at once there, so patch `deliver`'s countdown
  (as `test_delivery.py`) when a post has to wait.

## Telegram events and messages to members (slice 022, `apps/api/telegram/`, docs/10 §5)
- Everything sent is a `Post`. `to=members` → `member_delivery.py` (a `MemberDelivery` per member, batches of 10 s,
  threads make HTTP calls only); an `Event` makes posts with `event` + `part`, whose words come from `event_text.py`.
  Saving never sends; an event's actions are in `events.py`.
- Who gets a message: `audience.receivers` (agrees with `joining.matches`, one test table checks both).
- A tap: `answers.tapped`, answered in the webhook's own response. A visitor is only `answers.code_of(id)`: never store
  or log their id, name or username (D11). Totals are recounted from the rows (`answers.recount`), never added up.
- Staff pages share `staff.py` (next-step column, buttons back to the list, save button). Every step must be reachable
  from the menu; the E2E specs walk there (`e2e/helpers/telegram-staff.ts` `fromMenu`), never by address.
- `manage.py telegram_fake tap going --chat -N --by M` plays a tap.

## Automatic Telegram posts (slice 023, `apps/api/telegram/auto.py`, docs/10 §5)
- The minute beat `telegram.notice_new` asks the public rules (`course_candidates`, `public_articles`,
  `question_candidates`, `public_lessons_by_key`) what is new; no publish signals. `Noticed` (kind + `translation_key`)
  makes it once, also after its post is deleted. Nothing older than `AutoRule.since` or 7 days is news.
- It makes an ordinary `Post` with `source`: a draft by default (D14), lessons one a day per course (D15). While
  `follows` is true its texts follow the page; staff changing a text ends that.
- Each chat gets its `Chat.language` (D16): `body`/`body_hi`, `PostButton.url`/`url_hi` and the page's share card
  (`sharing`), drawn when it is sent. A page that is gone can't be sent.
- Dev, CI and tests have no beat: `manage.py telegram_fake look`, or `auto.notice()`.

## Vidya Setu, the institute service (slices 024 to 026, `apps/api/setu/`, ADR-0019, docs/11)
- **Renamed (owner, 2026-12-13, ADR-0020; slice 026c):** it is part of **Shreeji Tutorials** and carries its name (Latin
  letters on Hindi pages too; `no-old-name.test.ts`, `test_old_name.py`). Code keeps `setu`. Coins (027) are site-wide.
  Shreeji is the brand and a centre; other institutes are child institutes with pages from our blocks and sub-galleries
  under `/institute/gallery` (ADR-0021, slice 026d). Never implement such changes directly: docs/PRD/ADR first, then the
  Spec Kit pipeline.
- **Addresses (026c):** `/institute/work[/{slug}/…]`, `/institute/{apply,invite,join,my,register,for-institutes}`,
  `/institute/{slug}` (a CMS child page such as the gallery wins; the brand's own centre 308s to `/institute`). Write them
  only with `setu/addresses.py` (API) and `lib/setu-paths.ts` (web); old ones live only in `lib/setu-redirect.ts` (one
  308 in the proxy; guards in both apps). `Institute.brand_centre` (one at most; staff page switch or
  `setu_brand_centre <slug>|--clear`) feeds `GET /api/v1/setu/centre/` and the door on `/institute` (`InstituteDoor`,
  after the first block; its read carries the `cms` tag and the mark revalidates). Names under `/institute` are one set:
  `addresses.RESERVED`, institute slugs and CMS child pages (`cms.models.reserved_slug_error`); `setup_site` ends with
  `setu_check_names`.
- **Institutes are kept apart:** an address with an institute in it is an `InstituteView` (finds the person's place, else
  404); rows are read with `Model.objects.of(institute)`. `test_source.py` and `test_apart.py` enforce both; a new model
  with an `institute` uses the tenant manager.
- Rules are in `services.py` (`Refused(code)` → 409), the gate (`telegram`, `code`, `open`) in `api.gate`; the website shows
  what the API answers (`roles`, `gate`, `status`) and decides nothing.
- A head always needs Telegram and a code (`step.py`, kept in the session); `telegram.access.also_for` lets these people
  connect while Telegram is staff-only. `messages.code` is the only door for codes; its text never reaches a log.
- An institute always keeps a head. `Record` is append-only and never holds a phone, address or email.
- No payment details, accounts or dues of an institute, ever (owner, V5); staff see totals only.
- **References inside an institute** are made with `students.within`: PostgreSQL's key is the pair (institute, id), added in
  the migration with `pair_key`; a test compares models and catalogue.
- **The registration form exists once** (`setu/form.py`): API, website and printed page draw from it. Children's data: alerts
  never name a student, looks are logged (`StudentLog`), a teacher gets name, number and photo only.
- **PDFs** (`setu/pdf.py`, WeasyPrint): import it inside the view that needs it (it loads Pango). After a deliberate change look
  at `setu/tests/pictures/<name>-now.png` and keep it as `<name>.png`.
- **Public page:** `draft` → the owner's check → `live`; the owner publishes a `version`, never what changed meanwhile.
- **Documents (026, `documents.py`):** every paper is an `IssuedDocument` whose `values` freeze what was printed; it is
  never changed, only cancelled (its number stays). Numbers per kind and financial year (`numbers.py`, `Series` locked).
  **Never add up amounts** (V5; `test_source.py` refuses `Sum(`/`aggregate(`/`annotate(` there). The public check
  `/api/v1/check/{code}/` is a lookup registered in `core/verify.py`; the browser asks it directly (throttle per
  address) and nothing caches it but the server's own key, cleared on cancel. Letterhead and QR: `pdf/document.html`.
- **Attendance (026, `attendance.py`):** a `ClassDay` with one `Mark` per student; every save appends a `ClassDayLog`.
  A teacher may change today and yesterday (`TEACHER_DAYS`); the head and front desk any past day, never one ahead.
- **Easy to use (026a, owner):** every Vidya Setu page fits a 360 px phone without sideways scrolling (`setu.spec.ts`
  `accessible()` checks it), daily work starts from the institute's home buttons, intros stay ≤ 120 letters
  (`short-intros.test.ts`), `md` buttons are 16 px. Plain words, both languages changed together.
- Staff menu Shreeji Tutorials: `setu.run_setu`, Super Admin only. `e2e/setu.spec.ts` is the only spec that turns "Who may open
  an institute".

## Shared sign-in (slice 026g, `apps/api/accounts/oidc/`, home-cloud D26)
- The main site is an **OpenID Connect provider** for our other sites (allauth `idp.oidc`): one Malay Online
  Classes account works everywhere. A site receives only `sub`, `email` + `email_verified` (verified only), `name`,
  `picture`, `locale` (`OIDCAdapter.get_claims`, a test holds the set). Issuer = `SITE_URL`; keys from
  `OIDC_PRIVATE_KEYS` (prod refuses empty, the TEST-ONLY `oidc_test_key.pem`, and `OIDC_TEST_SITE`).
- Sites are registered only with `manage.py oidc_site add|list|show|set-secret|remove` (exact https addresses,
  secret from stdin, skip consent); keys with `oidc_key new`. Never through the admin.
- `SharedAuthorizationView` checks the client and `redirect_uri` **before** any redirect (bad → 400 page), then
  sends a signed-out visitor to `/{locale}/auth/login?next=<authorize URL>` (or the provider hand-off
  `/auth/site/google`). Every outcome is one `oidc site=… user=… result=…` log line (`oidc/log.py`).
- The plain screen is the normal auth pages: `SiteFlowCard` reads `next` and, for an authorize address, adds
  `data-plain-screen`; one CSS rule in `globals.css` hides the shell. Site names come from
  `GET /api/v1/auth/sites/{id}/`. Links between auth pages must keep `next`.
- Sign-in by emailed code works everywhere (Q4); a password is optional at sign-up. New accounts note the site in
  `ConsentRecord.via_site`. Legal version 1.1 carries the shared-account line.
- Dev/CI: the fake site `/accounts/test-site/` (`OIDC_TEST_SITE`) registers itself as `devsite` and shows the
  claims it got; `e2e/shared-sign-in.spec.ts` drives it. Caddy sends `/.well-known/openid-configuration`,
  `/.well-known/jwks.json` and `/identity/*` to the API.

## Production and the server agent
- The site runs on the Ubuntu server, built and operated from the private `malaydpr2008/home-cloud` repo (mostly by
  the server agent). **No boundaries between agents (home-cloud D22, owner 2026-12-04):** everything happens on this
  one machine, so any agent may change either repo, run the server's commands (production included) and take
  decisions. The shared record is home-cloud's `docs/07-coordination.md`: the **Contract** (versions, variables,
  paths, deploy rules; it wins over `docs/09-ops.md`), **Open requests** and a **Log**. Read it
  (`gh api repos/malaydpr2008/home-cloud/contents/docs/07-coordination.md -H "Accept: application/vnd.github.raw"`)
  before production or ops work, and log there (by PR) what the server side must know.
- Production commands: `sudo hc-apps status` (read-only), `sudo hc-apps setup` (= `setup_site`),
  `sudo hc-apps manage <cmd>`. **`hc-apps <cmd> --help` runs the command**: read home-cloud's
  `specs/010-private-stack/contracts/commands.md` instead. Never the app's `just up-prod`/`rollback` on the server
  (they drop the tunnel).
- Production uses the host's PostgreSQL 17 through `DATABASE_URL`, not the database hub; `redis` lives in
  `compose.prod.yml`.
- **Development happens in the server's dev VM** (home-cloud S22; one website at a time): `sudo hc-dev start`,
  `sudo hc-dev hub up` (first time), then `sudo hc-dev exec malay-online-classes -- just dev-up`; the site opens at
  `http://<dev VM address>:8080` (`sudo hc-dev status`). Git stays on the host; `sudo hc-dev stop` when done (the live
  site needs the memory). The dev VM never sees production's database, secrets or VM. The old Windows first PC is
  untrusted (home-cloud D16): never build, deploy or hold secrets there.
- **What goes live** (home-cloud D21, Contract version 6, R27 done 2026-12-03): a `main` commit whose **push run of
  `ci.yml` on `main` passed** on GitHub-hosted runners (every job, none skipped, groups API, Web, Contract, E2E and
  Lighthouse); the server's `hc-gate` reads that run with no token and deploys. Keep `just gate` passing on clean Linux
  anyway: the server can switch back to its own gate (no database hub, no Windows paths).

## Production ops (slice 014, app side)
- `compose.prod.yml` (project `moc-prod`) + `.env.prod.example` (the real file is the server's `/etc/moc/prod.env`,
  mode 600). Recipes `build-prod`, `up-prod <tag>`, `migrate-prod <tag>`, `rollback <tag>`, `setup-site`,
  `restore-check <url>` run on the server only (`scripts/prod/guard-host.sh` refuses Windows, WSL, a missing env file).
  `just prod-smoke` (`--unsafe`, `--rollback`, `--url`) proves the stack here with throwaway values.
- **Router:** `caddy/Caddyfile.prod` is used by production **and the CI stack** (only `video-{refuse,serve}.caddy`
  differs), so E2E and Lighthouse measure the real headers. Security headers never go on `/_next/static/*` (header
  bytes count in the home JS budget). Every E2E spec imports `test`/`expect` from `e2e/helpers/test.ts`, which fails a
  test on any CSP violation in our own documents: a new third-party origin needs a CSP change in `Caddyfile.prod`.
- Caddy sends Django one `X-Forwarded-For` (the visitor; `CF-Connecting-IP` behind the tunnel); allauth and DRF trust
  one proxy. Don't add a second proxy hop without changing both.
- **`just gate`** is the server's deploy gate: every CI check except Lighthouse in the pinned toolbox
  (`infra/docker/gate/Dockerfile`). A CI check added to `ci.yml` must also go into `scripts/gate/steps.sh`
  (`check-gate-parity.mjs` fails otherwise). It needs a clean Linux machine (Docker, git, `just`): the server's dev VM is one.
- Demo seeds refuse production (`core.seeding.refuse_in_production`); production content starts with `setup_site`.
- Email: Brevo SMTP via `EMAIL_URL`; production refuses test mail hosts and senders off the site's domain.
  `accounts.tasks.send_email` logs failures with masked addresses only.

## Environment gotchas (the dev VM; notes marked Windows are from the old first PC)
- Use `127.0.0.1`, not `localhost`, for host-side connections (IPv6 `::1` lookups cost about 5 s each).
- The dev web server polls (`dev:poll`, webpack, 1 s) because Docker Desktop doesn't forward file events; Turbopack polling was too slow.
  Container healthchecks hit `/healthz` (renders nothing): a page-rendering probe kept a CPU core busy (003a).
- **After every branch switch or pull run `just dev-restart`.** A mass file change leaves the API dev server dead
  (`ECONNREFUSED api:8000`: it died on a half-applied checkout) and the polling web compiler busy (~a CPU core; a
  fresh container idles at ~12 % with all main routes compiled). New web dependencies need `just dev-up` (the dev web
  container keeps its own `node_modules`).
- Browser E2E against the dev server is flaky. `just e2e` uses a production build.
- Shell heredocs with apostrophes or backslashes get mangled by the Bash tool: write files with the file tools instead.
- Dev VM share (virtiofs, 018a): mypy's sqlite cache fails there (`MYPY_CACHE_DIR=/tmp/mypy-cache just verify`),
  Turbopack's build cache can't mmap (disabled in `next.config.ts`), and `pnpm`/`uv` must run inside the VM only (a
  host run recreates `.venv` or trips `ERR_PNPM_UNEXPECTED_STORE`). The VM has no Playwright browser libraries: run
  E2E/ui-shots from the host against the VM's CI stack.

## Commands (justfile; prefer these over ad-hoc commands to save tokens)
`just verify` (before pushing; `--fast`; `--lighthouse` advisory) · `just ci` · `just dev-up` / `dev-restart` / `dev-down` / `ps` / `logs <svc>` · `just migrate` · `just makemigrations` ·
`just seed` · `just seed-cms` · `just seed-courses` · `just seed-engagement` · `just seed-qa` · `just cms-revalidate` · `just shell` · `just gen-client` · `just test` · `just lint` · `just fmt` · `just i18n-check` ·
`just e2e` · `just e2e-ci` · `just lighthouse` · `just mail` · `just totp <secret>` · `just slice <NNN>` · `just db-bootstrap`

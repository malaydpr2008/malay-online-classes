# 08 · Vertical Slice Roadmap

Each slice is one Spec Kit feature: `/speckit-specify "<slice brief>"` → `/speckit-clarify` →
`/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement`.
The **Brief** column is the starting input for `/speckit-specify`. The `slice-kickoff` skill
feeds it in automatically.

Status: ⬜ not started · ⏸ deferred · 🟨 spec · 🟦 in progress · ✅ done

| # | Slice | Depends on | Status |
|---|---|---|---|
| 000 | Foundation | — | ✅ |
| 001 | Accounts & auth | 000 | ✅ |
| 002 | CMS core + Home | 001 | ✅ |
| 003 | Course structure & catalog | 002 | ✅ |
| 004 | Video pipeline & player | 003 | ✅ |
| 005 | Learner progress | 004 | ✅ |
| 006 | Engagement (likes, comments, moderation) | 005 | ✅ |
| 007 | Video Q&A | 004, 006 | ✅ |
| 007a | YouTube playlist sync | 004, 007 | ✅ |
| 008 | Sharing & SEO | 003 | ✅ |
| 009 | Donations + Goals/About pages | 002 | ✅ |
| 010 | Search & recommendations | 003, 007 | ✅ |
| 011 | Institute I: programs, batches, enquiries, admissions | 001, 002 | ⛔ replaced by 024–031 (owner, 2026-12-11; `docs/11-vidya-setu.md`) |
| 012 | Institute II: fees, payments, receipts | 011 | ⛔ replaced by 024–031 (owner, 2026-12-11; `docs/11-vidya-setu.md`) |
| 013 | Institute III: attendance, results, portal, announcements | 012 | ⛔ replaced by 024–031 (owner, 2026-12-11; `docs/11-vidya-setu.md`) |
| 014 | Production ops | 000 (any time after 004) | ✅ (app side `specs/014-production-ops/`; server Part B: home-cloud R14, 2026-11-11) |
| 015 | Admin workspace & dashboard | 008 | ✅ (`specs/015-admin-workspace/`) |
| 016 | Public redesign & home page (UI library ADR, Shreeji Tutorials band) | 002, 009 | ✅ (ADR-0015: shadcn/ui) |
| 016a | Site-wide visual refresh (shadcn/ui) | 016 | ✅ (`specs/016a-visual-refresh/`; CI Lighthouse and Owner sign-off: validation.md) |
| 017 | Shreeji Tutorials page (`/institute`) | 016a | ✅ (`specs/017-institute-page/`) |
| 018 | Blog (thousands of articles, en/hi, writers, likes and comments) | 006, 008, 010, 016a | ✅ (`specs/018-blog/`) |
| 018a | Layout tools for editors (section/grid, saved blocks, button and card styles) | 018 | ✅ (`specs/018a-layout-tools/`) |
| 018b | Editor comfort (admin links on the site, block and page type help, Hindi snippet copies and slugs) | 018a | ✅ (`specs/018b-editor-comfort/`) |
| 018c | Workspace comfort (page templates, list search, Hindi to update, dashboard quick actions) | 018b | ✅ (`specs/018c-workspace-comfort/`) |
| 018d | No lost content (two-way en↔hi fallback everywhere; live preview for every page type) | 018c | ✅ (`specs/018d-no-lost-content/`; SC-004 cost accepted: validation.md) |
| 019 | Member profiles: phone once signed up, optional profile details, profile page, profile filters and export in Reports → Learners | 001, 015 | ✅ (`specs/019-member-profiles/`; load timing at 10,000 accounts owed: validation.md) |
| 020 | Telegram link: bot, webhook, link code, phone verification, `/stop`, consent | 019, owner: bot created (O1) | ✅ (`specs/020-telegram-link/`; live for staff; waiting for the lawyer's check before it opens to members) |
| 021 | Telegram workspace I: chats, join links and requests, posts (compose, schedule, edit, pin, delete) | 020 | ✅ (`specs/021-telegram-workspace/`) |
| 022 | Telegram workspace II: events with reminders and answers, messages to members, saved texts | 021 | ✅ (`specs/022-telegram-events/`) |
| 023 | Automatic Telegram posts for new courses, lessons, articles and Answers | 021 | ✅ (`specs/023-automatic-posts/`) |
| 024 | Vidya Setu opens: institutes apply, the owner approves, people and roles, separate records, codes by Telegram | 020 | ✅ (`specs/024-vidya-setu/`) |
| 025 | Institute public page, courses, batches, registration with alerts, students, joining slips, parent accounts | 024 | ✅ (`specs/025-vidya-setu-students/`) |
| 026 | Institute documents (receipts, letters, identity cards, the check by QR) and attendance; no certificates | 025 | ✅ (`specs/026-vidya-setu-documents/`; merged 2026-12-11, PR #52; the owner's try with Shreeji owed) |
| 026a | Easier to use: Vidya Setu in the menus, straight in, the day's work first, 16 px buttons, plainer words | 026 | ✅ (`specs/026a-easier-to-use/`; PR #54; the owner's Hindi reading and the screens they find hard owed) |
| 026c | Vidya Setu becomes Shreeji Tutorials: one name everywhere, addresses under `/institute/…` with redirects, code keeps `setu` | 026a | ✅ (`specs/026c-shreeji-tutorials/`; ADR-0020; merged 2026-12-13, PR #55; the owner marks Shreeji's own centre after deploy) |
| 026b | A clearer site: menu in groups (Learn, Read, Shreeji Tutorials, Donate), no site-wide subheader, no empty doors, bigger text, site-wide text size | 026c | 🟨 spec (`specs/026b-clearer-site/`; approved, plan and tasks ready; building waits for the owner's go) |
| 026d | Child institutes under the brand: pages designed from our blocks, sub-galleries under `/institute/gallery`, the owner's check | 026c | ⬜ (ADR-0021) |
| 026e | Scriptures, starting with the Bhagavad Gita: chapters and verses, Sanskrit with Hindi and English meanings, search, share | 026b | 🟨 spec draft (`specs/026e-scriptures/`; waits for the owner's yes and answers) |
| 026f | Sutra: one compact premium look for every page and the admin (tokens, tiles on a 12-column bento grid, three densities, title bars, block Look settings, admin and preview restyled) | 026b | 🟨 spec (`specs/026f-sutra-design/`; approved and merged 2026-12-16, PR #60; owner chose serif headings; module-by-module refinement in `modules.md`; building waits for the owner's go) |
| 026g | One shared sign-in for all the owner's sites: the main site as OpenID Connect provider (allauth `idp.oidc`), Google straight from other sites, email code with no password everywhere (home-cloud D26) | 001 | ✅ (2026-12-18, PR #63; live: discovery, keys, strangers refused. Open: SC-001 phone check with community spec 007) |
| 027 | Programs, coin book, coin cards: scan → sign in or up → coins | 024 | ⬜ (2027-03-31) |
| 028 | Institute events with passes and reminders; news, gallery, visitors, newsletter | 025, 027 | ⬜ (2027-04-25) |
| 029 | Promotion: posters, institute directory, home page and Telegram promotion, reach report | 028 | ⬜ (2027-05-20) |
| 030 | Student and parent page, notices, questions | 026 | ⬜ (2027-06-10) |
| 031 | Ready for outside institutes: download and leaving, guides, load test | 030, owner: backup power, off-site copy, lawyer | ⬜ (July 2027) |
| 032+ | Game profile, challenges, lobbies, tasks, mobile game connection | 027, 030 | ⏸ planned with the owner after July 2027 |
| — | Bot inbox (members' messages to the bot) · badges on profiles · ranking tools | 022 | ⏸ (owner: "no hurry") |

---

### 000 · Foundation
- **Goal:** a running dev stack with a skeleton web and API that both talk to the existing Postgres and Redis.
- **Scope:** monorepo layout; `compose.dev.yml` (web, api, worker, beat, tusd, caddy) on the
  external network `shared_data_net`; Django project with settings split (base/dev/prod), custom User
  model, health endpoint, OpenAPI; Next.js app with Tailwind, shadcn/ui, design tokens
  (light/dark), next-intl en/hi, layout shell (header/footer/mobile tab bar);
  `packages/api-client` generation; justfile; pre-commit; GitHub Actions CI (lint, test,
  build, client diff); `.env.example`.
- **Out:** real features.
- **Acceptance:** `just dev-up` starts everything, `/` renders the shell in en and hi,
  `/api/health` is OK, CI is green.

### 001 · Accounts & auth
- **Goal:** users can sign up or sign in with email, Google or Facebook, and roles exist.
- **Scope:** allauth headless (browser and app clients), email verification by code, password
  reset, social login, profile (name, phone, language, avatar), `/me` settings, connected
  accounts, data export/delete request, seeded role groups, staff TOTP 2FA, Wagtail admin login,
  audit of staff logins, consent record at signup.
- **Out:** institute student accounts (slice 011).
- **Acceptance:** E2E sign-up and sign-in with email, mocked social flows in tests, staff
  without 2FA cannot reach admin.

### 002 · CMS core + Home
- **Goal:** the admin builds and edits pages from beautiful blocks, and the home page goes live.
- **Scope:** Wagtail headless API, page types (Home, Standard, Legal), SiteSettings, navigation
  and footer snippets, block library v1 (blocks 1–5, 10–16, 20, 23, 29, 32, 33), Next.js block
  registry, preview (draft mode), ISR revalidation webhook, wagtail-localize en/hi, `/dev/blocks`
  gallery, home page template.
- **Acceptance:** an admin edits the home page and publishes, the site updates within 10 s,
  Lighthouse mobile ≥ 90, and Hindi renders correctly.

### 003 · Course structure & catalog
- **Goal:** courses can be authored and browsed, starting with text lessons.
- **Scope:** Subject, Tag, Instructor, Course/Chapter/Lesson pages (formats series/masterclass/
  text), article lessons, resources, LearningPath, course landing, lesson reader, catalog with
  facets and URL filters, subject pages, redirects on slug change, blocks 6, 7, 17–19, 21, 22.
- **Acceptance:** an admin creates a 3-chapter text course in admin and it is browsable,
  filterable and readable in both languages.

### 004 · Video pipeline & player
- **Goal:** video lessons and masterclasses play smoothly.
- **Scope:** VideoAsset with providers (self, youtube), tus upload UI in admin, Celery ffmpeg HLS
  ladder, poster and sprite, status updates, Caddy HLS serving, player (hls.js) with speed,
  quality, captions, markers, PiP, keyboard support, masterclass page, marker paste-parser,
  transcript tab, block 14.
- **Acceptance:** a 2 GB upload survives a network interruption, the HLS output plays on
  Android Chrome and iOS Safari, and a YouTube provider lesson plays in the same UI.

### 005 · Learner progress
- **Scope:** LessonProgress API, resume, auto-complete rules, course progress, local→server
  merge on sign-in, My Learning, bookmarks, "Continue learning" rows.
- **Acceptance:** resume works across devices, and anonymous progress merges after sign-in.

### 006 · Engagement
- **Scope:** generic likes (threshold display from SiteSettings), comments with replies, edit
  window, report, pin, instructor badge, rate limits, profanity auto-flag, moderation queue in
  admin, notification to the instructor on a new comment.
- **Acceptance:** the like count is hidden at 24 and shown at 25, comments are visible to
  anonymous users, and a reported comment appears in the queue.

### 007 · Video Q&A
- **Scope:** Question model and admin, answers list and detail pages, user suggestion form and
  queue, comments and likes on questions, block 8.
- **Acceptance:** the admin publishes a question with a video answer, and a user's suggestion
  flows through the queue.

### 007a · YouTube playlist sync
- **Goal:** a course can be managed from a YouTube playlist, and the website follows.
- **Scope:** link a playlist to a course or chapter; a scheduled read-only sync through the YouTube Data API; YouTube owns
  each video's title, description, thumbnail and playlist order; the website owns chapters, Hindi text and publishing.
  New videos arrive as drafts. A video removed from YouTube shows as unavailable and alerts the editor.
- **Check first:** whether an API key can read unlisted videos, the API key setup without a card, and how Hindi titles
  work with YouTube's translations.
- **Acceptance:** a title edited on YouTube updates on the site after the next sync, a new playlist video appears as a
  draft, and a daily sync stays well inside the free quota.

### 008 · Sharing & SEO
- **Scope:** share sheet + Web Share API, UTM, ShareEvent tracking, `next/og` images per type,
  metadata, JSON-LD (Course, VideoObject, FAQPage, Organization, BreadcrumbList), sitemap(s),
  robots, hreflang, canonical URLs.
- **Acceptance:** previews validate in the Facebook Sharing Debugger and WhatsApp, and the Rich
  Results test passes.

### 009 · Donations + Goals/About
- **Scope:** blocks 24, 25, 11, 9, 30; UPI deep link and QR from SiteSettings; optional "I
  donated" form (DonationIntent) and donor wall; Goals/About/Donate page templates.
- **Acceptance:** the UPI intent opens payment apps on Android and iOS, and the QR scans correctly.

### 010 · Search & recommendations
- **Scope:** FTS + trigram index, embedding worker (multilingual-e5-small), related
  content, similar questions while typing, command-palette global search.
- **Acceptance:** typo queries and Hindi queries return relevant results in < 300 ms (p95).

### 011–013 · Institute I to III
Replaced by slices 024–031 (owner, 2026-12-11): the institute service Vidya Setu for many institutes, with reach, events and
organisation first and light academics. No fee plans, dues, payments or exam planning. Plan: `docs/11-vidya-setu.md`.

### 014 · Production ops
- **Scheduled now** (owner, 2026-11-10): deployment comes before the institute slices 011–013. Spec: `specs/014-production-ops/`.
  **Done:** app side (Part A, validation.md) and server Part B (home-cloud R14 Done 2026-11-11: deploy, public
  tunnel, restore drill, outage alert within 5 minutes). This repo builds the **app side** only; the server
  side (host, PostgreSQL 17, backups, tunnel setup, deploys, alerts) is the `home-cloud` repo's work. Both follow the
  Contract in the `home-cloud` repo, `docs/07-coordination.md` (requests R5 and R7 list this slice's deliverables, including `just gate` for the server's deploy gate).
- **Scope:** `compose.prod.yml`, cloudflared, Caddy prod config with security headers and CSP,
  gunicorn/uvicorn tuning, restic backups (DB + media) with a schedule and restore script,
  GlitchTip, Uptime Kuma, log rotation, a runbook.
- **Acceptance:** the public URL is served through the tunnel, a backup restore drill
  succeeds, and an outage alert fires.

### 015 · Admin workspace & dashboard
- **Scope (owner, 2026-11-15):** the Wagtail admin as the one staff workspace: branding, a dashboard on login
  ("needs your attention", KPIs: new learners, active learners, completions, top courses; a "getting started"
  checklist), a menu grouped by job, course analytics (started, completed, drop-off lesson) from our own progress
  data, read-only Learners and audit views.
- **Out:** Umami and anonymous page views (see Later); the institute panels (dues, enquiries today) come with
  011–013, which add their items to the dashboard's attention registry.
- **Acceptance:** the admin sees the KPIs on login.

### 016 · Public redesign & home page
- **Owner, 2026-11-15:** the public website's redesign uses the **Mantine** UI library (the staff admin stays Wagtail).
  The slice starts by measuring Mantine's cost on the home page (provider and stylesheet on every page; CI measures
  home JS at about 153,563 B of 153,600 B) and proposes a new budget and an ADR for the owner to approve. Mantine is
  not added to the web app before that.
- **Owner, 2026-11-27:** the home page introduces the partner institute, **Shreeji Tutorials**; the site keeps its
  name and domain. Plan: `docs/05-information-architecture.md` § Home page.
- **Scope:** the Mantine measurement and ADR; the home page composition (Shreeji Tutorials band, hero secondary
  button, header and Menu link "Shreeji Tutorials"); donations visible but small (compact strip, header and footer
  links, one line at the end of a course); a translatable "Partner institute" record (name, address, WhatsApp, phone, opening hours) in the Settings menu, apart from the site's own contact.
- **Acceptance:** the new home page passes `/ui-review` in en and hi, and CI holds the budgets (home JS, LCP, CLS).

- **Owner, 2026-12-02:** after the measurement (Mantine everywhere is 15.8 KB over the home budget), the UI library is
  **shadcn/ui on our tokens** (ADR-0015). Mantine is not used.

### 016a · Site-wide visual refresh (shadcn/ui)
- **Owner, 2026-12-02:** "a good looking website look for every page".
- **Scope:** the visual foundation (type scale, spacing, radius, shadows, refined tokens for light and dark); shared
  shadcn/ui components in `components/ui/` on our tokens (static ones server-renderable, Radix ones route-local client
  islands, ADR-0015 rules); applied to every public page: shell (header, tab bar, Menu, footer), home and CMS blocks,
  catalog and cards, course, lesson and player chrome, paths, masterclasses, Q&A, search, donate, auth and account pages.
- **Out:** the staff workspace (Wagtail), new features or content.
- **Acceptance:** every public route passes `/ui-review` in en and hi (light and dark); CI holds the budgets (home JS
  153,600 B, LCP, CLS) and AA contrast.

### 017 · Shreeji Tutorials page
- **Scope:** the `/institute` CMS page (`docs/05-information-architecture.md` § Shreeji Tutorials page): hero,
  achievements, teachers, programs as CMS content, results and testimonials, galleries with a student-work filter
  and the films showcase, upcoming batches, FAQ, block 28 (Contact & map, map on tap), `/institute/gallery`.
  Content comes from the owner (logo, photos with consent); sections without content stay hidden.
- **Depends on:** 016a (shared design). Blocks 26–27 and live program data stay in 011.
- **Acceptance:** a parent on a phone finds the teachers, programs, address and WhatsApp in under a minute, in
  en and hi; the page passes `/ui-review`.

### 018 · Blog
- **Owner, 2026-12-05:** "a page which can work as my blog which may contain thousands of articles", with many kinds
  of block designs. Built **before** the Shreeji Tutorials gallery. Design: `docs/05-information-architecture.md`
  § Blog; models `docs/03-domain-model.md` § CMS; blocks `docs/06-cms-blocks.md` (article block set, #37, templates);
  role `docs/04-roles-permissions.md` (Writer).
- **Scope:** `BlogIndexPage` and `ArticlePage` (Wagtail, en/hi, one-language articles allowed: ADR), `BlogCategory`
  and `Author` snippets, tags; the Writer role and the "Article review" workflow, scheduled publishing; article
  templates; `/blog` with featured article, paginated grid, category/tag/author lists; the article page (cover,
  reading time, table of contents, progress bar, text size, share bar, related articles); likes and comments
  (engagement kind `article`); search (kind `article`), sitemap section, preview cards, RSS; block #37 Article list
  and one `ArticleCard`; seeds (`just seed-blog`, with a `--volume` option for thousands of articles).
- **Out:** series, newsletter, members-only articles; the layout tools (018a).
- **Acceptance:** with 5,000 seeded articles, `/blog` and an article page hold the CI budgets (home JS, LCP, CLS) and
  a list page answers quickly from the API; a Writer drafts and submits, a Reviewer publishes, in en and hi
  (including a Hindi-only article); every new route passes `/ui-review` in en/hi, light and dark.

### 018a · Layout tools for editors
- **Owner, 2026-12-05:** editors get more design freedom inside the design system, for every page (the blog
  included), instead of a free-form page builder. Design: `docs/06-cms-blocks.md` § Planned layout tools.
- **Scope:** Section block (#38: themed band, set grid layouts of nested blocks), Saved block (#39: reusable snippet,
  edit once), button styles and sizes for every link button, card styles for grid blocks; `/dev/blocks` and `/dev/ui`
  show every option.
- **Acceptance:** an editor builds a new landing page from these blocks without code; AA contrast and the budgets
  hold; every option renders in en/hi, light and dark.

### 018b · Editor comfort
- **Owner, 2026-12-06** (working from the Admin account): no way into the admin from the site; no help when choosing
  a block; no Hindi authors or categories when writing a Hindi article. Design: `docs/05-information-architecture.md`
  § Staff workspace (way in, everyday comfort), `docs/06-cms-blocks.md` § Help in the block picker,
  `docs/03-domain-model.md` § Hindi copies of snippets, `docs/04-roles-permissions.md` § Implementation notes.
- **Scope:** `is_staff` in `/api/v1/me/session/`; staff-only "Admin workspace" item in the avatar menu and an
  "Edit this page" link on every CMS-managed page (shell script, en/hi); a `description` and an example screenshot
  for every block in the picker, a command that retakes the screenshots, a test that every block has both; a
  description for every page type; Hindi (other-language) copies created on save for Author, BlogCategory, Tag,
  Subject, Instructor, LearningPath, plus a backfill run by `setup_site`; slugs transliterated from Hindi titles;
  snippet slugs filled from names.
- **Out:** a per-block live preview inside the admin (the page Preview panel covers it); translating snippet text
  automatically; the workspace items of 018c.
- **Acceptance:** an Admin opens the workspace and a page's editor from the site in one click, a Learner sees
  neither link; every block in the picker and every page type in "Add child page" explains itself, and every block
  shows a picture; an author and a category created in English are choosable at once in a new Hindi article, on
  production after deploy too; a Hindi-titled article saves without typing a slug; home JS, LCP and CLS budgets hold.

### 018c · Workspace comfort
- **Admin review, 2026-12-06** (split from 018b on the owner's word): the larger staff-workspace frictions. Design:
  `docs/05-information-architecture.md` § Staff workspace (everyday comfort), `docs/06-cms-blocks.md` § Page
  templates.
- **Scope:** "Start from" templates for a new standard page (About, Contact, Subject landing, Campaign/landing);
  search, and filters where they help, on every snippet list; a "Hindi to update" attention kind (Hindi pages whose
  English version was published after their last update); dashboard quick actions (New article, New page, New
  course, Upload video, Add YouTube video), each shown only to people allowed to do it.
- **Out:** automatic translation of the stale Hindi text.
- **Acceptance:** a new About page starts from its template; every snippet list finds an item by name; editing and
  publishing an English page puts its Hindi version on the dashboard until the Hindi is updated; a role sees only
  the quick actions it may use.

### 018d · No lost content
- **Owner, 2026-12-08:** "We can not afford to lose content for this dual language issue." Found while answering
  the owner's report that a published article had vanished (it was live; the Hindi blog was still a draft and the
  blog page said "No articles here yet" under its only article: fixed in PRs #23 and #27, Hindi blog published).
- **Rule:** wherever one language is missing, the other stands in, **both ways** (Hindi missing → English;
  English missing → Hindi), on pages, lists, rows, feeds, sitemaps and search, with the language notice or badge.
  Already true for blog pages, lists and feeds, and for Hindi-missing CMS pages and courses.
- **Gaps measured (dev VM probe, 2026-12-08):** a page published only under the Hindi home answers "No page at this
  path" in both languages (paths follow the English tree); courses, chapters and lessons created only in Hindi have
  the same gap; `qa.public.public_questions()` reads English originals only, so a Hindi-only Question is never
  public. Production had no Hindi-only content on 2026-12-08.
- **Scope:** (1) Hindi-only (or English-only) content of every page kind gets an address and shows in both languages
  with the notice; a guard test fails for any public read that drops the other language. (2) **Live preview for
  every page type**: today only `BasePage` types preview (home, standard, legal, blog index, institute, gallery,
  donate); articles, courses section, courses, chapters, lessons, Answers section and Questions show "This preview
  has expired" (known since 007: the preview API takes `BasePage` only). Preview renders each with its real page
  layout; "expired" stays for genuinely old links, with a different message for anything else.
- **Acceptance:** a Hindi-only page, course and Question are reachable at `/hi/...` and `/...` (fallback notice);
  every page type's admin preview panel shows the draft; no public read loses content for language (guard test).

`/institute/gallery` (built in 017, still a draft) gets its content (institute photos, student work by program,
films by Malay Dixit) and is published, with any changes the owner wants once it is filled. Photos showing students
need the guardian-consent tick. Plan it with the owner after 018a: content only, or the next free slice number if it needs code.

### 019–023 · Member profiles & Telegram (owner, 2026-12-08/09)
The plan first drafted as a separate community site is part of this site (`docs/10-profile-and-telegram.md`, the
design, decisions D1–D7 and open questions; ADR-0018). Launch option: profiles (019) can go live before the
Telegram work, so people start registering early.

### 019 · Member profiles
**Read first:** `docs/10` §2–§4, §7 (Learners), §8, §11; slice 001's account contract.
Sign-up unchanged (D7); welcome card → `/me/welcome` (phone only, Save or Later); `ProfileField`/`ProfileAnswer`
with the starting questions, all optional (D6), as a "More about you" section on the existing `/me`, bio; data export and deletion
include them; Reports → Learners gains profile filters, the profile on its member page, CSV export (audited). **Acceptance:** sign-up plus phone in
about 1 minute, the existing sign-up tests pass unchanged; no public page asks for sign-in, phone or details first (E2E); filters on every field; no account can reach another member's phone or email (tests); the home
JS budget unchanged.

### 020 · Telegram link
**Read first:** `docs/10` §5, §6 (TelegramAccount, LinkCode, Update), §8; ADR-0018.
Spike against the Bot API docs (limits marked *check*); bot client, webhook with secret, fake Bot API for tests and
CI, `/me/telegram`, linking, phone sharing and verification, `/stop`, blocked-bot detection, consent record, bot
texts en/hi. **Acceptance:** link and verify on a real phone in < 30 s; a different number is not verified;
`/stop` stops messages.

### 021 · Telegram workspace I
**Read first:** `docs/10` §5 (groups, sending), §6, §7. `my_chat_member` → chats
with rights check; audience and join mode; one link per chat; join-request approval for registered members;
ban/unban/mute; forum topics; compose, schedule, preview, per-chat results, edit/pin/delete everywhere; sending
limits; attention kinds (join requests, failed sends). **Acceptance:** one post to 10 chats in < 1 min; delete
removes it from all; a non-member's join request is declined.

### 022 · Telegram workspace II
Events with announcement, reminders and RSVP buttons; broadcasts with a live count,
schedule, progress, failures and the weekly soft-limit warning (O8); templates. **Acceptance:** 5,000 fake linked
members in < 5 min within limits (fake Bot API); RSVP counts match taps.

### 023 · Automatic posts
Publishing a new course, article or Answer makes a Post for the chats chosen for that
kind, as a draft or sent at once (owner's choice per kind). New lessons: one post a day per course (D15).

### 024–031 · Vidya Setu, now Shreeji Tutorials (owner, 2026-12-11; renamed 2026-12-13)
**Read first:** `docs/11-vidya-setu.md` (plan, decisions V1–V17, part 10 for the shape of the code), ADR-0020 and
`docs/12-prd.md` §3.2. From slice 026c on, briefs and screens say Shreeji Tutorials, never Vidya Setu.

### 024 · Vidya Setu opens
A member of our staff applies for an institute (Telegram connected), the owner approves or declines, the head invites people
and gives roles, a code by Telegram guards the work area, the owner sees totals only and can pause. **Acceptance:** another
institute's person gets 404 on every address; an invite works once; an institute never loses its last head.

### 025 · Courses, registration, students, public page
Courses with batches; one registration form for website, counter and paper; accept into a batch; students with numbers, papers,
history and a list for Excel; joining slips for parents; the public page after the owner's check. Three deliveries: A1, A2, B.
**Acceptance:** PostgreSQL refuses a row across institutes; a slip works once; Hindi PDFs are compared as pictures; the owner
never publishes what they haven't seen.

### 026 · Documents and attendance
Receipts, admission and "studies here" letters, identity cards: numbered per financial year, fixed once made, cancelled but never
changed, each with a QR that anybody can check. Attendance on a phone; families see theirs. **No certificates** (owner,
2026-12-12: they come later in their own system, which reuses the numbering and the check). **Acceptance:** receipt numbers
without gaps under parallel use and across 1 April; no sum of receipts anywhere; 30 students marked in under 30 s; Hindi PDFs
compared as pictures.

### 026a · Easier to use
Its own step right after 026 (owner, 2026-12-11): few steps, plain words, big buttons, everything from the menu, Hindi as good
as English. Built 2026-12-12 from a walk through the screens: Vidya Setu in the picture menu and phone Menu, one institute
opens straight away, parts wrap instead of scrolling sideways, the institute's home shows the day's work, 16 px buttons and
shorter words. The screens the owner names as hard become a small step of their own (026b), as does the staff area.

### 026c · Vidya Setu becomes Shreeji Tutorials
Owner, 2026-12-13 (ADR-0020): everything people see says **Shreeji Tutorials** (Latin letters in Hindi too) instead of Vidya Setu, in
both languages: pages, menus, the staff menu, Telegram texts, emails and PDFs. The Shreeji Tutorials page `/institute` becomes
the door to registration, the student and parent page and the work area; the service's addresses move under `/institute/…`
and `/vidya-setu`, `/setu/…`, `/institutes/…` redirect permanently (old slips and QR codes keep working). Other institutes
may still join under the brand. The code keeps `setu` (app, models, tables, permission, `/api/v1/setu/`). Clarify first:
`docs/12-prd.md` Q1 to Q6. Comes before 026b, so that step works on the final names. **Acceptance:** no page, PDF, email or
bot text says Vidya Setu (a test scans the messages); every old address redirects once to its new one; no CMS slug under
`/institute` can take a reserved sub-path; existing E2E walks pass from the new menu entries.

### 026b · A clearer site
Owner, 2026-12-13: "Our site have very bad ux and accessbility … our header starts flooding so we should start making
categories." The step kept for the screens the owner finds hard, now for the public site. The header becomes four groups
(Learn: courses, paths, answers; Read: scriptures, blog; Shreeji Tutorials; Donate) with small panels; **no site-wide
subheader** (phones show no header links, and four groups fit one row), but a section bar inside Shreeji Tutorials and
Scriptures. Empty sections stay out of the menus and say what is coming; `/courses` lists courses with no filter; tab bar
labels 13 px, menus and footer 16 px; site-wide text size; no fake social links. **Acceptance:** axe clean on the main pages
and open menus in both languages; any section in 2 taps; home JS within budget; the owner's Hindi reading done.

### 026e · Scriptures: the Bhagavad Gita
Owner, 2026-12-13: "include a scripture section and start with bhagwat geeta." `/scriptures/bhagavad-gita/{chapter}/{verse}`:
Sanskrit (from a public-domain digital copy, checked against a printed edition), Roman letters, plain Hindi and English
meanings written for the site, previous and next, search by reference, Sanskrit or meaning, share cards. Chapters go live only
once reviewed. Audio later. **Acceptance:** 700 verses with per-chapter counts matching the printed edition; "2.47" and
"karmanye vadhikaraste" find the verse; axe clean; no JS added to the home page.

### 026d · Child institutes: their pages and galleries under the brand
Owner, 2026-12-13 (ADR-0021): Shreeji Tutorials is the brand and a centre; other institutes are its child institutes. A child's
page manager designs the public page `/institute/{slug}` from an allowed list of our blocks and layouts and uploads its own
sub-gallery `/institute/gallery/{slug}`; the brand gallery lists the live sub-galleries beside Shreeji's own. Everything waits for
the owner's check (a version, as in 025). Edited in the institute's work area, never in `/cms-admin/` (plan decides, ADR-0021).
**Acceptance:** a child page and gallery pass the other-institute test; a block outside the allowed list is refused by the API;
a photo showing students needs the guardian tick; nothing goes public before the owner's check; the page fits a 360 px phone.

### Later
Umami analytics (anonymous page views; needs a server service, a CSP change and room in the home JS budget) ·
React Native app (Expo, same API client) · certificates · quizzes · live classes · payment
gateway (Razorpay) · WhatsApp Business API · Bunny Stream provider · push notifications.

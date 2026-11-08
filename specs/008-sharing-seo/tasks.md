# Tasks: Sharing & SEO (Slice 008)

**Input**: `specs/008-sharing-seo/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Create the `sharing` app (`apps/api/sharing/`, `tests/`, `conftest.py` clearing the cache), register it and the throttle scope `share` (`30/min`) in `apps/api/config/settings/base.py`, and its API routes in `apps/api/config/urls.py`
- [X] T002 [P] Add `libraqm0` to every stage of `apps/api/Dockerfile` that runs Django (the two stages that install ffmpeg today) and rebuild with `just dev-up`; confirm `python -c "from PIL import features; print(features.check('raqm'))"` prints `True` in `moc-api-1`
- [X] T003 [P] Commit static fonts `Inter-Bold.ttf`, `Inter-Regular.ttf`, `NotoSansDevanagari-Bold.ttf`, `NotoSansDevanagari-Regular.ttf` (each < 500 KB, pre-commit limit) and `OFL.txt` under `apps/api/sharing/fonts/` (sources: rsms/inter release, notofonts hinted TTF)
- [X] T004 [P] Add `SEO_INDEXABLE` (default `false`) to the web env: `infra/docker/compose.dev.yml` (false), `infra/docker/compose.ci.yml` web build args and runtime (true), `.env.example`; read it in `apps/web/src/lib/seo.ts` as `INDEXABLE`
- [X] T005 [P] Route `/og/*` in `infra/docker/caddy/Caddyfile.dev` (used by dev and CI): serve `/srv/media{path}` with `file_server` when the file exists (`@og_cached file`), otherwise `reverse_proxy api:8000`; set `Cache-Control: public, max-age=31536000, immutable` on file hits
- [X] T006 [P] Add the `Share` namespace and `Metadata.siteDescription` (plan § en/hi strings) to `apps/web/messages/en.json` and `hi.json`; create `apps/web/src/components/sharing/server-labels.ts` on the `engagement` pattern; `just i18n-check`
- [X] T007 [P] Extend the ESLint `no-restricted-imports` group in `apps/web/eslint.config.*` so `src/blocks/**`, `src/components/shell/**` and `src/app/[locale]/[[...slug]]/**` can't import `@/components/sharing/client/*`; add `components/sharing/client` to `apps/web/tests/unit/import-guards.test.ts` (only the five content routes may import it)

## Phase 2: Foundational (blocks all stories)

- [X] T008 Write `apps/api/sharing/tests/test_cards.py` and implement `apps/api/sharing/cards.py`: `Card` (kind, key, locale, title, badge, colour, picture rendition id), `TEMPLATE_VERSION`, `version` = sha256(template version + inputs)[:10], `card_for_course/lesson/path/subject/question/page/site(...)` per research R3 (picture: course cover; lesson video poster, else course cover; path/Question poster when present), `card_url(card)` = `/og/{kind}/{key}/{locale}-{version}.jpg`, and `seo_image(card)` returning the existing image shape (`src`, `width` 1200, `height` 630, `alt` = title, `sources` [])
- [X] T009 Write the render tests in `apps/api/sharing/tests/test_render.py` (1200×630 JPEG < 300 KB; title wraps to ≤ 3 lines then ellipsis; `features.check("raqm")` is true; golden-image check of "बीजगणित की मूल बातें — क्षत्रिय, प्रश्न, कृषि, द्वार" against `tests/golden/hi-title.png` with a small pixel-diff tolerance; a mixed English/Hindi title uses both fonts; emoji and characters missing from both fonts are stripped, never drawn as boxes, and a `\( … \)` maths span is dropped) and implement `apps/api/sharing/render.py`: brand frame (navy base, saffron accent bar, logo mark, site name), subject-colour band, badge chip, title with Raqm layout split into script runs (Devanagari → Noto, other → Inter), picture on the right (cover-fit), quality 82; badges translated with gettext (`apps/api/locale/hi/LC_MESSAGES/django.po`)
- [X] T010 Write `apps/api/sharing/tests/test_og_view.py` and implement `apps/api/sharing/og_views.py` + `og_urls.py` (mounted at `/og/` in `apps/api/config/urls.py`): resolve `(kind, key, locale)` to public content (course via `courses.public`, lessons via `public_lessons_by_key`, Questions via `qa.public`, paths/subjects/CMS pages live), 404 otherwise; current version → render once, write to `MEDIA_ROOT/og/{kind}/{key}/{locale}-{version}.jpg`, delete older versions of the same card, answer 200 with immutable cache headers; outdated version → 301 to the current URL
- [X] T011 Add `apps/api/sharing/management/commands/og_check.py` (renders the card of one item per kind in en and hi into a temp folder and prints paths and timings) and the `just og-check` recipe

**Checkpoint**: `just og-check` renders correct Hindi and English cards. Run `just verify --fast`.

## Phase 3: User Story 1 - A shared link shows a rich preview (P1) 🎯 MVP

**Goal**: every public page has a complete head and a card. **Independent test**: per page type and language, read the head tags and open the image.

- [X] T012 [P] [US1] Point `seo.image` at the card in `apps/api/courses/api.py` (course, masterclass, lesson, path, subject payloads; `seo()` takes a `Card`) and add `lesson.published_at` (served page's `first_published_at`); update `apps/api/courses/tests/` assertions (image is the card URL, never null; `published_at` present)
- [X] T013 [P] [US1] In `apps/api/cms/api.py` `page_payload`: social image if set, else the `page` card (home uses `site/home`); update `apps/api/cms/tests/`
- [X] T014 [P] [US1] In `apps/api/qa/selectors.py`: Question `seo.image` = the `question` card; update `apps/api/qa/tests/`
- [X] T015 [US1] Add `GET /og/site/{name}/…` cards for `home`, `courses`, `paths`, `answers` (kind `site`) and expose their current URLs in the site chrome payload (`apps/api/cms/api.py`, `site.cards`), then `just gen-client`
- [X] T016 [US1] Write `apps/web/tests/unit/seo-metadata.test.ts` and add `pageMetadata({title, description, path, locale, locales, image, type, noindex, fallback})` to `apps/web/src/lib/seo.ts`: title, description (falls back to `Metadata.siteDescription`), canonical, alternates (T025 rule), `openGraph` (url = canonical, type, locale + alternateLocale, siteName, images with width/height/alt), `twitter: {card: "summary_large_image"}`, `other: {"fb:app_id"}` only when `NEXT_PUBLIC_FB_APP_ID` is set
- [X] T017 [US1] Use `pageMetadata()` in every public route's `generateMetadata`: `apps/web/src/app/[locale]/[[...slug]]/page.tsx`, `courses/page.tsx`, `courses/[course]/page.tsx`, `courses/[course]/[lesson]/page.tsx` (`type: "video.other"` for video lessons), `masterclass/[course]/page.tsx` (video.other), `paths/page.tsx` (add the missing robots handling), `paths/[path]/page.tsx`, `subjects/[subject]/page.tsx`, `answers/page.tsx`, `answers/[question]/page.tsx` (video.other); listing routes use the `site.cards` image
- [X] T018 [US1] Write `apps/web/e2e/seo.spec.ts` part 1: for home, a CMS page, catalog, course, masterclass, video lesson, article lesson, path, subject, answers list and Question, in en and hi, request the HTML with user agents `facebookexternalhit/1.1` and `WhatsApp/2.23`; assert `og:title`, `og:description`, `og:url` = canonical, absolute `og:image` answering 200 `image/jpeg`, `og:image:width` 1200 / `height` 630, `twitter:card`, all inside `<head>`; if any are streamed into `<body>`, extend `htmlLimitedBots` in `apps/web/next.config.ts` (R12)
- [X] T019 [US1] Add a re-publish check to `apps/api/sharing/tests/test_cards.py`: changing a course title, subject colour or cover changes `seo.image.src`; the old URL answers 301 to the new one

**Checkpoint**: US1 independently testable. Run `just verify` (E2E included), commit `feat: share previews with branded cards (008 US1)`.

## Phase 4: User Story 2 - Share in one or two taps (P1)

**Goal**: Share on the five content pages. **Independent test**: each option on each page type, en and hi, keyboard and mobile.

- [X] T020 [P] [US2] Write `apps/web/tests/unit/share-url.test.ts` and implement `apps/web/src/lib/sharing/url.ts`: `shareUrl(canonical, channel, campaign, startAt?)` (`utm_source` ∈ `whatsapp|facebook|copy|native`, `utm_medium=share`, `utm_campaign` = locale-less path without leading slash, `t=<seconds>`), `whatsappHref(text)`, `facebookHref(url)`, `shareText(kind, title, url, t)` using `textCourse|textLesson|textPath|textQuestion`
- [X] T021 [US2] Create `apps/web/src/components/sharing/ShareBar.tsx` (server): Share button with `popovertarget`, a native `popover` titled `sheetTitle` holding WhatsApp and Facebook links (`target="_blank" rel="noopener"`, UTM applied), a Copy link button, a read-only labelled URL field, a Close button, and the island; fixed-size button (no CLS); tokens only
- [X] T022 [US2] Create `apps/web/src/components/sharing/client/ShareEnhancer.tsx` (client, labels as props): on touch devices with `navigator.share`, the Share button calls it instead of opening the popover; Copy uses `navigator.clipboard.writeText` and announces `copied` in a polite live region, or focuses and selects the URL field with `copyFailed`; on video lessons a "Start at {time}" checkbox fed by `moc:video-time` rewrites all three links with `t=`; exposes an `onShared(channel)` hook (wired in US4). Keep it ≤ 3 KB gzip
- [X] T023 [US2] Render `ShareBar` on `courses/[course]/page.tsx` (secondary actions row next to Save), `masterclass/[course]/page.tsx`, `courses/[course]/[lesson]/page.tsx` (with start-at on video lessons), `paths/[path]/page.tsx`, `answers/[question]/page.tsx`
- [X] T024 [US2] Write `apps/web/e2e/share.spec.ts` (desktop and mobile projects): link hrefs with UTM per channel; Copy → "Link copied" announced; clipboard denied → URL field selected; `navigator.share` stubbed (desktop: absent → popover; mobile: called with title/text/url); lesson start-at adds `t=` and opening the link seeks; Hindi labels and `/hi/` URLs; keyboard open, Tab through options, Esc closes and focus returns to Share; axe on the open sheet; no Share on home, catalog, a CMS page

**Checkpoint**: run `just verify`, commit `feat: share sheet on content pages (008 US2)`.

## Phase 5: User Story 3 - Search engines find and understand the site (P1)

**Goal**: robots, sitemaps, canonical/hreflang, JSON-LD, Lighthouse SEO gate. **Independent test**: robots + sitemap URLs + Rich Results per page type.

- [X] T025 [P] [US3] Write `apps/web/tests/unit/seo-alternates.test.ts` and change `localeAlternates(path, locale, locales?)` in `apps/web/src/lib/seo.ts`: alternates `en`/`hi`/`x-default` only when `locales` has both; fallback pages get the English canonical and no alternates; canonical never has a query string; pass `translations` locales from every detail route
- [X] T026 [P] [US3] Write `apps/web/tests/unit/robots.test.ts` and add `apps/web/src/app/robots.ts` (R9): when indexable, allow `/`, disallow `/me`, `/auth`, `/cms-preview`, `/staff`, `/portal`, `/admin`, `/cms-admin`, `/api`, `/_allauth`, `/dev` and their `/hi/` forms, keep `/embed/` allowed, `sitemap: {SITE_URL}/sitemap.xml`; otherwise `Disallow: /`. Delete `apps/web/public/robots.txt`. In `apps/web/next.config.ts` add `X-Robots-Tag: noindex, nofollow` on all routes when not indexable
- [X] T027 [US3] Write `apps/api/sharing/tests/test_sitemap.py` and implement `apps/api/sharing/sitemap.py` + views/serializers: `GET /api/v1/seo/sitemap/` (sections with lastmod, empty sections omitted) and `GET /api/v1/seo/sitemap/{section}/` for `pages` (live, not noindex CMS pages incl. home, plus `/courses`, `/paths`, `/answers`), `courses` (incl. masterclasses), `lessons` (`public_lessons`, hidden YouTube lessons excluded), `paths`, `subjects`, `questions`; entry `{path, lastmod, locales}` with `hi` only for a live Hindi version; unknown section 404; `?page=N` pages of `SITEMAP_PAGE_SIZE` (40,000; the index lists `pages` per section) tested with a lowered size; assert bounded query counts; `just gen-client`
- [X] T028 [US3] Write `apps/web/tests/unit/sitemap-xml.test.ts` and add `apps/web/src/lib/seo/sitemap.ts` (XML builders, escaping) plus route handlers `apps/web/src/app/sitemap.xml/route.ts` (index, one `<sitemap>` per section page: `{section}.xml`, `{section}-2.xml`…) and `apps/web/src/app/sitemaps/[section]/route.ts` (accepts `{section}.xml`, `<urlset>` with `<lastmod>` and `xhtml:link` en/hi/x-default alternates when both exist); fetch via `serverApi()` with the `cms` tag; build without an API (empty index)
- [X] T029 [P] [US3] Write `apps/web/tests/unit/jsonld.test.ts` and create `apps/web/src/lib/seo/jsonld.ts` + `JsonLd.tsx` (R11): `organization(chrome)` (name, url, logo, sameAs from social links, contactPoint from settings), `website()`, `breadcrumbs(items)`, `course(...)` (moved from the course page; provider, offers free, hasCourseInstance), `video(playable, {title, description, publishedAt, url, locale})` (thumbnailUrl, uploadDate, ISO 8601 duration, embedUrl, inLanguage, markers → `hasPart` Clips with `?t=` URLs), `faq(items)`; `<` escaped as `<`
- [X] T030 [US3] Emit JSON-LD per page type: home Organization + WebSite (`[[...slug]]` when the page type is `home`); course Course + FAQPage (when FAQs) + BreadcrumbList; masterclass VideoObject + BreadcrumbList; video lesson VideoObject + BreadcrumbList (replace the inline builder); article lesson BreadcrumbList; path, subject, CMS page, Question (+ VideoObject) BreadcrumbList; all in the page language with canonical URLs
- [X] T031 [US3] Prevent a double FAQPage: pass `faqSchema={false}` context from the course page to body blocks so `apps/web/src/blocks/Accordion.tsx` skips its JSON-LD when the page already emits one; unit test in `apps/web/tests/unit/jsonld.test.ts` or the block test
- [X] T032 [US3] Extend `apps/web/e2e/seo.spec.ts` part 2: `/robots.txt` content (CI is indexable); `/sitemap.xml` sections; every sitemap URL answers 200, has a self canonical and no `noindex`/`X-Robots-Tag`; JSON-LD parses and has the expected `@type`s per page type; exactly one FAQPage on a course with FAQs; Hindi fallback page is noindex with English canonical and no hreflang
- [X] T033 [US3] Change `categories:seo` to `["error", { "minScore": 0.9 }]` in `apps/web/lighthouserc.json`; run `just lighthouse` locally (advisory) and note the result

**Checkpoint**: run `just verify`, commit `feat: robots, sitemaps, hreflang and structured data (008 US3)`.

## Phase 6: User Story 4 - Admins see what gets shared (P2)

**Goal**: anonymous ShareEvent and a Shares report. **Independent test**: share via WhatsApp and Copy, see both counted.

- [X] T034 [US4] Use `/new-api-resource sharing ShareEvent` for `ShareEvent` per `data-model.md`: `kind` char(12) choices `course`, `lesson`, `path`, `question`; `key` UUID; `channel` char(10) choices `whatsapp`, `facebook`, `copy`, `native`; `language` char(2) choices `en`, `hi`; `campaign` char(255); `created_at` timestamptz default now, indexed; indexes `(kind, key)`, `(created_at)`; no user/IP/UA/URL fields; create-only `POST /api/v1/share-events/` (AllowAny, throttle `share`, 204; 400 invalid; 404 non-public via `engagement.targets.resolve` or public paths; campaign derived from the content path) with tests in `apps/api/sharing/tests/test_share_events.py` (Visitor, Learner with CSRF, invalid kind/channel/language, non-public 404, 429, model field list has no personal data); `just gen-client`
- [X] T035 [US4] Write `apps/api/sharing/tests/test_report.py` and add the Shares report: `apps/api/sharing/reports.py` (Wagtail `ReportView`: per content title, kind, WhatsApp, Facebook, Copy, Native, total; date-range and language filters; CSV export) + `wagtail_hooks.py` (Reports menu item visible only with `sharing.view_shareevent`) + `site_setup.py` (grant `view_shareevent` to Admin, wired into the site setup command); Content Editor 403; staff 2FA policy applies
- [X] T036 [US4] Create `apps/web/src/lib/sharing/api.ts` (`recordShare(kind, key, channel, language)` via `browserApi()`, `keepalive`, errors swallowed) and wire `ShareEnhancer` `onShared`: WhatsApp and Facebook link clicks, Copy success, and native share only after `navigator.share()` resolves (no event on cancel); pass `kind`/`key` from each route to `ShareBar`
- [X] T037 [US4] Extend `apps/web/e2e/share.spec.ts`: a WhatsApp click sends one share-event request (204); a cancelled native share sends none; a failing endpoint (route-intercept 500) doesn't break sharing

**Checkpoint**: run `just verify`, commit `feat: anonymous share events and Shares report (008 US4)`.

## Phase 7: User Story 5 - Visits from shared links are attributed (P3)

**Goal**: UTM parameters never change the page. **Independent test**: open a shared URL with UTM.

- [X] T038 [US5] Extend `apps/web/e2e/seo.spec.ts`: a course URL with `utm_*` serves the same ISR page (same `x-nextjs-cache` behaviour) with a clean canonical; a filtered catalog URL with UTM added by hand keeps its filters and stays `noindex`

**Checkpoint**: run `just verify --fast`, commit `test: UTM attribution checks (008 US5)`.

## Phase 8: Polish & cross-cutting

- [X] T039 Add `just share-tunnel` / `just share-tunnel down` (R14): a `tunnel` profile service `cloudflare/cloudflared:<pinned version>` in `infra/docker/compose.ci.yml` running `tunnel --no-autoupdate --url http://caddy:80`; the recipe reads the `trycloudflare.com` URL from its log, rebuilds the CI web image with `NEXT_PUBLIC_SITE_URL` = that URL and `SEO_INDEXABLE=true`, prints the pages to check, and `down` removes the service
- [X] T040 [P] Update docs: `docs/05-information-architecture.md` § Sharing UX (cards rendered by the API, R1; copy/native UTM sources), `docs/02-course-structure.md` § 8 (no sitemap ping, R8), `docs/03-domain-model.md` (ShareEvent fields), `CLAUDE.md` § Sharing & SEO (slice 008) with the rules agents need (`seo.image` comes from the API, `pageMetadata()`, JSON-LD builders, share island is route-local, `SEO_INDEXABLE`, `just og-check`, `just share-tunnel`) and a note in `docs/09-ops.md` that the production Caddyfile (slice 014) needs the same `/og/*` route
- [X] T041 [P] Add the course and lesson pages to `just lcp-compare` if missing and record before/after (SC-005); record the island's gzip size and card render timing (SC-006)
- [X] T042 Run `/ui-review` on the course page and lesson page with the share sheet open (en and hi, mobile and desktop, dark mode)
- [ ] T043 Wrap-up via `/slice-wrapup`: CI green (`full-ci` label), then `just share-tunnel` and run the Facebook Sharing Debugger, a WhatsApp chat and the Rich Results test per page type (SC-001, SC-002); write `specs/008-sharing-seo/validation.md`; mark 008 ✅ in `docs/08-slice-roadmap.md`; note the final real-domain check owed to slice 014

## Dependencies

- Setup (T001–T007) → Foundational (T008–T011) → stories.
- US1 (T012–T019) needs T008–T010. US2 (T020–T024) needs only Setup (it uses page data that already exists) but its E2E runs after US1's metadata work. US3 (T025–T033) needs T016/T017 for metadata wiring; T027 needs T001. US4 (T034–T037) needs US2's island. US5 needs US2 and US3.
- Order of delivery: US1 → US2 → US3 → US4 → US5 → Polish.

## Parallel examples

- Setup: T002, T003, T004, T005, T006, T007 together after T001.
- US1: T012, T013, T014 (three API apps) together; then T015 → T016 → T017 → T018.
- US2: T020 alongside T021.
- US3: T025, T026, T029 together; T027 → T028.

## Implementation strategy

MVP = Setup + Foundational + US1: every page already previews correctly on WhatsApp and Facebook. Then US2 (the Share button), US3 (search engines and the Lighthouse SEO gate), US4 (tracking and report), US5 (attribution checks). One commit per story; `just verify` after each story with E2E.

## Phase 9: Convergence

- [X] T044 Fix the `/og/*` route in `infra/docker/caddy/Caddyfile.dev` so a card already on the media volume is served by Caddy (one `handle /og/*` block with a nested `file` matcher rooted at `/srv/media`; a named `@og_cached` handle never matched because Caddy ranks path matchers first, and the `file` matcher needs an explicit root) per plan: research R2 (partial)
- [X] T045 Add an E2E check that the second request for a card is answered by Caddy from the media volume (ETag, `server: Caddy`), in `apps/web/e2e/seo.spec.ts`, per plan: research R2 / SC-006 (missing)

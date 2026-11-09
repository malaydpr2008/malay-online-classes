# Research: Sharing & SEO (Slice 008)

Decisions for `plan.md`. Format follows `specs/000-foundation/research.md`.

## R1 · Preview cards are rendered in the API with Pillow + Raqm, not with `next/og`

- **Decision**: Generate the 1200×630 cards in Django with Pillow, using the Raqm layout engine (HarfBuzz + FriBiDi) for text shaping. The API image gains one Debian package, `libraqm0`; Pillow's wheel loads it at runtime. Fonts are committed static TTFs (Inter Bold/Regular for Latin, Noto Sans Devanagari Bold/Regular for Hindi, OFL licence kept beside them). Text is split into script runs, and each run is drawn with the matching font, because Pillow has no font fallback.
- **Rationale**: a spike on 2026-11-09 rendered "बीजगणित की मूल बातें — हिंदी, क्षत्रिय, प्रश्न, कृषि, द्वार" with Next's bundled `@vercel/og` (satori) and with Pillow + Raqm in the `moc-api:dev` image. Satori draws the vowel sign ि after its consonant ("गणति", "हर्दिी") and breaks conjuncts into halant forms (क्‍ष, प्‍र, द्‍व): satori has no Indic shaping. Pillow + Raqm rendered every word correctly. Half of the audience reads Hindi (constitution IV), so a broken Hindi card fails FR-005.
- **Alternatives considered**: `next/og` (fails Devanagari shaping, as above); headless Chromium screenshots (correct shaping but a ~400 MB browser in the API image and slow cold renders); pre-rendering Hindi titles to SVG paths with HarfBuzz WASM in Node (a new dependency and our own layout code). The docs' "via `next/og`" is replaced by this decision and is recorded in the plan's Complexity Tracking.

## R2 · Card URLs carry a content version; files are cached on the media volume

- **Decision**: `seo.image.src` is `/og/{kind}/{key}/{locale}-{version}.jpg`. `version` is the first 10 hex characters of a SHA-256 of the card's inputs (template version, title, badge, subject colour, picture rendition id). The Django view renders on first request, writes the JPEG (quality 82, about 60–120 KB) to `MEDIA_ROOT/og/...`, deletes older versions of the same card, and answers with `Cache-Control: public, max-age=31536000, immutable`. Caddy serves an existing file straight from the media volume and only proxies misses to the API. A wrong or old version returns the current card's 301.
- **Rationale**: WhatsApp and Facebook cache images by URL, so a changed title must change the URL (FR-004, SC-008). Rendering takes about 100 ms (SC-006 asks for < 1 s); afterwards the file is static. No Celery task and no new storage are needed.
- **Alternatives considered**: render in a Celery task on publish (needs a backfill and a missing-file path anyway); store cards as Wagtail images (adds renditions and admin noise).

## R3 · Which image each page uses

- **Decision**: the API decides, in each payload's `seo.image`: CMS pages use their uploaded social image, otherwise a card; courses, masterclasses, lessons, paths, subjects and Questions always use a card. The card's picture is the course cover, the lesson's video poster (the course cover for article lessons), the path or Question video poster when present. Home and listing routes (catalog, paths index, answers list) use a fixed per-locale `site` card. Alt text is the title.
- **Rationale**: Clarification 2026-11-09 (branded card with cover). Business rules stay in the backend (constitution I).

## R4 · Share UI: server markup with a small route-local island

- **Decision**: `ShareBar` is a server component: a button with `popovertarget` opening a native `popover` that holds two plain links (WhatsApp `https://wa.me/?text=`, Facebook `https://www.facebook.com/sharer/sharer.php?u=`) with UTM already applied, a Copy link button, and a read-only URL field. A route-local client island, `ShareEnhancer` (`components/sharing/client/`), adds: native `navigator.share` on touch devices that support it (the button then opens the device sheet), copy to clipboard with a polite live region, "Start at mm:ss" on video lessons (listens to `moc:video-time`), and share-event recording. Labels reach the island as props.
- **Rationale**: WhatsApp and Facebook work without JavaScript; the island is small (target ≤ 3 KB gzip) and loads only on the five content routes (clarification: content pages only), never on home, the catalog, CMS blocks or the shell (FR-012). Native popovers give Esc and light dismiss and return focus to the invoker.
- **Alternatives considered**: a handler in the shell script (`data-enhance="share"`) would ship on every page as HTML; a full client `ShareSheet` component would move the links into JavaScript.

## R5 · UTM and campaign values

- **Decision**: `utm_source` ∈ `whatsapp|facebook|copy|native`, `utm_medium=share`, `utm_campaign` = the content's locale-less path without the leading slash (e.g. `courses/algebra-basics/variables`). Paths follow the English tree in both languages, so the campaign is the same for en and hi. The start time is `t=<seconds>` (the player already reads it, slice 004). The URL builder is one pure function (`lib/sharing/url.ts`), unit-tested.
- **Rationale**: the docs name only WhatsApp and Facebook; copy and native are needed to tell channels apart. The path is stable (slugs never change after publish; renames redirect).

## R6 · ShareEvent recording

- **Decision**: new app `sharing` with `ShareEvent(kind, key, channel, language, campaign, created_at)`, built with `/new-api-resource sharing ShareEvent`. `POST /api/v1/share-events/` accepts Visitors and signed-in users, answers 204, and validates `(kind, key)` against public content: `engagement.targets.resolve` for course, lesson and question, `courses.public` for paths. A scoped DRF throttle `share` (30/min per client, kept only in the Redis cache) limits floods. No user, IP, user agent or URL is stored. The island sends it with `keepalive` through `browserApi()` and ignores failures; native shares are recorded only after `navigator.share()` resolves.
- **Rationale**: FR-013–FR-015; DPDP data minimisation (constitution VI). The throttle needs the client address, but only in the throttle cache, which expires.
- **Alternatives considered**: `navigator.sendBeacon` (bypasses `@/lib/api`, the project rule); counting on the server from UTM visits (that is attribution, slice 015).

## R7 · Share report in the CMS admin

- **Decision**: a Wagtail report view "Shares" under Reports at `/cms-admin/reports/shares/`, listing per content item: title, kind, WhatsApp, Facebook, Copy, Native and total, with date-range and language filters and CSV export (Wagtail `ReportView`). Guarded by the model permission `sharing.view_shareevent`, granted to Admin by `sharing/site_setup.py` (Super Admin has all permissions). Not in Django `/admin/` lists.
- **Rationale**: FR-016; the same 2FA staff policy as the CMS admin; editors don't see it.

## R8 · Sitemap: API-owned entries, web-rendered XML

- **Decision**: `GET /api/v1/seo/sitemap/` returns the sections with their last-modified dates; `GET /api/v1/seo/sitemap/{section}/` returns `[{path, lastmod, locales}]` for `pages` (CMS pages including home, plus the catalog, paths and answers index routes), `courses` (incl. masterclasses), `lessons`, `paths`, `subjects` and `questions`. The API reuses the public selectors (`courses.public`, `qa.public`, the CMS live-and-not-noindex rule), so hidden YouTube lessons, drafts and private pages never appear. `locales` lists `hi` only for real Hindi versions. The web serves `/sitemap.xml` (an index) and `/sitemaps/{section}.xml` as route handlers that fetch with the `cms` cache tag, so a publish refreshes them like any page. Each URL lists `xhtml:link` alternates. A section is split into `?page=` files above 40,000 URLs (not reached now).
- **Rationale**: the visibility rules are already in the backend (constitution I); route handlers give full control over the index and alternates (Next's `generateSitemaps` does not emit an index).
- **Sitemap ping**: Google retired the ping endpoint in 2023 and Bing prefers IndexNow. The sitemap is named in robots.txt and submitted once in the search consoles (slice 014). The docs' "the sitemap is pinged" is met by an always-current sitemap.

## R9 · Indexing switch per environment

- **Decision**: one web setting, `SEO_INDEXABLE` (`true` only for production, the CI image, and the validation tunnel; default `false`). When off: `/robots.txt` says `Disallow: /`, and `next.config` adds `X-Robots-Tag: noindex, nofollow` to every response. When on: robots allows the site, disallows `/me`, `/auth`, `/cms-preview`, `/staff`, `/portal`, `/admin`, `/cms-admin`, `/api`, `/_allauth`, `/dev` (each also under `/hi`), and names `{SITE_URL}/sitemap.xml`. `/embed/` stays allowed (Google fetches a VideoObject's `embedUrl`); embed pages already send `noindex`. `apps/web/public/robots.txt` is deleted.
- **Rationale**: CI's Lighthouse SEO must be a hard gate (FR-027); with indexing off, `is-crawlable` fails. CI is never reachable from outside.

## R10 · Canonical and hreflang from the API's `translations`

- **Decision**: `localeAlternates(path, locale, locales?)` emits `hi` and `x-default` alternates only when `locales` contains both languages; listing routes pass both. Hindi fallback pages (English content) keep `noindex, follow`, get the English URL as canonical, and no alternates. Canonical URLs never carry query parameters.
- **Rationale**: FR-020; an hreflang link to a noindex fallback is an error in Search Console.

## R11 · Structured data builders

- **Decision**: `lib/seo/jsonld.ts` holds pure builders (`organization`, `website`, `breadcrumbs`, `course`, `video`, `faq`) and `<JsonLd>` renders them, escaping `<` as `<`. The course and lesson pages' inline builders move there. Organization reads the CMS site settings (contact, social links, logo `/icon-512.png`). VideoObject uses `name`, `description`, `thumbnailUrl` (poster), `uploadDate` (first publish), `duration` (ISO 8601), `embedUrl` (our `/embed/video/{token}` or the YouTube embed URL), `inLanguage`, and markers as `hasPart` Clips with `?t=` URLs. Lesson payloads gain `published_at`. A course page emits FAQPage only once: from the course FAQs, and the Accordion block skips its own output when the page already has one (prop from the page).
- **Rationale**: FR-022–FR-026; Rich Results requires `thumbnailUrl` and `uploadDate` for videos, and `offers` plus `hasCourseInstance` for Course info (already present).
- **Alternatives considered**: `schema-dts` types (a new dependency for types only).

## R12 · Bots get metadata in `<head>`

- **Decision**: public pages are ISR, so metadata is resolved before streaming. An E2E test fetches each page type with the `facebookexternalhit/1.1` and `WhatsApp/2.23` user agents and asserts the `og:*` tags sit inside `<head>`. If Next streams metadata for any of them, `htmlLimitedBots` in `next.config` is extended.
- **Rationale**: WhatsApp reads only the start of the document.

## R13 · Facebook app id

- **Decision**: `fb:app_id` is emitted only when `NEXT_PUBLIC_FB_APP_ID` is set. Without it the Sharing Debugger shows one warning, which SC-001 allows.

## R14 · External validation through a temporary tunnel

- **Decision**: `just share-tunnel` starts `cloudflare/cloudflared` (pinned version, quick tunnel, no account) on the CI compose network pointing at its Caddy, prints the `https://*.trycloudflare.com` URL, then rebuilds the CI web image with `NEXT_PUBLIC_SITE_URL` set to it and `SEO_INDEXABLE=true`. The Facebook Sharing Debugger, a WhatsApp chat and the Rich Results test are run against it; results go in `validation.md`; `just share-tunnel down` removes it. The final check on the real domain is owed to slice 014.
- **Rationale**: Clarification 2026-11-09. Nothing permanent is exposed, and the CI stack has seeded data only.

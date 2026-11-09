# Feature Specification: Sharing & SEO (Slice 008)

**Feature Branch**: `008-sharing-seo`

**Created**: 2026-11-09

**Status**: Draft

**Input**: User description: "Slice 008 · Sharing & SEO. Scope: share sheet + Web Share API, UTM, ShareEvent tracking, next/og images per type, metadata, JSON-LD (Course, VideoObject, FAQPage, Organization, BreadcrumbList), sitemap(s), robots, hreflang, canonical URLs. Acceptance: previews validate in the Facebook Sharing Debugger and WhatsApp, and the Rich Results test passes. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 008, `docs/05-information-architecture.md` § Sharing UX, `docs/02-course-structure.md` §§ 4, 8, 9, `docs/03-domain-model.md` § Cross-cutting, `docs/00-vision.md` success metrics, `specs/000-foundation/validation.md` SC-003)

## Clarifications

### Session 2026-11-09

- Q: How do the external validators (Facebook Sharing Debugger, WhatsApp, Rich Results test by URL) reach the site before production exists? → A: During wrap-up, the production build runs on the dev PC behind a temporary Cloudflare quick tunnel (random public URL, no account), which is closed after the check.
- Q: When a course or lesson has an uploaded cover, what is its preview image? → A: Always the generated branded card (frame, title, format badge, subject colour), using the cover as its picture when there is one.
- Q: Which pages get a visible Share button? → A: Content pages only: course, masterclass, lesson, learning path and Question. Home, CMS pages, catalog, subjects and the answers list get rich previews but no button.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Sharer:** anyone, signed in or not, who shares a public page.
- **Recipient:** the person who sees the shared link in WhatsApp, Facebook or another app.
- **Search engine:** a crawler that reads the site's pages, sitemap and robots rules.
- **Admin:** a staff user who looks at how often content is shared.

"Public page" means every page a Visitor can open that is meant to be found: home, CMS pages, the catalog, course landings, masterclasses, lessons, learning paths, subjects, the answers list and Questions, in English and Hindi. Account, auth, preview, embed and staff pages are not public pages.

### User Story 1 - A shared link shows a rich preview (Priority: P1)

A Sharer copies the link of a course, lesson, Question or CMS page into WhatsApp or Facebook. The Recipient sees a card with the page's title, a short description and a 1200×630 image. When the page has no uploaded image, the site makes one: the brand frame, the title, a format badge (Course, Masterclass, Lesson, Answer…) and the subject colour. A Hindi page shows the Hindi title and description.

**Why this priority**: it is the acceptance criterion and the vision's growth metric ("share previews render correctly on WhatsApp and Facebook for 100% of public pages"). Every other sharing story depends on good previews.

**Independent Test**: for one page of each type, in English and Hindi, read the page's preview tags and open its preview image; then check a sample in the Facebook Sharing Debugger and in a WhatsApp chat.

**Acceptance Scenarios**:

1. **Given** a published course with no uploaded cover, **When** its URL is pasted into the Facebook Sharing Debugger, **Then** the debugger shows the course title, its short description and a generated 1200×630 image with the brand frame, title, format badge and subject colour, and reports no missing required properties.
2. **Given** a lesson, a Question and a CMS page, **When** each URL is pasted into a WhatsApp chat, **Then** a preview card with title, description and image appears.
3. **Given** the Hindi version of a course, **When** its `/hi/...` URL is shared, **Then** the preview shows the Hindi title and description and a Hindi image (Devanagari renders correctly).
4. **Given** a CMS page with an uploaded social image, **When** it is shared, **Then** the uploaded image is used instead of the generated one.
5. **Given** a course with an uploaded cover, **When** it is shared, **Then** the preview is the branded card showing the cover as its picture, with the title, format badge and subject colour.
6. **Given** an Editor changes a course title and publishes, **When** the page is next shared (or re-scraped), **Then** the preview shows the new title and the new image.

---

### User Story 2 - A Sharer shares a page in one or two taps (Priority: P1)

On a course landing, masterclass, lesson, learning path or Question page, the Sharer presses Share. On a phone that supports it, the device's own share sheet opens. Otherwise a small share sheet offers WhatsApp, Facebook and Copy link. The message reads "{title} — free course by Malay Online Classes {url}" in the page's language. On a video lesson, the Sharer can also tick "Start at 12:34" to share a link that starts the video at the current time.

**Why this priority**: sharing on WhatsApp is the main way the site is meant to grow; this is the tool that makes it easy.

**Independent Test**: open each page type, press Share, use each option, and check the opened URL, the prefilled message and that a copied link lands on the same page.

**Acceptance Scenarios**:

1. **Given** a desktop browser on a course landing, **When** the Sharer presses Share then WhatsApp, **Then** WhatsApp opens with the localized message and the course URL carrying `utm_source=whatsapp&utm_medium=share&utm_campaign={content}`.
2. **Given** the same page, **When** they choose Facebook, **Then** Facebook's share dialog opens for the page URL carrying `utm_source=facebook&utm_medium=share&utm_campaign={content}`.
3. **Given** the same page, **When** they choose Copy link, **Then** the link is copied, a polite "Link copied" confirmation is announced, and the copied URL is the page's canonical URL with `utm_source=copy&utm_medium=share&utm_campaign={content}`.
4. **Given** a phone with native sharing, **When** the Sharer presses Share, **Then** the device's share sheet opens with the title, message and a URL carrying `utm_source=native&utm_medium=share&utm_campaign={content}`; cancelling it does nothing else.
5. **Given** a video lesson paused at 12:34, **When** the Sharer ticks "Start at 12:34" and shares, **Then** the shared URL also carries the start time, and opening it starts the video at 12:34.
6. **Given** a Hindi page, **When** the Sharer shares, **Then** the message and every label are in Hindi and the URL is the `/hi/...` URL.
7. **Given** keyboard-only or screen-reader use, **When** the Sharer opens the share sheet, **Then** every option is reachable and labelled, Esc closes it and focus returns to the Share button.

---

### User Story 3 - Search engines find, understand and show the site correctly (Priority: P1)

A search engine reads `/robots.txt`, finds the sitemap, crawls every public page in both languages, understands which pages are language versions of each other, and reads structured data that lets it show rich results: course listings, video results for lessons and answers, FAQs, breadcrumbs and the organisation.

**Why this priority**: it is the second half of the acceptance criterion (Rich Results test) and the owed Lighthouse SEO result from slice 000.

**Independent Test**: fetch `/robots.txt` and the sitemap; check that every listed URL answers 200, is indexable and has a canonical that points to itself; run the Rich Results test on one page of each type.

**Acceptance Scenarios**:

1. **Given** the production site, **When** a crawler fetches `/robots.txt`, **Then** it allows public pages, disallows account, auth, preview, staff, admin and API paths, and names the sitemap. Embed pages stay crawlable (search engines fetch them for video results) but are marked noindex.
2. **Given** the sitemap, **When** it is read, **Then** it lists every public page in English and in Hindi (Hindi only where a real Hindi version exists), each with its last-modified date and its language alternates, and no private, draft, unlisted or fallback page.
3. **Given** a course landing, **When** it is run through the Rich Results test, **Then** Course and FAQ (when the course has FAQs) and Breadcrumb are detected with no errors.
4. **Given** a video lesson, a masterclass or a Question, **When** run through the Rich Results test, **Then** a Video result and Breadcrumbs are detected with no errors.
5. **Given** the home page, **Then** it declares the organisation (name, logo, social profiles, contact) and the website.
6. **Given** any public page, **Then** it has one canonical URL (the clean URL without tracking or filter parameters), English/Hindi/x-default alternates where both exist, a title and a meta description.
7. **Given** Lighthouse in CI, **Then** the SEO score is at least 90 on the measured pages, as a hard assertion.

---

### User Story 4 - An Admin sees what gets shared (Priority: P2)

Each time someone uses a share option, the site records one anonymous share event: what was shared, through which channel, in which language and when. An Admin opens a list in the admin to see share counts per content item and per channel over a date range.

**Why this priority**: it tells the team which content spreads, but sharing works without it.

**Independent Test**: share a course through WhatsApp and Copy link, then open the admin report and see both events counted under that course.

**Acceptance Scenarios**:

1. **Given** a Visitor shares a course through WhatsApp, **When** an Admin opens the share report, **Then** the course shows one WhatsApp share in that language.
2. **Given** a share event, **Then** it stores no user, IP address, device identifier or full URL; only the content, channel, language, campaign and time.
3. **Given** a flood of share events from one source, **Then** events beyond a sensible rate are dropped without affecting the Sharer's experience.
4. **Given** recording fails (network or server error), **Then** the share itself still works.

---

### User Story 5 - Visits from shared links are attributed (Priority: P3)

When a Recipient opens a shared link, the page loads exactly as without tracking parameters (same content, same cache), and the tracking parameters are kept only so that the analytics in slice 015 can attribute the visit.

**Why this priority**: attribution matters later (slice 015); this slice only guarantees the parameters never harm caching, SEO or the page.

**Independent Test**: open a shared URL with UTM parameters and confirm the same cached page is served and its canonical has no parameters.

**Acceptance Scenarios**:

1. **Given** a URL with `utm_*` parameters, **When** it is opened, **Then** the page is the same cached public page and the canonical URL has no parameters.
2. **Given** a filtered catalog URL to which UTM parameters were added by hand (the catalog has no Share button), **When** it is opened, **Then** the filters still apply and the page stays non-indexed as before.

### Edge Cases

- A title too long for the image: it wraps to at most three lines and ends with an ellipsis; the image is still 1200×630.
- A title with mixed English and Devanagari, emoji or maths: text renders without missing-glyph boxes (emoji and maths may be dropped, never boxes).
- A page with no short description: the preview falls back to the site description (FR-006).
- A Hindi URL that falls back to English content: it shares and previews the English content, stays noindex, and is left out of the sitemap.
- A lesson that is not a video (article): no Video structured data, no "Start at" option.
- A YouTube-hosted lesson or a lesson hidden by the YouTube sync (unavailable or left the playlist): hidden lessons are not in the sitemap; YouTube lessons still get Video structured data with the YouTube thumbnail.
- A course that becomes non-public (last lesson unpublished): it leaves the sitemap and its old URL answers 404 or redirects as before.
- A renamed slug: the sitemap shows only the new URL; the old URL redirects (existing behaviour).
- The preview image is requested for a page that does not exist: 404, never a broken image with a generic title.
- Facebook or WhatsApp caches an old preview: re-scraping shows the new one because the image URL changes when the content changes.
- Copy link where clipboard access is refused: the URL is shown in a selectable field instead.
- Native sharing is cancelled by the user: no share event is recorded.
- A non-production environment (dev, any staging): robots disallows everything and every page is noindex, so test sites never get indexed. CI turns indexing on so Lighthouse can measure it; CI is never reachable from outside.
- Very large catalogs: a sitemap section splits into numbered files (40,000 URLs each) listed in the index.

## Requirements *(mandatory)*

### Functional Requirements

**Previews**
- **FR-001**: Every public page MUST carry preview metadata: title, description, canonical URL, page type, site name, locale (with the other language as alternate locale) and a 1200×630 image with its dimensions and alt text.
- **FR-002**: The site MUST generate a 1200×630 preview image for each course, masterclass, lesson, learning path, subject, Question and CMS page, in each language, with the brand frame, the title, a format badge and the subject colour. The home page and listing pages MUST have a branded default image.
- **FR-003**: An uploaded social image on a CMS page MUST be used instead of the generated image. Courses, masterclasses, lessons, paths and Questions MUST always use the generated branded card; when the content has an uploaded cover (or a video poster), the card MUST show it as its picture.
- **FR-004**: The preview image address MUST change when the page's title, subject, format or image changes, so that WhatsApp and Facebook fetch a fresh image.
- **FR-005**: Generated images MUST render Devanagari correctly and MUST stay within 1200×630 for any title length (wrap to three lines, then ellipsis).
- **FR-006**: The preview description MUST be the page's short description or search description (≤ 160 characters), falling back to a site description when empty.

**Sharing**
- **FR-007**: Course landings, masterclasses, lessons, learning paths and Question pages (and no other pages) MUST offer a Share action. On devices with native sharing it MUST open the native share sheet; otherwise a share sheet with WhatsApp, Facebook and Copy link.
- **FR-008**: The share message MUST use the localized template "{title} — free course by Malay Online Classes {url}" (and its Hindi equivalent), with type-appropriate wording for Questions ("free video answer") and paths.
- **FR-009**: Every shared URL MUST be the page's canonical URL plus `utm_source={whatsapp|facebook|copy|native}`, `utm_medium=share` and `utm_campaign={content}`, where `{content}` is the content's stable identifier (its slug path).
- **FR-010**: On a video lesson, the Sharer MUST be able to include the current playback time; the shared URL then starts the video at that time.
- **FR-011**: The Share action MUST be keyboard and screen-reader accessible (WCAG 2.2 AA), announce "Link copied", and fall back to a selectable URL field when copying is refused.
- **FR-012**: Adding the Share action MUST NOT add JavaScript to the home page or catalog and MUST NOT put client components into CMS blocks or the shared shell.

**Share tracking**
- **FR-013**: Each completed share action (WhatsApp, Facebook, Copy link, or a native share the user did not cancel) MUST record one share event with content kind and key, channel, language, campaign and time.
- **FR-014**: Share events MUST NOT store any personal data (no user, IP, device identifier, user agent or full URL) and MUST be accepted from Visitors and signed-in users alike.
- **FR-015**: The share-event endpoint MUST validate the content (only existing public content) and channel, and MUST rate-limit per source; rejected or failed recording MUST NOT affect the share.
- **FR-016**: Admins MUST be able to see share counts per content item and per channel, filtered by date range and language, in the admin. Other roles MUST NOT see them.

**Search engines**
- **FR-017**: `/robots.txt` MUST allow public pages, disallow account, auth, preview, staff, admin, CMS admin and API paths, and name the sitemap. Embed pages MUST stay crawlable and noindex. When indexing is off for an environment it MUST disallow everything.
- **FR-018**: The site MUST serve a sitemap listing every public page in English and in each real Hindi version, with last-modified dates and language alternates, split by content type behind a sitemap index.
- **FR-019**: The sitemap MUST exclude drafts, unpublished, non-public, hidden (YouTube-unavailable or removed) and Hindi-fallback pages, and MUST reflect a publish or unpublish within the same time as the pages themselves.
- **FR-020**: Every public page MUST have one self-referencing canonical URL without query parameters, and English/Hindi/x-default alternates only where both versions exist. Filtered, paginated and sorted listing views MUST keep their current indexing rules.
- **FR-021**: Indexing MUST be off by default (every page noindex, robots disallows all) and turned on explicitly for production, CI measurement and the validation tunnel.

**Structured data**
- **FR-022**: The home page MUST declare the Organization (name, logo, URL, social profiles, contact point) and WebSite.
- **FR-023**: Course landings MUST declare Course (with provider, free offer, language, instances), FAQPage when the course has FAQs, and BreadcrumbList. The existing course data MUST pass the Rich Results test without errors.
- **FR-024**: Video lessons, masterclasses and Questions MUST declare VideoObject (name, description, thumbnail, upload date, duration, and content or embed URL) and BreadcrumbList; chapters/markers MAY be declared as key moments.
- **FR-025**: Learning paths, subject pages and CMS pages MUST declare BreadcrumbList; FAQ blocks keep their FAQPage output, and a page MUST NOT declare FAQPage twice.
- **FR-026**: Structured data MUST be in the page's language and use the same canonical URLs as the page.

**Quality gates**
- **FR-027**: CI MUST assert Lighthouse SEO ≥ 90 as a hard gate (replacing the slice 000 warning) on the pages it already measures.
- **FR-028**: Automated tests MUST check, for one page of each type in both languages: preview tags present and absolute, image answers 200 with 1200×630, canonical and alternates correct, structured data valid against the expected types, and sitemap/robots content.

### Key Entities

- **ShareEvent**: one anonymous share action. Content kind (course, lesson, path, question; a masterclass is a course), content key (the language-independent identifier shared by language versions), channel (whatsapp, facebook, copy, native), language (en, hi), campaign, timestamp. No link to a user.
- **Preview image**: a generated 1200×630 image per content item and language, derived from title, subject colour, format and brand; not stored as content.
- **Sitemap entry**: a public URL with last-modified date and its language alternates, derived from published content.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of public page types (home, CMS page, catalog, course, masterclass, video lesson, article lesson, path, subject, answers list, Question) in both languages show a preview with title, description and image in the Facebook Sharing Debugger with no errors and no missing-property warnings (except `fb:app_id` while no Facebook app id is configured), and in a WhatsApp chat.
- **SC-002**: The Rich Results test detects the expected types with zero errors on one page of each type: Course (+ FAQ) on a course, Video on a lesson, masterclass and Question, Breadcrumb on all of them.
- **SC-003**: Lighthouse SEO ≥ 90 on every page CI measures, en and hi (up from 66).
- **SC-004**: A Sharer can share a page to WhatsApp in at most two taps from the page.
- **SC-005**: Home page JavaScript and LCP budgets stay within their limits (home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1), and lesson and course pages get no slower than before by more than 5%.
- **SC-006**: A preview image is ready within 1 second on first request and served from cache afterwards.
- **SC-007**: 100% of URLs in the sitemap answer 200, are indexable and canonical to themselves; 0 private, draft or fallback URLs appear in it.
- **SC-008**: A published title change appears in the page's preview and in the sitemap's last-modified date within the same time as the page itself updates.

## Assumptions

- The production domain is configured per environment (`SITE_URL`); the dev and CI sites are never indexable.
- Sitemap "ping" endpoints are no longer supported by Google or Bing; the sitemap is discovered through robots.txt and, where wanted, submitted once in the search consoles (an ops task, slice 014). The docs' "the sitemap is pinged" is met by an always-current sitemap.
- Share counts are not shown publicly; the admin report is a simple list with counts. Charts belong to slice 015 (Analytics).
- UTM values for Copy link and native sharing (`copy`, `native`) extend the docs' `whatsapp|facebook` list.
- `{content}` in `utm_campaign` is the content's English slug path, which is stable across languages.
- Existing behaviour stays: Hindi fallback pages are noindex, filtered catalog views are not separate pages, account/auth/preview pages are noindex, the lesson player already accepts a start time in the URL.
- The full external validation (Facebook Sharing Debugger, WhatsApp, Rich Results test by URL) runs at wrap-up against the production build on the dev PC through a temporary Cloudflare quick tunnel, with `SITE_URL` set to the tunnel URL for that run only; the tunnel is closed afterwards and results go in `validation.md`. The final check on the real domain is owed to slice 014.
- The Twitter/X card is included for completeness (large image card) since it costs nothing; other networks read the same Open Graph tags.

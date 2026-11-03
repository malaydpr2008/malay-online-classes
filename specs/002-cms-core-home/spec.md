# Feature Specification: CMS Core + Home (Slice 002)

**Feature Branch**: `002-cms-core-home`

**Created**: 2026-11-03

**Status**: Draft

**Input**: User description: "Slice 002 · CMS core + Home — the admin builds and edits pages from beautiful blocks, and the home page goes live. Scope: headless CMS API, page types (Home, Standard, Legal), SiteSettings, navigation and footer snippets, block library v1 (blocks 1–5, 10–16, 20, 23, 29, 32, 33), web block registry, preview (draft mode), on-demand revalidation webhook, en/hi content translation, `/dev/blocks` gallery, home page template. Acceptance: an admin edits the home page and publishes, the site updates within 10 s, Lighthouse mobile ≥ 90, and Hindi renders correctly. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 002, `docs/06-cms-blocks.md`, `docs/05-information-architecture.md`)

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone reading the public site, signed in or not.
- **Content Editor:** staff with the Content Editor role. Creates and edits pages; submits them for review.
- **Reviewer:** staff with the Reviewer role. Approves and publishes.
- **Admin:** Super Admin or Admin. Everything, including site settings, navigation and footer.

All staff reach the content admin only under the slice-001 staff policy (signed in, TOTP set up, 2FA used this session).

### User Story 1 - The home page is built from CMS blocks, in English and Hindi (Priority: P1)

A Visitor opens `/` or `/hi` and sees the home page composed in the CMS from blocks: a hero with
headline and two calls to action, a trust strip of stats, a "why us" feature grid, an institute
call-to-action banner and an FAQ. The page is fast on a mid-range phone, works in light and dark
themes, and the Hindi version is fully in Hindi with correct Devanagari rendering. A fresh install
gets this composition from a seed, so the site is never empty.

**Why this priority**: the home page is the front door, and it is the slice's acceptance criterion. It also proves the whole pipeline (content model → API → web rendering → budgets) end to end.

**Independent Test**: on a fresh stack, run the seed; open `/` and `/hi` and see the seeded composition in each language; run Lighthouse mobile on both and get ≥ 90 with the JS, CLS and LCP budgets met.

**Acceptance Scenarios**:

1. **Given** a fresh install with the CMS seed applied, **When** a Visitor opens `/`, **Then** the home page shows the hero, stats, feature grid, CTA banner and FAQ blocks in English, in that order, and the headline text is the largest visible element.
2. **Given** the same install, **When** a Visitor opens `/hi`, **Then** every block's text is in Hindi, the document language is Hindi, and Devanagari text uses the Hindi font with no clipped ascenders or matras.
3. **Given** the home page, **When** it is measured with Lighthouse on an emulated mid-range phone, **Then** the performance, accessibility and best-practice scores are ≥ 90, first-load JS ≤ 150 KB, CLS ≤ 0.1 and LCP ≤ 2.0 s under real throttling, in both languages.
4. **Given** the FAQ block on the home page, **When** a search engine reads the page, **Then** the questions and answers are present as FAQ structured data, in the page's language.
5. **Given** the content service is temporarily unreachable, **When** a Visitor opens a page that was already rendered, **Then** they still see the last published version (no error page).

---

### User Story 2 - An admin edits the home page and publishes; the site updates within 10 seconds (Priority: P1)

An Admin opens the content admin, edits the home page (changes the hero headline, reorders
blocks, adds or removes a block, picks a theme or spacing per block) and publishes. Within 10
seconds the public home page shows the change. A Content Editor can make the same edits but must
submit them for review; a Reviewer or Admin approves and publishes. Every change is recorded in
the content history with who did it and when.

**Why this priority**: "the admin builds and edits pages" is the slice goal. Without publishing that reaches the live site quickly, the CMS is useless.

**Independent Test**: as an Admin with 2FA, change the home hero headline and publish; reload the public home page and see the new headline within 10 s. As a Content Editor, edit and submit; confirm the live page is unchanged until a Reviewer publishes.

**Acceptance Scenarios**:

1. **Given** an Admin who has passed 2FA this session, **When** they open the content admin, **Then** they see the page tree with the home page (English and Hindi) and can edit it.
2. **Given** an Admin editing the home page, **When** they change the hero headline and publish, **Then** the public `/` shows the new headline within 10 s, without any manual cache clearing or redeploy.
3. **Given** a published change in English only, **When** a Visitor opens `/hi`, **Then** the Hindi page is unchanged until its translation is updated and published.
4. **Given** a Content Editor, **When** they edit a page, **Then** they can save drafts and submit for review but cannot publish; the live page is unchanged until a Reviewer or Admin approves it.
5. **Given** a staff member without TOTP, or who has not used 2FA this session, or a non-staff user, **When** they try any content admin URL, **Then** they are redirected to 2FA setup or the 2FA step, or refused (same rules as the slice-001 admin).
6. **Given** any page publish, unpublish, move or deletion, **When** an Admin views the page's history, **Then** the action, the user and the time are listed.
7. **Given** an editor saving a block with an image, **When** the image has no alt text, **Then** the save is refused with a message asking for alt text (decorative images are explicitly marked as such).

---

### User Story 3 - Editors preview a draft exactly as it will look (Priority: P2)

While editing a page, an editor opens the preview and sees the unsaved draft rendered by the real
website (same blocks, fonts, themes and language), side by side with the editor, before publishing.

**Why this priority**: a premium site needs editors to see what they ship; without preview, mistakes go live. It is not required for the first publish, so P2.

**Independent Test**: edit the home hero headline without publishing, open the preview, see the new headline rendered by the website; confirm the public `/` still shows the old one.

**Acceptance Scenarios**:

1. **Given** an editor with unsaved changes, **When** they open the preview, **Then** the website renders the draft (including new blocks and option changes) within 3 s.
2. **Given** a preview link, **When** anyone opens it after it has expired or without a valid token, **Then** they see a "preview expired" message, not the draft.
3. **Given** a preview, **When** it is rendered, **Then** it is never cached for Visitors and never indexed by search engines.
4. **Given** a Hindi translation being edited, **When** it is previewed, **Then** it renders in Hindi with the Hindi font and language.

---

### User Story 4 - A library of beautiful blocks, with a gallery of every variant (Priority: P2)

Editors compose any page from the v1 block library: Hero, Rich text, Heading + intro, Feature
grid, Stats counter, Testimonials, Timeline / Goals, Image + text split, Gallery, Video embed,
Quote, Callout, Accordion / FAQ, CTA banner, Announcement bar, Divider / spacer and Columns. Each
block has the variants listed in `docs/06-cms-blocks.md` and the shared options (theme, spacing,
width, anchor, visible on). Developers and designers review every block × variant × theme on one
gallery page in development.

**Why this priority**: the home page needs only a subset (US1); the rest makes the CMS useful for About, Goals, Institute and campaign pages in later slices.

**Independent Test**: open `/dev/blocks` in the dev stack; every block appears in every variant and theme, in both languages, and passes automated accessibility checks. Build a test page from each block in the admin and publish it.

**Acceptance Scenarios**:

1. **Given** the dev stack, **When** a developer opens `/dev/blocks`, **Then** every block of the v1 library is shown in each of its variants and in each of the six themes, with sample text in the current language. In production the route does not exist.
2. **Given** any block in any theme, **When** it is checked automatically, **Then** text contrast meets WCAG 2.2 AA and there are no serious or critical accessibility violations.
3. **Given** an interactive block (gallery lightbox, video embed, testimonial carousel, accordion), **When** it is used with only a keyboard or a screen reader, **Then** every action is reachable and announced.
4. **Given** a heavy block (video, lightbox), **When** the page loads, **Then** its code and third-party content load only when the block is on the page, and video only after the Visitor chooses to play it.
5. **Given** a block set to "visible on: mobile", **When** the page is viewed on desktop, **Then** the block is hidden (and vice versa); "anchor id" makes the block reachable as `#anchor`.
6. **Given** the stats counter, **When** the Visitor prefers reduced motion, **Then** the numbers appear without the count-up animation.

---

### User Story 5 - Standard and legal pages, site chrome and translations (Priority: P2)

Admins create Standard pages (About, Contact, campaign pages) and Legal pages (privacy, terms,
refund, cookies) anywhere in the page tree, and each is served at its path in both languages. They
edit the header navigation, the footer (about text, link columns, contact, social links) and site
settings (contact details, social links, UPI ID, like threshold) without a developer. They can
show a site-wide announcement bar for a date range. Translators produce the Hindi version of any
page or snippet from the English one.

**Why this priority**: every later content slice (donate, about, institute) relies on these page types and on editable chrome; the privacy and terms pages move from hard-coded text into the CMS.

**Independent Test**: create and publish `/about` (Standard) with a few blocks, translate it to Hindi, and open `/about` and `/hi/about`. Change a footer link and a navigation label, publish, and see both on every page. Schedule an announcement for today and see it site-wide; dismiss it and it stays dismissed.

**Acceptance Scenarios**:

1. **Given** a published Standard page at `/about`, **When** a Visitor opens `/about` and `/hi/about`, **Then** they see the English and Hindi versions; each page links to its other-language version.
2. **Given** a page that has no published Hindi translation, **When** a Visitor opens its `/hi/...` path, **Then** they see the English content with a short notice in Hindi that the page is not yet available in Hindi, and the content is marked as English for assistive technology and search engines.
3. **Given** a path with no published page and no app route, **When** it is opened, **Then** the site's 404 page is shown (the existing "coming soon" sections still show "coming soon").
4. **Given** the privacy and terms pages seeded into the CMS, **When** a Visitor opens `/legal/privacy` or `/legal/terms`, **Then** they see the current text with its version and last-updated date, and the sign-up form still links to them.
5. **Given** an Admin edits the header navigation or footer and publishes, **When** any page is opened, **Then** the new navigation and footer appear within 10 s, in the matching language.
6. **Given** an active announcement (start ≤ now < end), **When** any page loads, **Then** the bar shows above the header in the chosen style (info, success, urgent); after the Visitor dismisses it, it stays hidden on that device until the announcement changes. Outside its date range it does not show. Showing the bar causes no layout shift.
7. **Given** a page created in English, **When** a translator creates the Hindi translation in the admin, **Then** all text fields (titles, block text, image alt text, SEO fields) are translatable while structure and options stay in sync with the English page.
8. **Given** site settings, **When** a non-Admin staff member opens the admin, **Then** they cannot edit site settings, navigation or footer.

---

### Edge Cases

- A block type unknown to the website (e.g., added in the admin before the web release): the website skips it and logs a warning; the rest of the page renders.
- A page with an empty body: renders the title only, no error.
- Rich text containing scripts, inline styles or disallowed tags: removed before it reaches the browser.
- External links in content open normally and carry `rel="noopener"`; links to other CMS pages point to the same-language version of that page.
- An image whose file is missing: the block renders without the image; no broken-image icon.
- Publishing many pages at once (bulk action): the site still updates within 10 s; repeated update signals within the same second are coalesced.
- The website is unreachable when a publish happens: the update signal is retried; a periodic refresh (at most 1 hour) guarantees the site eventually catches up.
- Two announcements active at the same time: the most recently started one shows.
- A slug that would shadow an app route (`/courses`, `/me`, `/auth`, `/admin`, `/cms-admin`, `/dev`, `/api`): the admin refuses it.
- Hindi slugs: URLs stay the same in both languages (`/hi/about` mirrors `/about`), so translators never change slugs.
- A Visitor with JavaScript disabled: all non-interactive blocks render fully; FAQ answers expand; video shows a link to watch on YouTube.

## Requirements *(mandatory)*

### Functional Requirements

**Content admin and roles**
- **FR-001**: The content admin MUST be reachable at `/cms-admin/` and MUST enforce the same staff policy as the slice-001 admin (signed in through the website, active staff, TOTP enrolled, 2FA used this session) on every URL, including previews and choosers.
- **FR-002**: CMS permissions MUST follow `docs/04-roles-permissions.md`: Super Admin and Admin create, edit, delete and publish pages and edit site settings, navigation and footer; Content Editors create and edit pages and media and submit for review; Reviewers edit, approve and publish. Learners, Students and other staff roles have no CMS access.
- **FR-003**: Publishing by Content Editors MUST go through a review step (submit → Reviewer or Admin approves and publishes).
- **FR-004**: User and role management MUST stay in the existing admin (`/admin/`), which enforces the slice-001 role rules. The content admin MUST NOT offer its own user or group editing.
- **FR-005**: Every page and snippet action (create, edit, publish, unpublish, move, delete, translate) MUST be recorded with user and time and be visible to Admins.

**Page types and content**
- **FR-006**: The CMS MUST provide three page types: Home (exactly one per language, at the site root), Standard (any path), and Legal (version label and last-updated date shown on the page). Each has a title, a body built from blocks, and SEO fields (SEO title, description, social image, "hide from search engines").
- **FR-007**: Page bodies MUST be built only from the block library; raw HTML is not allowed. Rich text MUST be sanitised to a fixed set of tags (headings, paragraphs, lists, links, bold, italic, blockquote, horizontal rule) before reaching Visitors.
- **FR-008**: The block library v1 MUST contain Hero, Rich text, Heading + intro, Feature grid, Stats counter, Testimonials, Timeline / Goals, Image + text split, Gallery, Video embed, Quote, Callout, Accordion / FAQ, CTA banner, Announcement bar, Divider / spacer and Columns, with the variants of `docs/06-cms-blocks.md`, except that Hero `video-bg` and Video embed of an uploaded video wait for the video pipeline (slice 004); Video embed supports YouTube now.
- **FR-009**: Every block MUST offer the shared options: theme (default, muted, brand, accent, dark, gradient), spacing (none–xl), width (narrow, default, wide, full-bleed), anchor id, and visible on (all, desktop, mobile).
- **FR-010**: Every image used in a block MUST have alt text, or be explicitly marked decorative. Images MUST be served resized and in modern formats (AVIF/WebP with a fallback), with width and height so they cause no layout shift. Original uploads are never served directly.
- **FR-011**: Testimonials MUST be reusable content items (quote, name, role, optional photo), translatable, chosen in the block either as "latest N" or a manual selection.
- **FR-012**: The Accordion / FAQ block MUST be able to output FAQ structured data for its questions.
- **FR-013**: Slugs that would shadow app routes MUST be rejected (see Edge Cases).

**Site chrome and settings**
- **FR-014**: Admins MUST be able to edit, per language: the header navigation (ordered links to pages or URLs, up to 6), the footer (about text, up to 3 link columns, copyright line), and site settings (contact email, phone, WhatsApp number, address, social links, UPI ID, like threshold). The website MUST fall back to its built-in navigation if none is configured.
- **FR-015**: Admins MUST be able to schedule announcements (message, optional link, style info/success/urgent, start and end, dismissible yes/no), translatable. The newest active one shows site-wide; dismissal is remembered on the device per announcement version.

**Delivery to the website**
- **FR-016**: The website MUST read all CMS content through the documented REST API and generated client: resolve a page by path and language, list published page paths, read site chrome (settings, navigation, footer, active announcement), and read a preview.
- **FR-017**: Public CMS pages MUST be served from the website's cache. Publishing, unpublishing, moving or deleting a page, and publishing a snippet or settings change, MUST refresh the affected cached content so the change is visible within 10 s. Cached content MUST also refresh at least hourly as a safety net.
- **FR-018**: The update signal from the CMS to the website MUST be authenticated with a shared secret and MUST NOT be reachable from the public internet.
- **FR-019**: If the content service is unreachable, the website MUST keep serving the last rendered version of each page.
- **FR-020**: Unknown block types MUST be skipped without breaking the page.

**Preview**
- **FR-021**: Editors MUST be able to preview unsaved drafts of any page type in the admin, rendered by the website. Preview links MUST expire (at most 1 hour), MUST NOT be cached, and MUST carry "noindex".

**Languages**
- **FR-022**: Pages, testimonials, navigation, footer and announcements MUST be translatable from English to Hindi in the admin; translations keep structure and options in sync with the source and translate only text (including alt text and SEO fields).
- **FR-023**: Paths are identical in both languages (`/hi` + English path). A missing Hindi translation MUST fall back to the English content with a Hindi notice and correct language markup (US5-2). Each page MUST expose its alternate-language links for search engines.
- **FR-024**: All fixed website strings added by this slice (notices, labels like "Play video", "Close", "Previous") MUST exist in English and Hindi.

**Gallery and home template**
- **FR-025**: A development-only page `/dev/blocks` MUST show every block × variant × theme with sample content in the current language; it MUST NOT exist in production builds.
- **FR-026**: A seed command MUST create (idempotently) the home page composition of US1 in English and Hindi, the privacy and terms Legal pages with their current text, the default navigation and footer in both languages, and default site settings.

**Performance and accessibility**
- **FR-027**: Blocks MUST render on the server. Only interactive blocks may ship browser code, loaded only on pages that use them. The home page MUST stay within the budgets of constitution V (JS ≤ 150 KB first load, CLS ≤ 0.1, LCP ≤ 2.0 s on mid-range mobile).
- **FR-028**: Every block MUST meet WCAG 2.2 AA in all themes and both languages, use only design tokens, and respect reduced motion.

### Key Entities

- **Home page / Standard page / Legal page**: a page in the content tree with title, slug, language, body (blocks), SEO fields, publish state and history. Legal pages add version label and last-updated date.
- **Block**: one element of a page body: a type, its content fields, and the shared options.
- **Testimonial**: translatable quote, person name, role, optional photo.
- **Navigation menu**: translatable ordered list of links (label + page or URL) for the header.
- **Footer**: translatable about text, link columns and copyright line.
- **Announcement**: translatable message, optional link, style, start/end, dismissible.
- **Site settings**: one record: contact details, social links, UPI ID, like threshold.
- **Preview**: a short-lived token tied to an unsaved draft of one page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an Admin publishes a change to the home page, navigation or footer, the public site shows it within 10 s in 100% of automated end-to-end runs.
- **SC-002**: The CMS home page scores ≥ 90 in Lighthouse mobile performance, accessibility and best practices in English and Hindi, with first-load JS ≤ 150 KB, CLS ≤ 0.1 and LCP ≤ 2.0 s under real throttling (measured by CI).
- **SC-003**: The Hindi home page and a translated Standard page are 100% in Hindi (no English UI strings, Hindi document language, Hindi font), verified automatically, and pass a visual check for clipped Devanagari.
- **SC-004**: 100% of v1 blocks appear in the gallery in every variant and theme; automated accessibility checks of the gallery, the home page and a Standard page show 0 serious or critical violations in both themes and languages.
- **SC-005**: 100% of attempts to reach the content admin without satisfying the staff 2FA policy are blocked (automated tests cover every entry point), and Content Editors cannot publish without review (automated test).
- **SC-006**: A draft preview appears within 3 s of opening it, and expired or invalid preview links never show draft content (automated tests).
- **SC-007**: An Admin can create, compose (5 blocks), translate and publish a new Standard page in under 15 minutes without developer help (quickstart walk-through).

## Assumptions

- Admins use desktop browsers for the content admin; the admin itself is in English (Wagtail's Hindi admin locale is optional, not required).
- Hindi translations are done by people in the admin (manual translation, synced structure); machine translation is out of scope.
- Image uploads in the content admin are limited to JPG, PNG, WebP and AVIF up to 10 MB; video files wait for slice 004.
- The seeded stats and FAQ use honest, non-numeric-claim content (e.g., "100% free", "2 languages") until the owner supplies real figures; no fabricated testimonials are seeded.
- Legal text remains the slice-001 placeholder text, now editable in the CMS; the consent version recorded at sign-up stays the configured version and Admins update both together (noted on the Legal page form).
- The other page types in `docs/03-domain-model.md` (Courses index, Answers index) and blocks that depend on later data (6–9, 24–28, 30, 31) arrive with their slices.
- Production delivery (Cloudflare caching rules) is slice 014; this slice covers the website's own cache.

## Clarifications

### Session 2026-11-03

Resolved with documented defaults during an autonomous kickoff (the user asked for spec → plan → tasks → implementation in one run); each can be revisited in review.

- Q: Should Content Editors publish directly, or through review? → A: Through review (Wagtail moderation workflow on for Content Editors; Reviewers and Admins publish). Matches the permission matrix (Editor: CRU, no P).
- Q: What does `/hi/...` show when a page has no Hindi translation? → A: The English content with a Hindi notice and `lang="en"` on the content (not a 404), so links in Hindi never dead-end.
- Q: Do the hard-coded privacy/terms pages move into the CMS? → A: Yes, as Legal pages seeded with the current text; the consent version stays configuration-driven for now.
- Q: Preview mechanism ("draft mode")? → A: Preview renders through the website with a short-lived token per draft; how the website bypasses its cache is a plan decision.
- Q: Hero `video-bg` and uploaded-video embeds? → A: Deferred to slice 004 (needs the video pipeline); YouTube embed with click-to-load now.

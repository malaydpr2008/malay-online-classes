# Research: Course Structure & Catalog (Slice 003)

Each entry: decision · rationale · alternatives rejected. Slice-002 decisions (R1–R16 in
`specs/002-cms-core-home/research.md`) still apply; in particular R4 (paths follow the English tree),
R5 (wagtail-localize), R7 (one `cms` cache tag), R8 (builds without an API) and R16 (no client
components in CMS blocks).

## R1 · A new `courses` Django app; courses are Wagtail pages
- **Decision:** `apps/api/courses/` owns `CoursesIndexPage → CoursePage → ChapterPage → LessonPage` (Wagtail
  pages, `parent_page_types` / `subpage_types` fix the hierarchy), the taxonomy snippets (Subject, Tag,
  Instructor), `LearningPath` and the public course API. `cms` keeps the block library, rich text, paths and
  revalidation; `courses` imports from it.
- **Why:** `docs/02-course-structure.md` § 1 chose Wagtail pages for drafts, revisions, workflow and per-subtree
  permissions. A separate app keeps `cms` small and matches the domain model's app split.
- **Rejected:** plain Django models with a custom admin (re-builds revisions, preview, workflow and
  translation); putting everything into `cms` (one app owning two domains).

## R2 · Public paths: lessons skip the chapter
- **Decision:** the single `CoursesIndexPage` (slug `courses`, allowed despite the reserved-slug list because it
  *is* that route) lives under the English home. Public paths are computed in `courses/paths.py`, not from
  Wagtail's `url_path`: course `/courses/{course}`, lesson `/courses/{course}/{lesson}`, chapter
  `/courses/{course}#{chapter}` (no page of its own). `LessonPage.clean()` refuses a slug used by another lesson
  of the same course (FR-011). The slice-002 catch-all resolver ignores these page types (they return 404 there),
  so they are served only by the dedicated Next routes.
- **Rejected:** `/courses/{course}/{chapter}/{lesson}` (longer share links that break when a lesson moves
  between chapters).

## R3 · Taxonomy and paths are translatable snippets; course FKs are synchronised
- **Decision:** `Subject`, `Tag`, `Instructor` are `TranslatableMixin` snippets; `LearningPath` is a
  `TranslatableMixin + DraftStateMixin + RevisionMixin + LockableMixin + PreviewableMixin` snippet with orderable
  `PathItem`s (ClusterableModel). On course pages, `subject`, `tags`, `instructors` and `related_courses` are
  declared `SynchronizedField`s, so a Hindi course keeps pointing at the English source objects; the API
  localises each one through `translation_key` (falling back to English). The same applies to path items.
- **Why:** structure stays identical across languages (FR-006 of 002, spec US1-6) and a missing snippet
  translation can never block publishing a course translation.
- **Rejected:** letting wagtail-localize translate the FKs (a Hindi course could point at a different subject,
  or fail to sync until every snippet is translated); taxonomy as pages (slugs and tree positions nobody needs);
  django-taggit tags (not translatable).

## R4 · Denormalised course facts, computed on publish
- **Decision:** `CoursePage` stores `lesson_count`, `total_minutes`, `content_updated_at` (per locale).
  `LessonPage.save()` computes `duration_minutes` for articles from the body text: words ÷ 200 (en) or ÷ 150 (hi),
  rounded up, min 1. On `page_published` / `page_unpublished` / `post_page_move` / delete of a course, chapter or
  lesson, `courses.totals.recompute(course)` updates the course in every locale with `update_fields` (no new
  revision, no publish loop). A course is **public** when it is live, has `lesson_count > 0` and its ancestors
  are live; one queryset (`CoursePage.objects.public()`) is the only way the API reads courses (FR-010, SC-008).
- **Why:** catalog filters and sorts (duration buckets, "Shortest") become indexed column filters; no per-request
  aggregation.
- **Rejected:** computing totals per request (slow catalog); refusing to publish an empty course (Wagtail
  publishes parents and children separately, so editors would have to publish in a fixed order).

## R5 · Catalog query: English source rows, facet counts by exclusion
- **Decision:** `GET /api/v1/courses/` filters the **English** public courses (facets are synchronised fields),
  then serialises each one in the requested locale. Facet counts use the standard "exclude own facet" rule: each
  facet's counts are computed with every other facet's filter applied (5 grouped `COUNT` queries; < 200 courses
  expected for years). Paging: `page` (1-based) and fixed `page_size = 24`; the response has `count`, `results`,
  `facets`, `next_page`. Unknown values and parameters are dropped by the serializer (US3-6). Sorts:
  `recommended` = `-featured, sort_priority, -first_published_at`; `newest` = `-first_published_at`;
  `shortest` = `total_minutes, title`. Duration buckets: `lt1h` < 60 min, `1to5h` 60–300 min inclusive, `gt5h` > 300 min.
- **Rejected:** Postgres FTS / search backend (search is slice 010, clarification 1); client-side filtering of a
  full list (JS weight, breaks without JS).

## R6 · Catalog page rendering: dynamic route over cached data, form-based filters
- **Decision:** `/[locale]/courses` reads `searchParams`, so it renders per request, but every API fetch carries
  the `cms` tag and `revalidate: 300` (R7 of 002), so a render is a cached-data render (single-digit ms). Filters
  are a `<form method="get">` of checkboxes and selects with an Apply button (works without JS, US3-9). As built, a ~400 B
  inline script auto-submits on change (a full GET navigation to `#catalog-results`): the first CI run showed
  even a route-local client component pushed the catalog over the shared 153,600 B JS budget. "Load more" is a link to `?page=n+1` that renders
  pages 1…n+1 (cumulative, capped at 10) with `#results-{n}` focus, so every state has a URL and no JS is needed.
- **Why:** shareable URLs (FR-019), no JS dependency, LCP from server HTML.
- **Rejected:** infinite scroll (client fetching, focus loss, no URL per page); fully static catalog with
  client-side filtering (ships the catalog as JSON).

## R7 · Course landing and lesson reader: ISR routes with `generateStaticParams`
- **Decision:** `/[locale]/courses/[course]` and `/[locale]/courses/[course]/[lesson]` are ISR routes fed by
  `GET /api/v1/courses/{slug}/` and `GET /api/v1/courses/{slug}/lessons/{lesson}/`, both tagged `cms`.
  `generateStaticParams` lists public course and lesson slugs (empty when the API is absent at build, R8 of 002).
  A 404 from the API triggers the redirect lookup (R11) before `notFound()`.
- **Why:** constitution V (public pages SSG/ISR); publish → ≤ 10 s via the existing `cms` revalidation.

## R8 · Reader enhancements without layout shift
- **Decision:**
  - **Progress bar:** CSS scroll-driven animation (`animation-timeline: scroll(root)`), no JS; hidden where
    unsupported (`@supports`).
  - **Font size:** 3 steps via a `data-reader-size` attribute on the reader. An inline pre-paint script (same
    pattern as the announcement dismiss) applies the stored value from `localStorage` before first paint
    (no CLS); the toggle is a tiny client component on the lesson route only.
  - **TOC:** headings (h2/h3) are extracted by the API from the lesson body when it is served (rich-text headings
    get stable `id`s from their text in the same pass), returned as `toc: [{id, text, level}]`; rendered as a sticky `<nav>` (desktop) and a
    `<details>` (mobile). Current-section highlighting uses an `IntersectionObserver` client component on the
    lesson route; without JS the links still work (US2-8).
  - **Curriculum:** server-rendered `<details>` per chapter (sidebar on desktop, a tab panel on mobile).
  - **Mobile tabs:** Notes · Resources · Curriculum as server-rendered sections with an inline-script tab
    upgrade (the same component pattern as the Tabs block, R10).
- **Rejected:** a reader library; client-side TOC extraction (layout shift, no-JS failure).

## R9 · Code block: Pygments tokens from the API
- **Decision:** `CodeBlock` (`language` choice of ~20 common languages + `text`, `filename`, `code`,
  `highlight_lines` such as `"3,5-7"`). Its `get_api_representation` runs Pygments on the server and returns
  `lines: [[{c: "k", t: "def"}, …], …]` (short token classes) plus `highlight: [3,5,6,7]`. The React block maps
  classes to token colours defined in `tokens.css` (light/dark, contrast-tested). The copy button is a
  `<button hidden>` revealed and wired by a ~300 B inline script (R16 of 002); it announces "Copied" through an
  `aria-live` region.
- **Why:** server-side, typed (no HTML strings), no web dependency, usable by the RN app later.
- **Rejected:** Shiki in a server component (large server bundle, theme JSON per language); highlighted HTML
  strings (needs `dangerouslySetInnerHTML` and a second sanitiser).

## R10 · Tabs block: server panels + inline progressive enhancement
- **Decision:** `TabsBlock` = 2–6 `{title, body: simple-blocks stream}`. Server HTML renders every panel with an
  `<h3>` title (no-JS: all visible, US5-4). A ~600 B inline script upgrades it to the WAI-ARIA tabs pattern
  (`role=tablist/tab/tabpanel`, roving tabindex, arrows, Home/End). The simple-blocks stream is the same nested
  stream as `Columns` (002), so Tabs cannot nest Tabs.
- **Rejected:** a client component (R16 of 002: would land in the home chunk); `<details name>` exclusive
  accordions (not the tabs pattern, US5-4).

## R11 · Redirects: Wagtail's `Redirect` model, our path computation
- **Decision:** add `wagtail.contrib.redirects` (model + admin only; its middleware is not used, Wagtail doesn't
  serve). Handlers in `courses/redirects.py`:
  - **pages:** before a slug change or move (`pre_page_move`, and `Page.save` comparing the stored slug), compute
    the public paths of the page and all its public descendants (`courses/paths.py`, or `cms/paths.py` for CMS
    pages); after it, create `Redirect(old_path, redirect_page=page, is_permanent=True)` for each changed path.
  - **snippets** (Subject, LearningPath): on slug change, `Redirect(old_path, redirect_link=new_path)`.
  - **chains:** existing redirects whose target is the old path are repointed (chain flattening, US6-3);
    redirects whose `old_path` equals a now-live path are deleted (US6-4).
  - Paths are stored locale-free (`/courses/x`); the Hindi prefix is applied on lookup (US6-1).
  - `GET /api/v1/redirects/resolve/?path=` → `{to, permanent}` | 404. Next calls it only on a 404 (lesson,
    course, subject, path and the CMS catch-all) and answers with `permanentRedirect(localisedTo)`.
- **Why:** reuse Wagtail's admin UI (US6-5, "view, edit, delete") with our canonical paths.
- **Rejected:** `WAGTAILREDIRECTS_AUTO_CREATE` alone (it uses Wagtail `url_path`s, which don't match our public
  paths, and doesn't handle snippets); a Next middleware lookup on every request (latency on every page).

## R12 · Math: KaTeX → MathML on the web server
- **Decision:** `MathBlock` (`latex`, optional `caption`) and inline maths in rich text written `\( … \)` (as built: no Draftail entity; the
  RichText block replaces the delimiters with MathML on the server). The web block calls
  `katex.renderToString(latex, {output: "mathml", throwOnError: false})` in a **server component**: no KaTeX CSS
  or fonts are needed (MathML Core renders natively in Chromium, Firefox and Safari), nothing ships to the browser,
  and MathML is accessible to screen readers. A parse error renders the source in `<code>` with a quiet error mark
  (US5-2).
- **Why:** server-only, no CSS on routes that don't use it (unlike `output: "html"`, which needs the KaTeX
  stylesheet and fonts), and the RN app can render MathML/LaTeX itself.
- **Rejected:** KaTeX HTML output (≈ 25 KB CSS + fonts; a CSS import in a block would load on every CMS page,
  the R16 problem for CSS); rendering in Python (no maintained KaTeX port; MathJax-node needs Node in the api
  image).

## R13 · Documents: served only when referenced by public content
- **Decision:** Wagtail documents in the existing collections (002 R11 permissions). Allowed extensions: pdf,
  docx, xlsx, pptx, png, jpg, zip; max 25 MB. Files are never served from `/media/documents/` (Caddy refuses it,
  like original images). `GET /api/v1/documents/{id}/{filename}` streams the file (`FileResponse`,
  `Content-Disposition: attachment`) only if Wagtail's `ReferenceIndex` shows a reference from a public course,
  lesson, path or live CMS page; otherwise 404 (SC-008). The download list block and resources return
  `{title, url, extension, size_bytes}`.
- **Rejected:** Wagtail's own `serve` view (we mount no Wagtail URLs, and it doesn't know our "public" rule);
  public media URLs (drafts' documents would be reachable).

## R14 · Course carousel and path showcase: resolved by the API
- **Decision:** `CourseCarouselBlock` (`source`: featured / subject / tag / manual / newest, `subject`, `tag`,
  `courses` (manual), `limit` 3–12, `card_size` S/M/L) and `PathShowcaseBlock` (`variant` stepper/cards, `paths`).
  Their `get_api_representation` returns the resolved, localised course cards / paths (public only), so the web
  blocks are dumb server components and the result is cached under the `cms` tag. An empty result yields
  `cards: []` and the block renders nothing (US5-6). Scrolling is CSS scroll-snap with prev/next links (no JS),
  like Testimonials.
- **Why:** R16 of 002 (no client components in blocks), one cache, works for RN.
- **Rejected:** blocks fetching from the web server (a second fetch path, per-block cache rules).

## R15 · Cache invalidation: the existing `cms` tag
- **Decision:** course, chapter and lesson pages already fire the 002 page signals. `courses/signals.py` adds the
  new snippets (Subject, Tag, Instructor, LearningPath publish/unpublish/delete) and the totals recompute to the
  same coalesced `cms` revalidation. Catalog, landing, lesson, subject and path pages all fetch with the `cms` tag,
  so one publish refreshes every listing and carousel (FR-020).
- **Rejected:** per-course tags (carousels, rows and related courses make dependencies wide; 002 R7's reasoning
  still holds at this size).

## R16 · Structured data
- **Decision:** course landing pages render `Course` JSON-LD (`name`, `description`, `inLanguage`,
  `provider` = Organization from SiteSettings, `isAccessibleForFree: true`, `offers` with price 0 INR,
  `hasCourseInstance` with `courseMode: "online"` and `courseWorkload` from `total_minutes`), and `FAQPage` when
  the course has an FAQ (reusing the 002 FAQ JSON-LD helper). Lessons render `BreadcrumbList`.
- **Rejected:** deferring all structured data to slice 008 (Course and FAQ rich results are part of the landing
  page contract in `docs/02-course-structure.md`).

## R17 · Course cover and card images
- **Decision:** cover is a required 16:9 `ImageBlock`-style field (image + alt); renditions `fill-{480x270,
  800x450,1200x675,1600x900}` in AVIF/WebP (002 R13). The landing hero cover is the LCP element
  (`fetchpriority="high"`); cards are lazy except the first row of the catalog (first 4 eager).
- **Rejected:** generating covers from a template now (assumption in spec; later slice).

## R18 · Seed and CI
- **Decision:** `manage.py seed_courses` (idempotent, en + hi) creates the content of FR-032 using
  `copy_for_translation` for Hindi (002 R5), plus updates the seeded navigation's Courses link; `just seed-courses`
  wraps it. The CI E2E stack and the Lighthouse job run it after `seed_cms`. The Lighthouse matrix adds
  `/courses` and `/hi/courses` (catalog gates per constitution V) and one course landing page (advisory LCP 2.5 s).
- **Rejected:** fixtures (`loaddata`) for pages (tree paths and revisions make JSON fixtures brittle).

## Superseded by mini-slice 003a (2026-11-03)
R8's pre-paint size script, R9's copy-button script, R10's tabs script and R6's catalog auto-apply script are no
longer per-page inline scripts: one shell script (`components/shell/enhance-script.ts`) handles them through
`data-enhance` markers, also after client-side navigation, without hydration mismatches
(`specs/003a-runtime-quality/spec.md`).

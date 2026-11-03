# Feature Specification: Course Structure & Catalog (Slice 003)

**Feature Branch**: `003-course-catalog`

**Created**: 2026-11-03

**Status**: Draft

**Input**: User description: "Slice 003 · Course structure & catalog — courses can be authored and browsed, starting with text lessons. Scope: Subject, Tag, Instructor, Course/Chapter/Lesson pages (formats series/masterclass/text), article lessons, resources, LearningPath, course landing, lesson reader, catalog with facets and URL filters, subject pages, redirects on slug change, blocks 6, 7, 17–19, 21, 22. Acceptance: an admin creates a 3-chapter text course in admin and it is browsable, filterable and readable in both languages. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 003, `docs/02-course-structure.md` §§ 1–4, 8, 9, `docs/03-domain-model.md`, `docs/04-roles-permissions.md`, `docs/05-information-architecture.md`, `docs/06-cms-blocks.md`)

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone reading the public site, signed in or not.
- **Content Editor:** staff with the Content Editor role. Creates and edits courses, lessons, subjects, tags, instructors and paths; submits for review.
- **Reviewer:** staff with the Reviewer role. Approves and publishes.
- **Admin:** Super Admin or Admin. Everything.

All staff reach the content admin only under the slice-001/002 staff policy (signed in, TOTP set up, 2FA used this session).

### User Story 1 - An admin authors a 3-chapter text course in both languages (Priority: P1)

An Admin opens the content admin and creates a course: picks the format (Text), a subject, tags,
level, the language spoken in the content, instructors, a 16:9 cover, a short description, "What
you'll learn" outcomes, prerequisites, audience, an "About" body, an FAQ and course-level
downloads. They add three chapters, and inside each chapter add article lessons whose bodies are
built from the lesson block subset, plus a resource lesson with a worksheet. They translate the
course, its chapters and lessons into Hindi, preview, and publish. Lesson count, total reading
time and "last updated" are computed automatically. A Content Editor does the same but submits
for review.

**Why this priority**: it is the slice's acceptance criterion and the source of every other page in the slice; without authored courses there is nothing to browse or read.

**Independent Test**: as an Admin with 2FA, create subject "Mathematics", a tag, an instructor, and a Text course with 3 chapters × 2 article lessons and 1 resource lesson; translate to Hindi; publish. The public API returns the course with 3 chapters in order, 7 lessons, a computed reading time and both languages.

**Acceptance Scenarios**:

1. **Given** an Admin in the content admin, **When** they create a course under the courses section, **Then** the form asks for format, subject, level, content language, cover, short description (≤ 160 characters), 4–8 outcomes and the other course fields, and refuses to save without a subject, a cover with alt text, or a short description.
2. **Given** a course, **When** the Admin adds chapters and lessons, **Then** chapters can only be created inside a course and lessons only inside a chapter, each keeps the order the Admin gives it, and the admin offers only the lesson kinds available in this slice (article, resource).
3. **Given** an article lesson, **When** the Admin edits its body, **Then** only the lesson block subset is offered (rich text, callout, code, math, table, tabs, image, video embed, quote, download list, accordion).
4. **Given** a published course, **When** its lessons change, **Then** the lesson count, total duration (sum of lesson reading times) and "last updated" date shown publicly are recalculated on publish.
5. **Given** a Content Editor, **When** they create or edit a course, chapter or lesson, **Then** they can save drafts and submit for review but cannot publish; the public site is unchanged until a Reviewer or Admin publishes.
6. **Given** a course with an English source, **When** a translator creates the Hindi translation, **Then** titles, descriptions, outcomes, FAQ, block text and alt text are translatable while structure (chapters, lesson order, subject, tags, format) stays in sync with English.
7. **Given** a course that is unpublished or still a draft, **When** a Visitor requests it, a chapter or a lesson, **Then** they get the 404 page and it appears in no catalog, subject page, carousel or path.

---

### User Story 2 - A Visitor reads a course landing and its lessons (Priority: P1)

A Visitor opens a course at `/courses/{course}` (or `/hi/courses/{course}`) and sees the hero
(cover, title, subtitle, format/level/language badges, lesson count, duration, last updated,
**Start learning**), the outcome grid, the curriculum (chapters → lessons with kind icon and
duration, first chapter expanded), About, prerequisites and audience, instructor cards,
resources, FAQ, related courses and the learning paths containing it. **Start learning** opens
the first lesson in the reader at `/courses/{course}/{lesson}`: a comfortable article layout with
a sticky table of contents, a reading progress bar, a font-size toggle, good Devanagari
typography, the lesson's resources, a curriculum sidebar (desktop) or curriculum tab (mobile),
and Previous / Next links across chapters.

**Why this priority**: "readable in both languages" is the acceptance criterion; this is what learners actually use.

**Independent Test**: open the course from US1 at `/courses/{slug}` and `/hi/courses/{slug}`; check every section; follow **Start learning** and page through all 7 lessons with Next, then back with Previous; use the TOC and font-size toggle; check with keyboard only and with JavaScript disabled.

**Acceptance Scenarios**:

1. **Given** a published course, **When** a Visitor opens its landing page, **Then** they see the sections listed above in that order, with the hero title as the largest element, and sections that have no content (e.g., no FAQ) are omitted rather than shown empty.
2. **Given** the curriculum section, **When** it renders, **Then** chapters appear in order with their lessons, the first chapter is expanded, each lesson shows a kind icon, its title and its duration, and every lesson title links to the reader.
3. **Given** a lesson, **When** a Visitor opens it, **Then** the reader shows the lesson title, chapter name, reading time, the body, a table of contents built from the body's headings, and Previous / Next links that cross chapter boundaries (no Previous on the first lesson, no Next on the last; the last lesson links back to the course).
4. **Given** the reader, **When** the Visitor scrolls, **Then** a progress bar shows how far through the article they are; the TOC stays visible on desktop and highlights the current section; the font-size toggle (3 sizes) is remembered on the device.
5. **Given** the Hindi version, **When** a Visitor opens `/hi/courses/{course}/{lesson}`, **Then** all fixed labels and the content are in Hindi with Hindi language markup, and Devanagari body text uses line-height ≥ 1.75 with no clipped matras.
6. **Given** a lesson or course with no published Hindi translation, **When** its `/hi/...` path is opened, **Then** the English content shows with a Hindi notice and English language markup (same rule as slice 002 pages).
7. **Given** a course with an FAQ, **When** a search engine reads the landing page, **Then** the FAQ is present as FAQ structured data and the course as Course structured data, in the page's language.
8. **Given** JavaScript is disabled, **When** a Visitor reads a lesson, **Then** the body, TOC links, Previous / Next and curriculum all work; only the progress bar, TOC highlighting and font-size memory need JavaScript.

---

### User Story 3 - A Visitor browses and filters the catalog and subject pages (Priority: P1)

A Visitor opens `/courses` and, with no filters, sees rows: Featured courses, Learning paths, and
one row per subject. They filter by Subject, Format, Level, Content language and Duration
(< 1 h, 1–5 h, 5 h +), and sort by Recommended, Newest or Shortest; the page becomes a grid of
course cards and the URL reflects every choice, so the filtered view can be shared on WhatsApp
and opens identically. Each card shows the cover, format badge, title, instructor, lesson count,
duration and level. A subject page at `/subjects/{subject}` shows the subject's introduction and
the catalog pre-filtered to that subject.

**Why this priority**: "browsable, filterable" is the acceptance criterion; the catalog is the second most visited page after home and has its own performance budget.

**Independent Test**: with 3+ published courses across 2 subjects and 2 formats, open `/courses`; apply Subject = Mathematics and Format = Text, copy the URL into a new window and get the same results; clear filters; open `/subjects/mathematics` and `/hi/subjects/mathematics`.

**Acceptance Scenarios**:

1. **Given** published courses, **When** a Visitor opens `/courses` with no filters, **Then** they see a Featured row (courses marked featured, by sort priority), a Learning paths row (if any are published), and one row per subject that has published courses, each linking to the subject page.
2. **Given** the catalog, **When** the Visitor chooses any combination of filters and a sort, **Then** only matching published courses appear, a result count is shown, the URL query holds every choice, and opening that URL fresh shows the same results in the same order.
3. **Given** filters within one facet (e.g., Format = Text or Series), **When** applied, **Then** they combine with OR inside the facet and AND across facets; each facet option shows how many courses it would match.
4. **Given** more matching courses than fit on one page, **When** the Visitor reaches the end of the grid, **Then** they can load the next page of results without losing their filters, and each page of results has its own shareable URL.
5. **Given** filters that match nothing, **When** applied, **Then** an empty state explains it and offers to clear filters.
6. **Given** an unknown filter value in the URL (e.g., an archived subject), **When** the page opens, **Then** the unknown value is ignored and the rest of the filters apply.
7. **Given** a subject page, **When** a Visitor opens `/subjects/{subject}`, **Then** they see the subject's name, introduction (CMS blocks) and its published courses with the same filters (subject fixed), in both languages.
8. **Given** the catalog page, **When** measured on an emulated mid-range phone, **Then** it meets the catalog budgets (LCP ≤ 2.0 s under real throttling, CLS ≤ 0.1, Lighthouse ≥ 90), and the home page JS budget is not regressed.
9. **Given** JavaScript is disabled, **When** a Visitor uses the filters, **Then** they still work (submitting the filter form reloads the page with the new URL).

---

### User Story 4 - Learning paths group courses toward a goal (Priority: P2)

An editor creates a learning path (title, description, cover, level, an ordered list of courses
with optional notes such as "Do this after…"); the estimated total hours are computed from the
courses. Visitors see it at `/paths/{path}` as a vertical stepper of course cards with a
**Start path** call to action, find all paths at `/paths`, and see the paths that contain a
course on that course's landing page.

**Why this priority**: paths are part of the course structure and the catalog rows, but a single course is useful without them.

**Independent Test**: create "Class 10 Maths – complete" with 3 courses and a note on the second; publish; open `/paths`, `/paths/{slug}`, `/hi/paths/{slug}`, and the landing page of each course in it.

**Acceptance Scenarios**:

1. **Given** a published path, **When** a Visitor opens `/paths/{path}`, **Then** they see the title, description, level, estimated hours, and the courses in order as a numbered stepper with each course's note; **Start path** opens the first course.
2. **Given** a path containing an unpublished course, **When** it renders, **Then** that course is skipped and the hours exclude it.
3. **Given** `/paths`, **When** opened, **Then** all published paths appear as cards in sort-priority order.
4. **Given** a course in one or more paths, **When** its landing page renders, **Then** those paths are listed with links.

---

### User Story 5 - Course and lesson blocks for teaching content (Priority: P2)

Editors use new blocks: **Code** (language, optional filename, line highlights, copy button),
**Math** (display formula), **Table** (header row, striped, scrolls on small screens), **Tabs**
(2–6 tabs of simple blocks), **Download / resource list** (document cards with type and size) in
lessons and pages, and **Course carousel** (source: featured, subject, tag, manual or newest; card
size S/M/L) and **Learning-path showcase** (stepper or cards) on pages such as home and subject
pages. Every new block appears in the `/dev/blocks` gallery in every variant and theme.

**Why this priority**: text courses for maths and computer subjects need code, formulas and tables, but a first course can be written with rich text and callouts alone.

**Independent Test**: open `/dev/blocks`; each new block shows in every variant and theme in both languages and passes automated accessibility checks. Add a course carousel (source: subject) to the home page and publish; it shows that subject's courses.

**Acceptance Scenarios**:

1. **Given** a Code block, **When** rendered, **Then** the code is syntax-highlighted on the server, highlighted lines are marked, long lines scroll horizontally, and a copy button copies the code (keyboard accessible, announced to screen readers).
2. **Given** a Math block (and inline math in rich text), **When** rendered, **Then** the formula is typeset on the server, readable by screen readers, and an invalid formula shows its source text with a quiet error mark instead of breaking the page.
3. **Given** a Table block, **When** viewed on a narrow phone, **Then** the table scrolls horizontally inside its own area without widening the page, and header cells are announced as headers.
4. **Given** a Tabs block, **When** used with a keyboard, **Then** tabs follow the standard keyboard pattern (arrow keys, Home/End); with JavaScript disabled all tab panels are visible one after another with their titles.
5. **Given** a Download list, **When** rendered, **Then** each item shows title, file type and size, and downloads the document; documents are never listed for unpublished content.
6. **Given** a Course carousel with any source, **When** rendered, **Then** it shows only published courses in the page's language (falling back to English titles if not translated), and an empty source hides the block.
7. **Given** a Learning-path showcase, **When** rendered as stepper or cards, **Then** it shows the chosen path(s) with their ordered courses.
8. **Given** any new block, **When** it is on a page, **Then** it adds no client code to pages that do not use it, and the home page budget holds with a carousel on it.

---

### User Story 6 - Links never break when content is renamed or moved (Priority: P3)

When an editor changes the slug of a published course, lesson, subject or path (or moves a
lesson to another chapter), the old URL permanently redirects to the new one, in both languages,
so links shared on WhatsApp keep working.

**Why this priority**: important for sharing, but rare in the first weeks of content.

**Independent Test**: publish a lesson, open its URL, change the lesson slug and republish; the old URL redirects (permanent) to the new one in English and Hindi.

**Acceptance Scenarios**:

1. **Given** a published item whose slug changes, **When** it is republished, **Then** a permanent redirect from the old path to the new path is created automatically for both languages.
2. **Given** a renamed course, **When** an old lesson URL under the old course slug is opened, **Then** it redirects to the same lesson under the new course slug.
3. **Given** a chain of renames (A → B → C), **When** A is opened, **Then** it redirects straight to C (no chains, no loops).
4. **Given** a new item that takes a slug an old redirect uses, **When** it is published, **Then** the live item wins and the stale redirect is removed.
5. **Given** an Admin, **When** they open the redirects list in the admin, **Then** they can see, edit and delete redirects.

---

### Edge Cases

- A published course with no published lesson (in a published chapter) is not public yet: it returns 404 and appears in no listing, and the admin shows a warning on the course; a chapter with no published lessons is hidden publicly.
- A course is unpublished while a Visitor is reading one of its lessons: the next request returns 404 and the course disappears from every listing within 10 s.
- A subject with no published courses: hidden from catalog rows and facets; its page still renders its introduction with an empty state.
- A course whose subject is archived: stays visible under its own URL; the subject facet hides the archived subject.
- A lesson slug equal to a chapter slug or another lesson's slug in the same course: refused (lesson URLs are unique within a course regardless of chapter).
- A lesson whose body has no headings: no TOC is shown.
- A very long article (10,000+ words): the reader stays responsive, and its reading time is shown in hours and minutes (e.g., "1 h 10 min").
- A Hindi title: the slug stays ASCII (taken from the English source); Hindi pages mirror English paths.
- A course marked featured but unpublished: never shown.
- A facet URL with many values or junk parameters: unknown parameters are ignored; the page never errors.
- Course slugs that would shadow a lesson route or app route are refused (same reserved-slug rule as slice 002).
- A masterclass-format course: can be created, but masterclass lessons must be video lessons, which arrive in slice 004, so it stays non-public (rule above) until then; the admin says so.
- Two editors editing the same course: the CMS lock and revision history prevent silent overwrites.

## Requirements *(mandatory)*

### Functional Requirements

**Taxonomy and people**
- **FR-001**: The CMS MUST provide **Subjects** (name, slug, short description, colour, icon, introduction made of blocks, sort order, archived flag), translatable, each with a public page at `/subjects/{subject}`.
- **FR-002**: The CMS MUST provide **Tags** (name, slug), translatable names, attachable to many courses.
- **FR-003**: The CMS MUST provide **Instructor** profiles (name, title, photo with alt text, short bio, optional link to a staff user account), translatable bio and title. In this slice Instructor profiles are content only: Instructor-role users get no course-editing access (see FR-013).

**Course structure (authoring)**
- **FR-004**: Courses, chapters and lessons MUST be content pages in a fixed hierarchy (Courses section → Course → Chapter → Lesson), with drafts, revisions, scheduled publishing, preview, locking and the review workflow of slice 002.
- **FR-005**: A Course MUST have the fields of `docs/02-course-structure.md` § 3 that this slice needs: title, subtitle, slug, format (series / masterclass / text), one primary subject, tags, level (beginner / intermediate / advanced / all levels), content language (English / Hindi / bilingual), cover image (16:9, alt text required), short description (≤ 160 characters), about (blocks), outcomes (4–8), prerequisites, audience, instructors (ordered), FAQ (question, answer), resources (documents), related courses (manual, ordered), featured flag and sort priority. Trailer and offline-program link wait for slices 004 and 011.
- **FR-006**: A Chapter MUST have title, slug, order (its position) and optional summary; `is_preview_free` is stored but ignored.
- **FR-007**: A Lesson MUST have title, slug, order, kind, body (lesson block subset), resources (documents), duration and an "allow comments" flag (stored for slice 006). This slice supports kinds **article** and **resource**; **video** is defined but not authorable until slice 004.
- **FR-008**: Lesson duration MUST be computed for articles as reading time from the body text (English and Hindi at their own reading speeds, rounded up to the minute, minimum 1 min) and entered by the editor for resource lessons (default 5 min).
- **FR-009**: On publish of a course, chapter or lesson, the course's lesson count, total duration and last-updated date MUST be recomputed from its published lessons.
- **FR-010**: A course MUST be public only when it, at least one of its chapters and at least one lesson in such a chapter are published; otherwise it is treated as unpublished everywhere and the admin warns the editor. Masterclass courses accept only video lessons (slice 004), so they cannot become public in this slice.
- **FR-011**: Lesson URLs MUST be `/courses/{course}/{lesson}` (chapters are not part of the URL), so lesson slugs MUST be unique within a course.
- **FR-012**: Course, subject and path slugs MUST be unique, ASCII, and MUST NOT collide with reserved app routes.
- **FR-013**: Permissions MUST follow `docs/04-roles-permissions.md` and the slice-002 CMS rules: Admins create, edit, publish and delete; Content Editors create and edit and submit for review; Reviewers edit, approve and publish. Instructor-role users, Learners and non-content staff have no access to course authoring in this slice; per-course "edit own courses" access for Instructors is deferred to a later slice.

**Learning paths**
- **FR-014**: The CMS MUST provide **Learning paths** (title, slug, description, cover, level, ordered courses with an optional note each, featured flag, sort priority), translatable, with estimated total hours computed from the published courses in it.
- **FR-015**: The site MUST show `/paths` (all published paths) and `/paths/{path}` (US4).

**Delivery (API and pages)**
- **FR-016**: Every page in this slice MUST read content only through the documented REST API and generated client: list courses with filters, facet counts, sort and pagination; read a course (landing data, curriculum, instructors, related courses, paths containing it); read a lesson with its neighbours (previous / next); list and read subjects, tags, instructors and paths.
- **FR-017**: The API MUST only ever return published content in the requested language, falling back to English with a "not translated" flag when no Hindi translation is published.
- **FR-018**: Catalog filters MUST be Subject, Format, Level, Content language and Duration (< 1 h = under 60 min; 1–5 h = 60–300 min inclusive; 5 h + = over 300 min, by total course duration), multi-select within a facet (OR) and combined across facets (AND), with live counts per option. Sorts MUST be Recommended (featured first, then sort priority, then newest), Newest (first published) and Shortest (total duration). "Most watched" waits for learner progress (slice 005).
- **FR-018a**: The catalog MUST NOT offer text search in this slice; search (full-text, typo-tolerant) is slice 010.
- **FR-019**: Every catalog state (filters, sort, page) MUST be represented in the URL query and reproduce the same results when opened directly.
- **FR-020**: Course, lesson, subject, path and catalog pages MUST be served from the website's cache and refresh within 10 s of a relevant publish, unpublish, move or delete (including listings and carousels that show the changed course), with the hourly safety net of slice 002.
- **FR-021**: Course landing and lesson pages MUST expose title, description, social image (the cover), canonical URL and alternate-language links; course landing pages MUST output Course structured data and, when an FAQ exists, FAQ structured data.

**Reader**
- **FR-022**: The lesson reader MUST provide: table of contents from the body's headings (sticky on desktop, collapsible on mobile), a reading progress bar, a 3-step font-size toggle remembered on the device, Previous / Next across chapters, the lesson's resources, and the course curriculum (sidebar on desktop, tab on mobile) with the current lesson marked.
- **FR-023**: Hindi body text MUST use the Hindi font with line-height ≥ 1.75; English body text 17–18 px base size.
- **FR-024**: "Mark complete", resume, progress rings and "Continue learning" are NOT part of this slice (slice 005); the reader MUST NOT show placeholders for them.

**Blocks**
- **FR-025**: The block library MUST add: Course carousel (6), Learning-path showcase (7), Code (17), Math (18, plus inline math in rich text), Table (19), Tabs (21, nested simple blocks) and Download / resource list (22), each with the variants of `docs/06-cms-blocks.md` and the shared options, each appearing in `/dev/blocks`.
- **FR-026**: Lesson bodies MUST be limited to the lesson-only subset of `docs/06-cms-blocks.md`; Course carousel and Learning-path showcase are for pages (home, standard, subject introduction), not lessons.
- **FR-027**: Code and Math MUST be rendered on the server; only the copy button, tabs and reader enhancements may ship browser code, and only on pages that use them.

**Redirects**
- **FR-028**: Changing the slug of, or moving, a published course, chapter, lesson, subject or path MUST create permanent redirects from every affected old path to the new path, in both languages, flattening chains and never shadowing live content (US6). Admins MUST be able to view, edit and delete redirects.

**Languages, accessibility and performance**
- **FR-029**: All fixed strings added by this slice (badges, facet names, sort names, empty states, reader controls, duration formats, durations like "1 h 20 min") MUST exist in English and Hindi, and durations and counts MUST be formatted for the page's language.
- **FR-030**: Every page and block in this slice MUST meet WCAG 2.2 AA in all themes and both languages (keyboard, focus, contrast, landmarks, headings) and respect reduced motion.
- **FR-031**: The catalog MUST meet constitution V's catalog budget (LCP < 2.0 s on mid-range mobile over 4G); course landing and lesson pages target LCP ≤ 2.5 s and CLS ≤ 0.1 (measured and reported in CI, not a merge gate in this slice); the home page MUST stay within its 150 KB first-load JS budget.

**Seed**
- **FR-032**: A seed command MUST create (idempotently) demo content for development and CI: 2 subjects, 3 tags, 1 instructor, one 3-chapter Text course (bilingual) and one Series course of article lessons, and one learning path; it is not run in production unless asked.

### Key Entities

- **Subject**: a primary category of courses, with a public page and block introduction.
- **Tag**: a cross-cutting label on courses.
- **Instructor**: a public teacher profile, optionally linked to a staff account.
- **Courses section**: the single parent of all courses (the catalog's root in the content tree).
- **Course**: format, subject, tags, level, content language, cover, descriptions, outcomes, FAQ, resources, instructors, related courses, curation fields, computed totals.
- **Chapter**: an ordered section of a course.
- **Lesson**: an ordered unit inside a chapter; kind, block body, resources, duration.
- **Learning path**: an ordered list of courses with notes, and computed hours.
- **Document**: an uploaded file (PDF, worksheet) used as a resource, with title, type and size.
- **Redirect**: an old path that permanently points to a current page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Admin creates a 3-chapter text course (6+ lessons), translates it and publishes it, and it is browsable in the catalog, findable by every facet value it has, and readable lesson by lesson in English and Hindi (automated end-to-end test, both languages).
- **SC-002**: An Admin who has done it once can create and publish a 3-chapter, 6-lesson text course (content already written) in under 30 minutes without developer help (quickstart walk-through).
- **SC-003**: 100% of filter and sort combinations tested produce the same results when their URL is opened in a new browser session (automated test).
- **SC-004**: The catalog scores ≥ 90 in Lighthouse mobile performance, accessibility and best practices in English and Hindi, with LCP ≤ 2.0 s and CLS ≤ 0.1 under real throttling; the home page stays ≤ 150 KB first-load JS (measured by CI).
- **SC-005**: Course landing and lesson pages score ≥ 90 in Lighthouse mobile accessibility and best practices, and automated accessibility checks of catalog, subject, course, lesson, path pages and the new gallery blocks show 0 serious or critical violations in both themes and languages.
- **SC-006**: A publish or unpublish of a course is reflected on its landing page and in the catalog within 10 s in 100% of automated end-to-end runs.
- **SC-007**: 100% of old URLs of renamed published items redirect permanently to the current URL in one hop, in both languages (automated tests).
- **SC-008**: Unpublished or draft courses, chapters, lessons and their documents are never returned by the public API or pages (automated tests cover each endpoint).

## Assumptions

- Course authoring happens in the existing content admin at `/cms-admin/`, with the slice-002 staff policy, review workflow, preview and translation tooling.
- Hindi translations are made by people in the admin (synced structure); slugs and paths come from the English source.
- Reading speed for reading time: about 200 words per minute for English and 150 for Hindi.
- Video lessons, the masterclass page (`/masterclass/{course}`), trailers and the video player are slice 004. Progress, resume, "Continue learning", bookmarks/Save and "Most watched" are slice 005. Likes and comments are slice 006. Share bar, generated OG images and the sitemap entries are slice 008. The donate card is slice 009. Similarity-based related courses are slice 010.
- Documents (resources) accept PDF, DOCX, XLSX, PPTX, images and ZIP up to 25 MB, and are served only for published content.
- The "Courses" and "Paths" entries in the header navigation (CMS-editable since slice 002) are pointed at the new pages by the seed; the "coming soon" placeholders for these routes are removed.
- Course cover template generation (subject colour band + title when no cover is uploaded) is out of scope; a cover is required.

## Clarifications

### Session 2026-11-03

- Q: Does `/courses` get a text search box in this slice, or does search wait for slice 010? → A: Wait for slice 010; the catalog ships with facets, sort and URL filters only (FR-018a).
- Q: Can Instructor-role users edit the courses they are assigned to in this slice? → A: No. Only Content Editors, Reviewers and Admins author courses; Instructor profiles are public content, optionally linked to a user; per-course instructor access is deferred (FR-003, FR-013).
- Defaults recorded without a question (revisit in review): lesson kinds article + resource now, video in 004; masterclass courses stay non-public until 004 (FR-010); a cover is required (no generated cover template yet); catalog paging is "load more" with a shareable URL per page rather than infinite scroll; "Most watched" sort waits for 005.

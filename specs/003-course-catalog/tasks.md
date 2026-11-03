---
description: "Task list for Slice 003 · Course Structure & Catalog"
---

# Tasks: Course Structure & Catalog (Slice 003)

**Input**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: **included**, written first for domain rules (constitution III): course structure, public rule, totals and reading time, catalog filters/facets, permissions, redirects, document guard. Every story has an acceptance test.

## Format: `[ID] [P?] [Story] Description`
[P] = parallelisable (different files, no unfinished dependency). [USn] = user story from spec.md.
Use `/new-api-resource` for each new model/endpoint and `/new-cms-block` for each block.

---

## Phase 1: Setup

- [x] T001 Add `pygments` to `apps/api/pyproject.toml` (`uv lock`, `uv sync`) and `katex` to `apps/web/package.json` (`pnpm install`); add an ESLint `no-restricted-imports` rule in `apps/web/eslint.config.mjs` allowing `katex` only in `src/blocks/Math.tsx`
- [x] T002 Create the `courses` app skeleton (`apps/api/courses/{__init__,apps}.py`, `models/`, `tests/`, `management/commands/`); add `courses` and `wagtail.contrib.redirects` to `INSTALLED_APPS` and set `WAGTAILDOCS_EXTENSIONS` / document max size (25 MB) in `apps/api/config/settings/base.py`
- [x] T003 [P] Caddy: refuse `/media/documents/*` in `infra/docker/caddy/Caddyfile.dev` (and the CI/prod Caddyfiles); add `just seed-courses` to `justfile`; CI api command in `infra/docker/compose.ci.yml` runs `seed_courses` after `seed_cms`

## Phase 2: Foundational (blocks every story)

- [x] T004 Models per [data-model.md](data-model.md) in `apps/api/courses/models/{pages,taxonomy,paths_snippet}.py`: `CoursesIndexPage`, `CoursePage`, `ChapterPage`, `LessonPage` (parent/subpage types, synchronised fields R3, orderables), `Subject`, `Tag`, `Instructor`, `LearningPath` + `PathItem`; lesson body uses a new `LessonBodyBlock` (lesson-only subset of the 002 blocks for now) in `apps/api/cms/blocks/__init__.py`; `makemigrations courses`. Tests first in `courses/tests/test_models.py` (hierarchy, reserved slugs with the `courses` index exception, lesson slug unique per course across chapters, outcomes 4–8, cover alt required, masterclass accepts only video lessons, video kind hidden)
- [x] T005 `apps/api/courses/paths.py` (public paths R2) and `apps/api/courses/public.py` (`CoursePage.objects.public()`, public chapters/lessons, localise via `translation_key` with fallback). Tests first in `courses/tests/test_public_rule.py` (draft, unpublished, ancestor unpublished, zero lessons, draft chapter, en/hi fallback)
- [x] T006 `apps/api/courses/reading_time.py`, `toc.py`, `totals.py` (R4, R8) + `courses/signals.py` (publish/unpublish/move/delete → recompute course totals in every locale with `update_fields`; new snippets → 002 `cms` revalidation). Tests first in `courses/tests/test_totals.py` (en 200 wpm / hi 150 wpm, min 1, resource default 5, recompute triggers, no new revision) and `test_revalidate_003.py`
- [x] T007 Data migrations `courses/migrations/0002_permissions.py` (snippet + redirect permissions per [contracts/permissions.md](contracts/permissions.md)) and `0003_courses_index.py` (create the `CoursesIndexPage` under the en home, and its hi translation). Tests first in `courses/tests/test_permissions.py`
- [x] T008 Snippet viewsets and admin UX in `apps/api/courses/wagtail_hooks.py` (Subjects, Tags, Instructors, Learning paths menu; "not public yet" warning panel on a course with no public lessons); exclude course page types from the 002 catch-all resolver in `apps/api/cms/views.py` (test in `cms/tests/test_resolve.py`)
- [x] T009 Shared serializers in `apps/api/courses/serializers.py` (Image reuse from 002, `SubjectRef`, `TagRef`, `InstructorRef`, `CourseCard`, `DocumentRef`, `LessonRef`, `ChapterOut`, `PathCard`) and `courses/documents.py` guarded download view (R13) + URL in `courses/urls.py` mounted at `/api/v1/` in `apps/api/config/urls.py`. Tests first in `courses/tests/test_documents.py` (public reference → 200 attachment; draft-only reference → 404; no `/media/` URL in responses)
- [x] T010 Seed: `apps/api/courses/seed_content.py` + `management/commands/seed_courses.py` (FR-032; idempotent; Hindi via `copy_for_translation`; points the seeded nav "Courses" link at `/courses`). Test `courses/tests/test_seed.py` (twice → same counts)
- [x] T011 `just gen-client`; web lib `apps/web/src/lib/courses.ts` (typed fetchers, tag `cms`, `revalidate: 300`, timeout, build-time soft fail, `resolveRedirect` stub returning null until US6) with Vitest `tests/unit/courses-lib.test.ts`
- [x] T012 [P] Shared web components in `apps/web/src/components/courses/` (`CourseCard`, `CourseGrid`, `FormatBadge`, `LevelBadge`, `Duration`, `InstructorCard`, `ResourceList`, `EmptyState`) + `duration.*`, `course.badges.*` strings in `apps/web/messages/{en,hi}.json`; Vitest per component (`Duration` en/hi formats)

**Checkpoint**: seeded courses exist in both languages, the public rule holds, and the web can fetch typed course data.

## Phase 3: User Story 1 — Author a 3-chapter text course (P1) 🎯 MVP

**Goal**: an Admin authors, translates and publishes a text course; Content Editors go through review.
**Independent test**: spec US1 independent test (API returns 3 chapters, 7 lessons, computed totals, en + hi).

- [x] T013 [US1] Admin field panels and help text for `CoursePage`, `ChapterPage`, `LessonPage` (tabs: Content · Curriculum info · Promotion · SEO), lesson kind choices limited to article/resource, resource-lesson duration field shown only for kind=resource, in `apps/api/courses/models/pages.py`
- [x] T014 [US1] Translation sync tests first in `courses/tests/test_translation_sync.py` (translating a course keeps subject/tags/instructors/related/format/order; translated fields are the T fields of data-model.md); fix model `translatable_fields` until green
- [x] T015 [US1] Course landing API `GET /api/v1/courses/{slug}/` and course paths `GET /api/v1/courses/paths/` in `courses/views.py` per [contracts/courses-api.md](contracts/courses-api.md). Tests first in `courses/tests/test_course_api.py` (shape, chapters/lessons public only, totals, fallback flag, 404 for non-public)
- [x] T016 [US1] Acceptance pytest `courses/tests/test_acceptance_us1.py`: build a 3-chapter × 2-article + 1-resource course as Admin, Editor submit-for-review keeps it non-public, Reviewer publishes, Hindi translation published → API in both locales

**Checkpoint**: the slice acceptance's authoring half is proven at the API level.

## Phase 4: User Story 2 — Course landing and lesson reader (P1)

**Goal**: Visitors read a course landing and page through lessons in both languages.
**Independent test**: spec US2 independent test.

- [x] T017 [US2] Lesson API `GET /api/v1/courses/{slug}/lessons/{lesson}/` (prev/next across chapters, curriculum, toc, resources). Tests first in `courses/tests/test_lesson_api.py` (first/last lesson, chapter boundary, skipped draft lesson, toc ids stable, fallback)
- [x] T018 [US2] Heading ids for TOC in `apps/api/cms/richtext.py` (slugified, de-duplicated, same ids as `toc.py`); test in `cms/tests/test_richtext.py`
- [x] T019 [P] [US2] Landing route `apps/web/src/app/[locale]/courses/[course]/page.tsx` + `components/courses/{CourseHero,OutcomeGrid,CurriculumAccordion,CourseFaq,RelatedCourses,CoursePaths}.tsx`: sections of US2-1 in order (empty sections omitted), `generateStaticParams`, metadata + alternates, Course + FAQPage JSON-LD (R16); `course.*` strings en/hi
- [x] T020 [P] [US2] Reader route `apps/web/src/app/[locale]/courses/[course]/[lesson]/page.tsx` + `components/courses/{ReaderLayout,Toc,PrevNext,CurriculumSidebar}.tsx`, CSS scroll-driven progress bar and reader sizes in `src/styles/tokens.css`, pre-paint font-size inline script, route-local `components/courses/client/{ReaderControls,TocHighlighter}.tsx`, mobile tabs (Notes · Resources · Curriculum) with the inline tab script, `generateMetadata` (title, description, cover as social image, canonical URL, `alternates.languages` en/hi per FR-021), BreadcrumbList JSON-LD; `lesson.*` strings en/hi; Devanagari line-height ≥ 1.75
- [x] T021 [US2] Remove `/courses` from `apps/web/src/config/upcoming-routes.ts`; make sure the `[[...slug]]` catch-all no longer claims `/courses/*`
- [x] T022 [US2] E2E `apps/web/e2e/courses-reader.spec.ts` (seeded course: landing sections, curriculum first chapter open, Next through all lessons and back, TOC jump, font size survives reload, `/hi` lang + Hindi text, fallback notice for an untranslated lesson, JSON-LD present; a `javaScriptEnabled: false` run for US2-8; axe light/dark en/hi)

**Checkpoint**: courses are readable in both languages.

## Phase 5: User Story 3 — Catalog and subject pages (P1)

**Goal**: browse, filter, sort and share catalog views; subject pages.
**Independent test**: spec US3 independent test.

- [x] T023 [US3] `apps/api/courses/catalog.py` (filters, OR within / AND across facets, facet counts by exclusion, sorts, paging, `through_page`, unknown values dropped) + `GET /api/v1/courses/` and `/courses/rows/`. Tests first in `courses/tests/test_catalog.py` (parametrised combinations, counts, sorts stable with ties, page caps, unknown/archived values ignored, hi returns same set as en)
- [x] T024 [US3] Subjects API `GET /api/v1/subjects/`, `/subjects/{slug}/` (archived hidden; intro blocks). Tests first in `courses/tests/test_subjects_api.py`
- [x] T025 [P] [US3] Catalog route `apps/web/src/app/[locale]/courses/page.tsx` + `components/courses/{CatalogRows,FilterForm,ResultsHeader,LoadMore}.tsx` (R6: `<form method="get">`, `applied` drives checked state, rows when unfiltered, grid + count + empty state when filtered, cumulative load more with focus anchor, filtered views `noindex, follow`, first 4 covers eager) and route-local `components/courses/client/CatalogFilters.tsx` (auto-submit with `router.replace`, keeps scroll); `catalog.*` strings en/hi
- [x] T026 [P] [US3] Subject route `apps/web/src/app/[locale]/subjects/[subject]/page.tsx` (intro BlockStream + the same grid/filter components with subject fixed); `subjects.*` strings en/hi
- [x] T027 [US3] E2E `apps/web/e2e/courses-catalog.spec.ts` (rows; filter → URL; URL in a new context → same results; OR/AND; empty state + clear; load more; unknown value ignored; no-JS form submit; subject page en/hi; axe)
- [x] T028 [US3] CI: `.github/workflows/ci.yml` Lighthouse job runs `seed_courses`; matrix adds `/courses`, `/hi/courses` (gated) and the seeded course landing (advisory LCP 2.5 s); `just lighthouse` accepts the same paths

**Checkpoint**: slice acceptance "browsable, filterable" proven; catalog budgets measured by CI.

## Phase 6: User Story 4 — Learning paths (P2)

**Goal**: paths authored as snippets, shown at `/paths` and `/paths/{path}` and on course landings.
**Independent test**: spec US4 independent test.

- [x] T029 [US4] Learning-paths API `GET /api/v1/learning-paths/`, `/learning-paths/{slug}/` (skip non-public courses, `estimated_hours`, live only) and `paths` in the course landing response. Tests first in `courses/tests/test_paths_api.py`
- [x] T030 [P] [US4] Routes `apps/web/src/app/[locale]/paths/page.tsx` and `paths/[path]/page.tsx` + `components/courses/{PathCard,PathStepper}.tsx`; "Start path" → first public course; `paths.*` strings en/hi
- [x] T031 [US4] E2E `apps/web/e2e/courses-paths.spec.ts` (seeded path: `/paths`, stepper order and notes, landing lists the path, `/hi/paths/...`, axe)

## Phase 7: User Story 5 — Teaching and listing blocks (P2)

**Goal**: blocks 17, 18, 19, 21, 22 in lessons and pages; 6 and 7 on pages; all in `/dev/blocks`.
**Independent test**: spec US5 independent test.

- [x] T032 [P] [US5] Code block (17): `apps/api/cms/blocks/code.py` (Pygments tokens R9, `highlight_lines` parsing) + `apps/web/src/blocks/Code.tsx` + copy inline script + code token colours in `tokens.css` (contrast pairs in `tests/unit/tokens-contrast.test.ts`). Tests first: `cms/tests/test_blocks_003.py::code`, Vitest `Code.test.tsx`
- [x] T033 [P] [US5] Math block (18) + inline math rich-text entity: `apps/api/cms/blocks/math.py`, Draftail `math` feature in `apps/api/cms/wagtail_hooks.py`, sanitiser allow-list in `cms/richtext.py`; `apps/web/src/blocks/Math.tsx` (KaTeX MathML server-only, error fallback) and inline math in `components/cms/RichText.tsx`. Tests: pytest shape + sanitiser; Vitest MathML output and invalid-formula fallback
- [x] T034 [P] [US5] Table block (19): `apps/api/cms/blocks/table.py` + `apps/web/src/blocks/Table.tsx` (scroll region, `th scope`, striped). Tests: pytest shape/limits; Vitest roles
- [x] T035 [P] [US5] Tabs block (21): `apps/api/cms/blocks/tabs.py` (2–6, unique titles, simple stream) + `apps/web/src/blocks/Tabs.tsx` + tabs inline script (R10; shared with the reader mobile tabs). Tests: pytest validation; Vitest no-JS markup + jsdom keyboard pattern
- [x] T036 [P] [US5] Downloads block (22): `apps/api/cms/blocks/downloads.py` (drops non-public documents) + `apps/web/src/blocks/Downloads.tsx` (reuses `ResourceList`). Tests: pytest public filtering; Vitest
- [x] T037 [P] [US5] Course carousel (6) and Learning-path showcase (7): `apps/api/cms/blocks/{course_carousel,path_showcase}.py` (resolved in the API, R14; page streams only) + `apps/web/src/blocks/{CourseCarousel,PathShowcase}.tsx` (server-only, scroll-snap). Tests: pytest each source + empty result + not allowed in lesson stream; Vitest
- [x] T038 [US5] Register the new blocks in the page / lesson / tabs / columns streams (`apps/api/cms/blocks/__init__.py`, FR-026), `makemigrations cms courses`, `just gen-client`; registry entries in `apps/web/src/blocks/registry.ts`; gallery fixtures in `apps/web/src/blocks/fixtures.ts`; `blocks.*` strings en/hi
- [x] T039 [US5] Extend `apps/web/e2e/cms-blocks.spec.ts` (new blocks in every variant/theme, axe, keyboard on tabs and copy); seed a course carousel on the home composition only if the CI home budget stays ≤ 153,600 B (otherwise leave it unseeded and record the number in validation.md)

## Phase 8: User Story 6 — Redirects (P3)

**Goal**: renamed or moved items keep their old URLs working.
**Independent test**: spec US6 independent test.

- [x] T040 [US6] `apps/api/courses/redirects.py` (R11: page slug change/move incl. descendants, snippet slug change, chain flattening, shadow removal) wired in `courses/signals.py`; `GET /api/v1/redirects/resolve/`. Tests first in `courses/tests/test_redirects.py` (course rename → lesson URLs, lesson move between chapters keeps URL, A→B→C one hop, new live item removes stale redirect, CMS standard page rename, Admin-only redirect editing)
- [x] T041 [US6] Web: implement `resolveRedirect` in `apps/web/src/lib/courses.ts` and call it on API 404 in the course, lesson, subject, path routes and the `[[...slug]]` catch-all (`permanentRedirect` with the locale prefix)
- [x] T042 [US6] E2E `apps/web/e2e/courses-redirects.spec.ts` (rename via management helper → old URL 308 to new in en and hi)

## Phase 9: Polish & cross-cutting

- [x] T043 E2E `apps/web/e2e/courses-author.spec.ts` — slice acceptance (SC-001, SC-006): Admin creates a 3-chapter text course in the Wagtail UI, Hindi via test command, publishes; visible in `/courses` within 10 s, findable by its subject and format facets, readable lesson by lesson in en and hi; unpublish → gone within 10 s
- [x] T044 [P] `/ui-review` on `/courses`, a course landing, a lesson (en/hi, light/dark, mobile/desktop) and `/dev/blocks`; fix findings
- [x] T045 [P] Docs: `docs/03-domain-model.md` (courses as built), `docs/06-cms-blocks.md` (status: blocks 6, 7, 17–19, 21, 22 built), `docs/02-course-structure.md` (lesson URL without chapter, public rule, search deferred to 010), `docs/04-roles-permissions.md` (course snippets, redirects; Instructor deferred), `CLAUDE.md` "Courses (slice 003)" section (`@/lib/courses`, public rule, route-local client components, seed command), ADR `docs/adr/0008-course-urls-and-redirects.md`
- [ ] T046 Run [quickstart.md](quickstart.md) (time § 2 for SC-002); record `specs/003-course-catalog/validation.md` (SC-001…SC-008, CI budgets for home and catalog); set slice 003 ✅ in `docs/08-slice-roadmap.md` (done by `/slice-wrapup`)

---

## Dependencies & order
- **Setup → Foundational (T004–T012) → US1 (MVP) → US2 → US3.** US2 needs US1's course API (T015). US3 needs Foundational + `CourseCard` (T012); it can run in parallel with US2 after T015.
- **US4** needs Foundational and the course landing (T019) for "paths containing this course".
- **US5** needs Foundational only; T037 needs T023's card serialisation (reuse `CourseCard`). Lessons can use rich text/callout before US5 lands.
- **US6** needs the routes of US2–US4 for the web side (T041).
- **T043** (slice acceptance E2E) needs US1–US3.
- **Parallel:** T019 ∥ T020; T025 ∥ T026; T032–T037 all parallel (one block each); backend and web halves of a block can be split against [contracts/blocks.md](contracts/blocks.md).
- **Budget gates:** T028 must be green before US5 blocks reach the home page (T039).

## Parallel example (US5)
```
T032 Code · T033 Math · T034 Table · T035 Tabs · T036 Downloads · T037 Carousel + Showcase   → then T038 → T039
```

## Implementation strategy
1. **MVP** = Setup + Foundational + US1 + US2 + US3 (all P1): the slice acceptance is met (author → browse/filter → read, en/hi).
2. Then US4 (paths) and US5 (blocks), each demoable on its own; then US6 (redirects); then polish and wrap-up.
3. After each story: `just verify --fast` (and `just verify` when it has E2E), commit `feat: … (003 USx)`.

## Notes
- Deferred by design: video lessons, masterclass page, trailer (004); progress, resume, Continue learning, Save, "Most watched" (005); likes/comments (006); share bar, OG images, sitemap (008); donate card (009); search and similarity-based related courses (010); Instructor-role course editing (later slice).
- Seeded course content is honest sample teaching content (no fabricated reviews or numbers).

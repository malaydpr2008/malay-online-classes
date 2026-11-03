# Implementation Plan: Course Structure & Catalog (Slice 003)

**Branch**: `003-course-catalog` | **Date**: 2026-11-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-course-catalog/spec.md`

## Summary

A new `courses` Django app makes courses first-class Wagtail content on top of the slice-002 CMS:
- **Content model:** `CoursesIndexPage → CoursePage → ChapterPage → LessonPage` pages (formats series / masterclass /
  text; lesson kinds article and resource now, video in 004), translatable snippets Subject, Tag, Instructor and a
  draftable `LearningPath`. Course facts (lesson count, total minutes, last updated) are denormalised on publish;
  a single `public()` queryset decides what Visitors can see.
- **API:** typed DRF endpoints for the catalog (facets with counts, sorts, paging), catalog rows, course landing,
  lesson reader (with prev/next and TOC), subjects, learning paths, redirect lookup and guarded document downloads.
- **Web:** `/courses` (rows or filtered grid, form-based filters that work without JS), `/courses/[course]`,
  `/courses/[course]/[lesson]` (reader with sticky TOC, CSS scroll progress, font size), `/subjects/[subject]`,
  `/paths`, `/paths/[path]`. All reads are cached under the existing `cms` tag, so publishing refreshes everything
  within 10 s.
- **Blocks:** Code (Pygments tokens from the API), Math (KaTeX → MathML on the server), Table, Tabs, Downloads,
  Course carousel, Learning-path showcase. All server components; interactivity via inline scripts (002 R16).
- **Redirects:** Wagtail's Redirect model filled by our own path-aware handlers on slug change or move; the web asks
  for a redirect only after a 404.
- **Seed & CI:** `seed_courses`; Lighthouse adds the catalog (gated) and a course landing (advisory).

Decisions: [research.md](research.md) R1–R18. Clarifications: search waits for slice 010; Instructor-role users
get no course editing yet.

## Technical Context

**Language/Version**: unchanged (Python 3.13 / Django 5.2 / Wagtail 8.1; TypeScript 5 / Next.js 16.4).

**Primary Dependencies (new)**:
- **API:** `wagtail.contrib.redirects` (already in Wagtail), `pygments` (code tokens). No new services.
- **Web:** `katex` (server-only import in the Math block; MathML output, no CSS/fonts shipped).

**Storage**:
- **New tables:** `courses_*` (4 page types, 4 snippets, orderables: CourseInstructor, CourseResource, RelatedCourse,
  LessonResource, PathItem), `wagtailredirects_redirect`.
- **Indexes:** CoursePage (`format`), (`level`), (`content_language`), (`subject_id`), (`featured`, `sort_priority`),
  (`total_minutes`); lesson slug uniqueness per course enforced in `clean()`.
- **Media:** documents in the existing `media` volume; Caddy refuses `/media/documents/*` (served only via the API).

**Testing**:
- **pytest** (`apps/api/courses/tests/`, `apps/api/cms/tests/` for blocks):
  - models: hierarchy rules, slug guard, lesson slug unique per course, outcomes 4–8, reading time en/hi, totals
    recompute on publish/unpublish/move/delete, public rule;
  - API: catalog filters × facets × sorts × paging × unknown values; rows; landing; lesson prev/next across chapters;
    locale fallback; subjects; paths (skip non-public, hours); redirect resolve; document guard;
  - permissions and redirects (contracts/permissions.md);
  - one JSON-shape test per new block (+ Pygments token output, highlight parsing, carousel resolution);
  - signals → coalesced `cms` revalidation for the new snippets; `seed_courses` idempotency.
- **Vitest:** each new block (variants, a11y roles), `Duration` formatting en/hi, catalog query ↔ form state mapping,
  TOC rendering, Math error fallback, the copy and tabs inline scripts (jsdom).
- **Playwright** (CI stack, seeded): `courses-author.spec.ts` (admin creates a 3-chapter course, translates,
  publishes → catalog within 10 s), `courses-catalog.spec.ts` (filters, URL round trip, no-JS form, empty state,
  load more, subject page), `courses-reader.spec.ts` (landing sections, prev/next through all lessons, TOC, font
  size persistence, Hindi `lang`, JSON-LD), `courses-paths.spec.ts`, `courses-redirects.spec.ts`; axe on every new
  route (light/dark, en/hi) and on `/dev/blocks`; keyboard checks for tabs and copy.
- **Lighthouse:** `/courses`, `/hi/courses` gated; `/courses/{seeded}` advisory; home unchanged.

**Target Platform / Project Type**: unchanged (monorepo web app + API).

**Performance Goals**:
- **Catalog:** LCP ≤ 2.0 s (real throttling), CLS ≤ 0.1, Lighthouse ≥ 90 (perf, a11y, best practices), `CatalogFilters`
  ≤ 3 KB gz.
- **Landing / lesson:** target LCP ≤ 2.5 s, CLS ≤ 0.1 (advisory in CI, FR-031); reader client code ≤ 3 KB gz.
- **Home:** first-load JS ≤ 153,600 B unchanged (carousel is a server component).
- **API:** catalog p95 < 150 ms warm on the dev host with 50 seeded courses; landing/lesson < 100 ms.
- **Freshness:** publish → visible ≤ 10 s (002 mechanism).

**Constraints**:
- **No client components in blocks** (002 R16) and no new shell client code (home headroom is tens of bytes).
- **Builds without an API** (002 R8): `generateStaticParams` returns `[]`, pages render on first request.
- **Facets are English-source fields** (R3/R5): structure is synchronised, so Hindi results match English.

**Scale/Scope**:
- **Data:** 4 page types, 4 snippets, 5 orderables; 7 blocks.
- **API:** 10 public endpoints (catalog, rows, course, lesson, course paths, subjects ×2, learning paths ×2,
  redirect resolve) + document download.
- **Web:** 6 routes, ~20 components, 3 route-local client components, ~120 i18n keys per language.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| # | Principle | How this slice complies | Status |
|---|---|---|---|
| I | API-first, one backend | Every page reads through documented `/api/v1/` endpoints and the generated client. The public rule, facet counts, totals, reading time, prev/next, carousel resolution, redirect lookup and document guard are backend rules; the web only renders | ✅ |
| II | Vertical slices | Spec → plan → tasks; US1–US6 each demoable in the dev stack (seed/author → read → browse → paths → blocks → redirects) | ✅ |
| III | Test-first | pytest first for course structure, public rule, totals, catalog filtering/facets, permissions, redirects and the document guard (domain logic); each story has an acceptance test (pytest + Playwright, table below) | ✅ |
| IV | Bilingual, structured | Courses, chapters, lessons, subjects, tags, instructors, paths are translatable (wagtail-localize) with synchronised structure; lesson bodies use only the block subset; each new backend block has one React component; all new strings in en + hi; Hindi typography rules (line-height 1.75) | ✅ |
| V | Premium, accessible, fast | Server-rendered blocks and pages, ISR for landing/lesson/paths, cached data for catalog; catalog Lighthouse gates in CI; tokens only (code token colours contrast-tested); WCAG 2.2 AA with axe on every route; reduced motion respected | ✅ |
| VI | Secure & private | Authoring only under the 002 staff 2FA policy and role permissions (Instructors excluded for now); drafts never reach the API; documents served only for public content, never from `/media/`; instructor ↔ user link never exposed; Wagtail logs all page/snippet actions | ✅ |
| VII | Self-hosted ops | No new services or containers; documents in the existing media volume | ✅ |
| VIII | Simplicity | Wagtail pages/snippets/redirects/ReferenceIndex instead of custom models and admin; one `cms` cache tag; form-based filters instead of a client search UI; CSS scroll-driven progress bar; MathML instead of KaTeX CSS/fonts | ✅ |
| IX | Automate repetition | `/new-cms-block` for the 7 blocks, `/new-api-resource` for each resource; `just seed-courses`; Lighthouse matrix extended; `scripts/slice-brief.sh` reused | ✅ |

**Gate result:** PASS. Re-check after design: PASS, with one justified deviation from V ("public pages use SSG/ISR": the catalog renders per request over cached data). Complexity Tracking lists the three justified items.

## Project Structure

### Documentation (this feature)

```text
specs/003-course-catalog/
├── plan.md · research.md · data-model.md · quickstart.md · tasks.md · validation.md (at wrap-up)
├── contracts/
│   ├── courses-api.md      # /api/v1/courses, subjects, learning-paths, redirects, documents
│   ├── blocks.md           # blocks 6, 7, 17, 18, 19, 21, 22
│   ├── web-routes.md       # new routes, rendering mode, client JS budget, components, i18n namespaces
│   └── permissions.md      # roles → page/snippet permissions, redirects, document rule, tests
└── checklists/requirements.md
```

### Source Code (changes)

```text
apps/api/
├── courses/                                   # new app
│   ├── models/{pages,taxonomy,paths_snippet}.py   # CoursesIndex/Course/Chapter/Lesson; Subject/Tag/Instructor; LearningPath
│   ├── paths.py                               # public paths for course/lesson/subject/path (R2)
│   ├── public.py                              # CoursePage.objects.public(), lesson/chapter public filters (R4)
│   ├── totals.py · reading_time.py · toc.py   # denormalised facts (R4), TOC extraction (R8)
│   ├── catalog.py                             # filters, facet counts, sorts, paging (R5)
│   ├── serializers.py · views.py · urls.py    # contracts/courses-api.md
│   ├── documents.py                           # guarded download view (R13)
│   ├── redirects.py · signals.py              # redirects (R11), totals + cms revalidation (R15)
│   ├── wagtail_hooks.py                       # snippet viewsets, admin warnings (non-public course), lesson kind limits
│   ├── management/commands/seed_courses.py · seed_content.py
│   ├── migrations/0001_initial · 0002_permissions (data) · 0003_courses_index (data)
│   └── tests/
├── cms/blocks/{code,math,table,tabs,downloads,course_carousel,path_showcase}.py  # + registered in streams
├── cms/richtext.py                            # inline math entity allowed; heading ids for TOC
├── cms/views.py                               # catch-all resolver ignores course page types
├── config/settings/base.py                    # courses app, wagtail.contrib.redirects, WAGTAILDOCS_* limits
└── config/urls.py                             # /api/v1/ courses, subjects, learning-paths, redirects, documents
apps/web/src/
├── app/[locale]/courses/{page.tsx,[course]/page.tsx,[course]/[lesson]/page.tsx}
├── app/[locale]/subjects/[subject]/page.tsx · app/[locale]/paths/{page.tsx,[path]/page.tsx}
├── components/courses/*                       # contracts/web-routes.md
├── components/courses/client/{CatalogFilters,ReaderControls,TocHighlighter}.tsx   # route-local
├── blocks/{Code,Math,Table,Tabs,Downloads,CourseCarousel,PathShowcase}.tsx + scripts (copy, tabs)
├── lib/courses.ts                             # typed fetchers, resolveRedirect
├── config/upcoming-routes.ts                  # /courses removed
├── styles/tokens.css                          # code token colours, reader sizes, progress bar
└── messages/{en,hi}.json                      # catalog.*, course.*, lesson.*, subjects.*, paths.*, duration.*, blocks.*
infra/docker/                                  # Caddy refuses /media/documents/*; CI stack runs seed_courses
.github/workflows/ci.yml                       # Lighthouse: seed_courses, /courses + /hi/courses (+ advisory landing)
justfile                                       # seed-courses
docs/                                          # 03 (CMS section), 06 (status), 08 (🟨/✅), CLAUDE.md "Courses (slice 003)"
```

**Structure decision**: course content lives in its own `courses` app (domain split of `docs/03-domain-model.md`);
blocks stay in `cms/blocks/` because the block library and its schema generator are shared by every stream.

## Interfaces at a glance

- `GET /api/v1/courses/?subject=maths&format=text&sort=newest&page=2&locale=hi` → `{count, page, next_page, results, facets, applied}`.
- `GET /api/v1/courses/rows/?locale=hi` → `{featured, paths, subjects}`.
- `GET /api/v1/courses/{slug}/` → landing; `GET /api/v1/courses/{slug}/lessons/{lesson}/` → reader with `prev/next`, `toc`, `curriculum`.
- `GET /api/v1/courses/paths/` → slugs for `generateStaticParams`.
- `GET /api/v1/subjects/`, `/subjects/{slug}/`; `GET /api/v1/learning-paths/`, `/learning-paths/{slug}/`.
- `GET /api/v1/redirects/resolve/?path=` → `{to, permanent}` | 404.
- `GET /api/v1/documents/{id}/{filename}` → file | 404.

## en/hi strings

New namespaces and keys are listed in [contracts/web-routes.md](contracts/web-routes.md) and
[contracts/blocks.md](contracts/blocks.md) (~120 keys per language). Rules: facet values (formats, levels,
content languages, duration buckets) are UI strings, not content; durations and counts use next-intl number
formatting (Latin digits in both locales, matching slice 001/002); Hindi copy is written natively, not
transliterated; `just i18n-check` must pass.

## Tests that prove each acceptance criterion

| Criterion | Test |
|---|---|
| Slice acceptance / SC-001: admin creates a 3-chapter text course; browsable, filterable, readable en/hi | `e2e/courses-author.spec.ts` (Wagtail UI: create course + 3 chapters + lessons, translate via seed helper, publish → `/courses` and `/hi/courses` within 10 s, filter by its subject/format, read every lesson in both languages) |
| US1 authoring rules (hierarchy, required fields, lesson subset, totals, review, translation sync, drafts hidden) | pytest `test_models.py`, `test_totals.py`, `test_permissions.py`, `test_public_rule.py`, `test_translation_sync.py` |
| US2 landing + reader (sections, curriculum, prev/next, TOC, progress, font size, Hindi, fallback, JSON-LD, no-JS) | pytest `test_course_api.py`, `test_lesson_api.py`; `e2e/courses-reader.spec.ts` (incl. `javaScriptEnabled: false` project); Vitest `Toc`, `PrevNext` |
| US3 catalog + subject pages (facets, OR/AND, counts, URL round trip, paging, empty, unknown values, no-JS) / SC-003 | pytest `test_catalog.py` (parametrised combinations); `e2e/courses-catalog.spec.ts` |
| US3-8 / SC-004 catalog budgets | CI `lighthouse` job on `/courses`, `/hi/courses`; home budget job unchanged |
| US4 learning paths | pytest `test_paths_api.py`; `e2e/courses-paths.spec.ts` |
| US5 blocks / SC-005 | pytest `cms/tests/test_blocks_003.py`; Vitest per block; `e2e/cms-blocks.spec.ts` (axe + keyboard on tabs/copy) extended |
| US6 redirects / SC-007 | pytest `test_redirects.py`; `e2e/courses-redirects.spec.ts` (old URL → 308, en + hi) |
| SC-006 freshness | `e2e/courses-author.spec.ts` publish/unpublish deadline 10 s; pytest signal → revalidation task |
| SC-008 nothing private leaks | pytest `test_public_rule.py` (every endpoint × draft/unpublished/empty/archived) and `test_documents.py` |
| SC-002 authoring time | quickstart § 2 walk-through, timed, recorded in validation.md |

## Performance plan

- **Catalog:** server-rendered HTML; LCP is the first row's first card cover (eager, `fetchpriority="high"`,
  explicit dimensions); other covers lazy. Data is cached (tag `cms`), so the dynamic render is fast. Only
  `CatalogFilters` ships JS (route-local). Fonts and shell unchanged.
- **Landing:** ISR; hero cover is the LCP element; curriculum is `<details>` (no JS); JSON-LD inline.
- **Reader:** ISR; progress bar is CSS scroll-driven; font size applied pre-paint (no CLS); TOC highlight and size
  toggle are the only client code on the route.
- **Home:** the course carousel is a server component with scroll-snap; no new client chunks; CI budget is the
  authority (002 R12 lists fallback savings).
- **Math:** MathML only (no KaTeX CSS/fonts); `katex` is imported only by the server Math block.
- **API:** facet counts = 5 grouped queries on indexed columns; `select_related`/`prefetch_related` for cards;
  localisation in one query per model via `translation_key`.

## Risks

| Risk | Mitigation |
|---|---|
| Home JS budget (tens of bytes headroom) with a carousel on home | Carousel is server-only; client components live only in course routes; CI budget gate |
| `katex` server import pulled into a client bundle | Math block is a server component; ESLint `no-restricted-imports` for `katex` outside `blocks/Math.tsx`; bundle check in CI |
| wagtail-localize with synchronised FKs and orderables | R3 decision tested in `test_translation_sync.py`; seed uses `copy_for_translation` |
| Editors publishing children before parents (or forgetting a chapter) | Public rule is derived (R4); the admin shows a "not public yet: no published lessons" warning on the course |
| Redirect computation misses a descendant path on course rename | Handler enumerates public descendants before the change; test covers course rename → lesson URLs |
| Catalog dynamic rendering vs. "public pages use SSG/ISR" (constitution V) | Justified in Complexity Tracking; data is ISR-cached with the `cms` tag; Lighthouse gates prove the budget; Cloudflare caching of `/courses` comes in 014 |
| E2E through the Wagtail editor is brittle | Reuse the 002 approach (stable field names, footer Publish); the Hindi translation is created by a test-only management command (`copy_for_translation`), not through the localize editor UI |

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own redirect handlers on top of Wagtail's Redirect model (R11) | Public paths differ from Wagtail `url_path`s (lessons skip chapters, Hindi prefix, snippet pages) | `WAGTAILREDIRECTS_AUTO_CREATE` produces redirects for paths that never existed publicly and none for subjects/paths |
| Catalog and subject pages render per request over ISR-cached data (R6), not SSG/ISR pages (constitution V) | Filters, sort and page live in the URL query (FR-019) and must work without JS (US3-9); Next renders any route that reads `searchParams` per request. Every API read is cached under the `cms` tag, so a render is cheap, and the CI Lighthouse gates on `/courses` prove the LCP budget | A static catalog with client-side filtering ships the whole catalog as JSON and fails without JS; a static page per filter combination is unbounded. Edge caching of `/courses` (Cloudflare) comes in slice 014 |
| Pygments tokens in the API for Code (R9) | Server-side highlighting with a typed shape for web and RN, no client JS | Highlighted HTML strings need a second sanitiser and `dangerouslySetInnerHTML`; Shiki adds a heavy server dependency per language |

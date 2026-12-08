# Implementation Plan: No lost content (Slice 018d)

**Branch**: `018d-no-lost-content` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018d-no-lost-content/spec.md`

## Summary

Replace the "the English row is the item" assumption with one two-way rule (research R1): a shared module picks each
item's **lead version** (English when public, else the one that exists) and the **shown version** for a reader (their
language, else the lead, marked `fallback` with its `language`). The five public read modules (`cms.paths`,
`courses.public`, `qa.public`, `search.documents`, `sharing.sitemap`) are rebuilt on it, so engagement, progress,
bookmarks, cards and metrics follow. Addresses come from lead ancestors (R3); mixed course trees merge (R4); totals
count the union (R5); address clashes are refused at save (R6). A guard registry fails CI when a public read drops a
language (R9). Preview gains a builder per page type and the web renders each with the route's own view component
(R10).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2, Wagtail 8.1, wagtail-localize); TypeScript (Next.js 16, App Router).

**Primary Dependencies**: existing only (DRF, drf-spectacular, `wagtail_headless_preview`, next-intl).

**Storage**: PostgreSQL; no schema change, no migration. Totals recomputed once by `setup_site`.

**Testing**: pytest (lead/serve rule, addresses and resolution walk, mixed-tree merge, totals, clash validation,
preview builders per type and error codes, the guard and its URL-enumeration check); Vitest (notice/badge use
`language`; preview route chooses the view by `kind`; guard tests for islands still pass); Playwright
(`e2e/no-lost-content.spec.ts`: Hindi-only page, course + lesson, Question in both locales; mixed course;
`e2e/admin-preview.spec.ts`: preview of each page type).

**Target Platform**: home server (production VM), dev VM; CI on GitHub-hosted runners.

**Project Type**: web application (`apps/api`, `apps/web`, `packages/api-client`).

**Performance Goals**: SC-004: catalog, rows, course, lesson, Answers, Question, CMS page API timings within 10% of
`main` (`just language-load`); home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1 unchanged. SC-005: lesson preview < 3 s.

**Constraints**: public rules unchanged apart from language (FR-019); no new data about people (FR-020); public pages
stay ISR; previews `no-store`, `noindex`; no client component added to shared routes.

**Scale/Scope**: 14 page types to preview (7 new; a masterclass is a course format), ~20 schemas gain `language`, 5 read modules rebuilt, ~25 public
endpoints registered with the guard, 8 view components extracted from routes, 6 strings (en/hi).

## Constitution Check

*GATE: passed before Phase 0; re-checked after Phase 1.*

| Principle | How this slice complies |
|---|---|
| I. API-First, One Backend | Lead/shown rules, addresses, clashes, totals all in Django; the web only reads `fallback` + `language`. OpenAPI regenerated (`language` fields, `PreviewPayload`); the client is generated. |
| II. Vertical Slices via Spec Kit | Spec → clarify (3 owner answers) → plan → tasks; four stories, each demoable on the dev stack. |
| III. Test-First Where It Matters | The rule module, addresses and totals get pytest first; the guard (R9) is written before the read modules are rebuilt and fails on `main` for Hindi-only items (proves the bug). Every story has an E2E or API acceptance test. |
| IV. Content Is Bilingual and Structured | The slice exists for this principle. New strings in en and hi (`just i18n-check`); no block changes. |
| V. Premium, Accessible, Fast | Notice and badge are existing server markup with `lang` set for assistive tech; budgets measured (R11); preview views are server components on a dynamic route. |
| VI. Secure and Private by Default | Preview stays token-gated (signed, short-lived), `no-store`, `noindex`, write-free; the 409 body carries no detail; engagement privacy unchanged (`names.short_name`). |
| VII. Self-Hosted, Reproducible Operations | No new service; `setup_site` recomputes totals (idempotent). |
| VIII. Simplicity and Boring Technology | No new table or dependency; one small module replaces five copies of a rule; `Exists` anti-join already proven by the blog. |
| IX. Automate Repetition | `seed_courses --hindi-only`, `just language-load`, and the guard registry that makes the next public read prove its fallback. |

**Post-design re-check:** no violations. Complexity Tracking: one entry (the mixed-tree merge, R4).

## en/hi strings

See [contracts/web.md § Strings](contracts/web.md): `cms.onlyIn.{en,hi}`, `cms.languageBadge.{en,hi}`,
`cms.preview.unavailableTitle`, `cms.preview.unavailableBody`; `cms.fallbackNotice` and `blog.badge` removed (one
badge key for every kind). Admin clash message is
English (staff screens).

## API endpoints

See [contracts/api.md](contracts/api.md): `language` beside every `fallback`; more rows (one-language items) in every
public read; `GET /api/v1/cms/preview/` returns `PreviewPayload` (by `kind`) with 404 `preview_expired` / 409
`preview_unavailable`. No new endpoint.

## Tests that prove each acceptance criterion

| Acceptance | Test |
|---|---|
| Hindi-only page reachable at `/x` and `/hi/x` with notice (US1-1) | `cms/tests/test_paths_two_way.py`: resolution walk finds Hindi-only page, English-only page, Hindi page under a parent with a different Hindi slug; `GET cms/pages/?path=` en/hi → `language`, `fallback`, `translations`. E2E `no-lost-content.spec.ts`. |
| Hindi-only course, lessons, progress (US1-2, 3) | `courses/tests/test_two_way.py`: catalog/rows/subject/path include it once with `language: hi`; a Hindi-only subject and learning path are listed and their pages answer in both locales; `/hi/courses` still lists English courses while the Hindi courses section is a draft; course + lesson + masterclass 200 in both locales; progress report on its lesson accepted. E2E: open, play facade, badge in catalog. |
| Later English version keeps engagement (US1-4) | same file: like + bookmark + progress on Hindi-only, then publish English translation → address unchanged, counts/progress same; renamed English slug → redirect. |
| hreflang/canonical (US1-5) | `sharing/tests/test_sitemap.py` (locales `["hi"]`); Vitest `seo.test.ts` (fallback canonical to `/hi/...`). |
| Mixed course (US1-6, Q1) | `courses/tests/test_mixed_tree.py`: merge order with anchors (start, middle, end, Hindi-only chapter); totals count union on every version; prev/next across a Hindi-only lesson. E2E: badge in `algebra-basics` curriculum. |
| Hindi-only Question (US2-1..3) | `qa/tests/test_two_way.py`: list/detail/similar/highlights block include it; video unplayable → hidden both ways; likes and comments accepted. `search/tests/test_two_way.py`: found from en and hi query, once. E2E. |
| Address clash refused (FR-004, Q2) | `core/tests/test_addresses.py`: course, lesson, Question, standard page, article clashes refused with message; same item's other version allowed; read-time English wins. |
| Preview of every type (US3-1..3, 6; SC-002) | `cms/tests/test_preview_all_types.py`: parametrised over **every concrete `Page` subclass** (enumerated, so a new type fails until it has a builder): 200 with right `kind`, draft title, no likes/comments/progress; unsaved page; draft parents; chapter → `course` with draft chapter in place. Vitest `cms-preview.test.tsx`: `kind` → view. E2E `admin-preview.spec.ts`: lesson, course, Question, article panels. |
| Expired vs unavailable (US3-4, 5) | same pytest file: old token → 404 `preview_expired`; builder exception → 409 `preview_unavailable` + log record; E2E checks both messages. |
| Guard (US4-1..3, SC-001, SC-003) | `core/tests/test_no_lost_content.py`: every registry case × en/hi × {en-only, hi-only, mixed}; URL-enumeration check vs `NOT_CONTENT`. Demonstrated once (validation.md) by reverting `public_questions` locally. |
| Unchanged public rules (FR-019, FR-020) | existing `courses/`, `qa/`, `blog/`, `engagement/` suites stay green; new cases for Hindi-only draft section, left-playlist Hindi-only lesson, unplayable Hindi-only Question. |
| Speed (SC-004, SC-005) | `just language-load` before/after; preview timing in E2E; query-count asserts (`django_assert_max_num_queries`) on catalog, course, lesson. |
| Budgets | CI Lighthouse + JS budget (`full-ci`). |

## Performance budgets

- **Home JS**: no new client component on shared routes; notice and badge are server markup; `lucide` `Languages`
  icon is already used by `FallbackNotice`. View extraction moves code, it does not add imports to the home route.
- **LCP/CLS**: public pages stay ISR; one-language pages render the same layout. Preview is dynamic but not budgeted.
- **API**: `lead()` adds one anti-join per list (blog: 5,000 articles in a few ms); mixed-tree merge in Python over one
  course's rows; resolution walk one query per segment on ISR revalidation. Measured by `just language-load`.

## Project Structure

### Documentation (this feature)

```text
specs/018d-no-lost-content/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/api.md · contracts/web.md
├── checklists/requirements.md
└── tasks.md (next step) · validation.md (at wrap-up)
```

### Source Code (repository root)

```text
apps/api/
├── core/
│   ├── languages.py               # new: lead(), serve(), shown language (R1)
│   ├── addresses.py               # new: address(), resolve walk helpers, clash() (R3, R6)
│   ├── public_reads.py            # new: guard registry (R9)
│   └── tests/test_languages.py, test_addresses.py, test_no_lost_content.py, conftest fixtures (one-language items)
├── cms/
│   ├── paths.py                   # find_live_page → walk; canonical_path → address; localized → serve
│   ├── api.py                     # language in page payload; translations from existing versions
│   ├── models.py                  # BasePage.clean clash
│   ├── views.py                   # PreviewView dispatch (R10), 409 preview_unavailable
│   ├── serializers.py             # PreviewPayload, language fields
│   └── tests/test_paths_two_way.py, test_preview_all_types.py
├── courses/
│   ├── public.py                  # public_courses/lessons/chapters, public_subjects/paths on lead(); mixed-tree merge (R4)
│   ├── api.py                     # builders split: by slug (public) / from object (preview); language fields
│   ├── totals.py, signals.py      # union totals on every version (R5)
│   ├── redirects.py               # lead change records a redirect
│   ├── models.py                  # CoursePageBase.clean clash
│   ├── management/commands/seed_courses.py   # --hindi-only (dev/CI)
│   └── tests/test_two_way.py, test_mixed_tree.py
├── qa/ public.py, api/views (language), models.py (clash), tests/test_two_way.py
├── blog/ models.py (new ArticlePage.clean: clash across both blogs), api.py (preview builder)
├── search/ documents.py (all live versions, lead first), tests/test_two_way.py
├── sharing/ sitemap.py (lead rows, locales), cards (lead version)
├── engagement/targets.py, learning/ (lead via public functions; tests only)
└── cms/site_setup.py              # totals recompute
apps/web/src/
├── components/courses/views/{CatalogView,CourseView,LessonView,MasterclassView}.tsx   # from routes
├── components/qa/views/{AnswersView,QuestionView}.tsx
├── components/blog/views/ArticleView.tsx
├── components/courses/FallbackNotice.tsx, CourseCard.tsx, Badges.tsx   # language from API
├── app/[locale]/(site)/cms-preview/page.tsx                            # dispatch by kind, two messages
├── app/[locale]/(site)/{courses,masterclass,answers,blog}/…/page.tsx   # use the views
├── lib/cms.ts (getPreview result union), lib/seo.ts (canonical by language)
├── messages/en.json, hi.json
apps/web/e2e/no-lost-content.spec.ts, admin-preview.spec.ts
apps/web/tests/unit/cms-preview.test.tsx, seo.test.ts
packages/api-client/ (generated)
justfile (language-load), scripts/language-load.py
docs/05-information-architecture.md § Languages (generalised), docs/02-course-structure.md (mixed trees),
docs/adr/0017-two-way-language-fallback.md, CLAUDE.md (018d section)
```

**Structure Decision**: the existing web application layout; the rule lives in `core` (used by `cms`, `courses`,
`qa`, `search`, `sharing`), each app keeps its own public module as the only public read of its kind.

## Delivery order (stories)

1. **US4 guard first (red)**: registry, one-language fixtures, URL enumeration; it fails on `main` behaviour for
   Hindi-only items. Commit as a failing-expected (xfail per case) baseline that each later story flips.
2. **US1 pages and courses** (P1): `core.languages`, `core.addresses`, `cms.paths`, `courses.public`/`api`/totals,
   search, sitemap, cards, web notice/badge/canonical, clash validation, E2E.
3. **US2 Questions** (P1): `qa.public` on the rule, Answers views, E2E. Guard fully green, xfails removed.
4. **US3 preview** (P1): builders per type, `PreviewPayload`, web view extraction, preview route, E2E.
Then `just language-load`, docs (05 § Languages, 02, ADR-0017), CLAUDE.md, `/slice-wrapup`.

## Risks

- **Breadth**: many callers. Mitigated by keeping public function names and making the guard the definition of done.
- **wagtail-localize sync**: syncing the English course to Hindi must not move or delete a Hindi-only lesson.
  Localize updates only pages that are translations of an English source, so it should not; a test syncs the English
  course after a Hindi-only lesson exists and checks the lesson and its position survive.
- **Article slug clash (found on re-check)**: two different articles may already share a slug across the two blogs
  (no check today); the new `ArticlePage.clean` refuses it from now on, and a one-off check in validation lists any
  existing pair on production (`sudo hc-apps manage` read-only query) for the owner.
- **View extraction regressions**: moving route bodies into views risks small layout changes; ui-shots for course,
  lesson, Question, article before/after (`just ui-shots courses qa blog`).
- **Island guard tests** (engagement, qa client, sharing) may need `/cms-preview` handled; preview never imports the
  islands, so guards should not need new allow-list entries; if they do, each is explained.
- **Hindi courses section a draft in production?** If the Hindi `CoursesIndexPage` or `AnswersIndexPage` is a draft,
  Hindi-only items under it stay hidden (R2). `setup_site` already publishes both sections; checked on deploy via
  `sudo hc-apps status` and noted in validation.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Mixed-tree merge with anchors (R4) | Owner answer Q1: a Hindi-only lesson in a bilingual course must show in its place for English readers | Appending extra lessons at the chapter's end loses the editor's order; a shared order field needs a migration and editor work |

# Tasks: No lost content (Slice 018d)

**Input**: Design documents from `specs/018d-no-lost-content/` (spec, plan, research R1–R11, data-model,
contracts/api.md, contracts/web.md, quickstart)
**Tests**: required (constitution III: every story has an acceptance test; the language rule is domain logic, tests
first). The guard (US4) is built red in Phase 2 and each story turns its cases green.

**Order:** Setup → Foundational (rule module, addresses, one-language fixtures, guard skeleton with `xfail` cases) →
US1 (pages, courses) → US2 (Questions) → US3 (preview) → US4 (guard complete, no `xfail`, URL enumeration) → Polish.
Commit after each story: `feat: … (018d USx)`; `just verify --fast` per story (`MYPY_CACHE_DIR=/tmp/mypy-cache` in the
dev VM), `just verify` after US1, US2 and US3 (each has E2E). Run `just dev-restart` after any branch switch.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Create `specs/018d-no-lost-content/validation.md` (format of `specs/018c-workspace-comfort/validation.md`) with sections CI, Budgets, Timings (SC-004 before/after), Guard demonstration (SC-003), Preview per type (SC-002), Production checks
- [X] T002 Record baseline timings on `main` before any code change: add `scripts/language-load.py` (API timings, median of 20 warm requests: `courses/` page 1, `courses/rows/`, `courses/algebra-basics/`, one lesson, `questions/` page 1, one Question, `cms/pages/?path=/about`, `seo/sitemap/?section=courses` and `lessons`, en and hi) and recipe `language-load` in `justfile` (beside `blog-load`, `_require-up`); run it on the CI-stack seed and write the numbers into validation.md § Timings
- [X] T003 Set the slice status to 🟦 in `docs/08-slice-roadmap.md` (table row 018d) when implementation starts

## Phase 2: Foundational (blocks every story)

- [X] T004 Fixtures in `apps/api/core/tests/conftest.py` (importable by every app's tests via `pytest_plugins` or a shared `core/tests/factories_language.py`): `english_only_page`, `hindi_only_page` (published under the Hindi home, Latin slug), `hindi_page_under_renamed_parent` (Hindi parent slug differs from English), `hindi_only_course` (Hindi courses section, 1 chapter, 2 lessons: one text, one self-hosted video with a stream path), `mixed_course` (English+Hindi course; a Hindi-only lesson in the middle of chapter 1 and a Hindi-only chapter at the end), `english_only_course`, `hindi_only_question` (Hindi Answers section, playable video), `english_only_question`, `hindi_only_article`, `english_only_article`, `hindi_only_subject` and `hindi_only_learning_path` (created in the Hindi locale with no English record; the path holds `hindi_only_course`), `english_unpublished_course` (bilingual course whose English version is unpublished, Hindi live)
- [X] T005 [P] Tests first for the rule in `apps/api/core/tests/test_languages.py`: `lead()` keeps one row per `translation_key`, English when it is a public candidate, otherwise the Hindi row, annotated `shown_language`; `serve(pages, language)` returns (version, fallback) both ways (en reader of Hindi lead → Hindi, `fallback=True`; hi reader of English lead with live Hindi → Hindi, `False`; Hindi version a draft → lead, `True`; English version unpublished while the Hindi is live → the Hindi row is the lead and an English reader gets it with `fallback=True`); query count constant in the number of rows (`django_assert_max_num_queries`)
- [X] T006 Implement `apps/api/core/languages.py`: `lead(queryset)` (Exists anti-join on `translation_key` against English candidates of the same queryset, pattern of `blog.public.listed`), `serve(pages, language)` (generalises `courses.public.localized_pages`, no early return for English), `own_tree_live(queryset, root_model)` helper for "every own-language ancestor below the site root is live" (research R2)
- [X] T007 [P] Tests first for addresses in `apps/api/core/tests/test_addresses.py`: `address(page)` for English page, Hindi translation (English address), Hindi-only page, Hindi-only page under a Hindi parent whose slug differs from the English parent's; `resolve(path)` walk returns the item for each, English preferred on a tie, None under an unpublished own-language ancestor; `clash(page)` finds a different item at the same address (standard page siblings, course across both sections and `/courses` vs `/masterclass`, lesson within the course union, Question across Answers sections, article across both blogs) and ignores the same item's other version
- [X] T008 Implement `apps/api/core/addresses.py`: `address(page)`, `resolve(path)` (one query per segment: live children of any version of the current item with that slug, English first), `clash(page) -> Page | None`, and `CLASH_MESSAGE = "Another page already uses this address: “{title}” ({language}). Choose a different slug."` (data-model § Validation)
- [X] T009 Guard skeleton `apps/api/core/public_reads.py`: `Case(name, kind, read: Callable[[str], set[UUID]])` registry with no cases yet, and `apps/api/core/tests/test_no_lost_content.py` parametrised over cases × (en, hi) × the fixtures of T004 for the case's kind: assert both one-language items are returned, once, with the expected `shown_language`/`fallback` where the read exposes them. Register the first cases (`cms_page_by_path`, `catalog`, `course_detail`, `lesson_detail`, `questions_list`, `question_detail`) marked `xfail(strict=True, reason="018d USx")` so the suite stays green and each story must remove its marks

**Checkpoint**: `pytest core` green (rule and address tests pass; guard cases xfail as expected).

---

## Phase 3: User Story 1 · A Hindi-only page or course is public in both languages (Priority: P1) 🎯 MVP

**Goal**: Hindi-only (and English-only) CMS pages, courses, masterclasses, chapters and lessons have one address,
show in both languages with the notice, and appear once in every list, search, sitemap, card, engagement and progress
read (research R1–R8).
**Independent test**: quickstart § 1 steps 1–5 for the page and the course.

### Tests (write first)
- [X] T010 [P] [US1] `apps/api/cms/tests/test_paths_two_way.py`: `GET /api/v1/cms/pages/?path=/hindi-sample&locale=en` → 200, `language: "hi"`, `fallback: true`, `translations` lists hi only; `locale=hi` → `fallback: false`; English-only page in hi → `language: "en"`, `fallback: true`; page under a draft Hindi parent → 404 both; existing CMS path tests unchanged
- [X] T011 [P] [US1] `apps/api/courses/tests/test_two_way.py`: Hindi-only course in `courses/` (en: once, `language: "hi"`, `fallback: true`; hi: `fallback: false`), `courses/rows/`, subject detail, learning path detail; course, lesson and masterclass endpoints 200 in both locales; Hindi-only course under a draft Hindi courses section → hidden, while `courses/?locale=hi` (and the `/hi/courses` section payload) still lists every English course with `fallback: true`; `english_unpublished_course` served at its address in en with `language: "hi"`, `fallback: true`; video lesson with unplayable video or left playlist → hidden both ways (FR-019); progress report, like and bookmark on its lesson accepted (`learning`, `engagement` endpoints); a share of the Hindi-only course and of its lesson is recorded (`sharing.events.record` returns a `ShareEvent`, `content_path` gives the item's address) in both locales; later English translation published → same address, like count and progress unchanged; English slug renamed → redirect recorded (`courses/redirects`)
- [X] T012 [P] [US1] `apps/api/courses/tests/test_mixed_tree.py`: merge order with anchors (Hindi-only lesson first, middle, last; Hindi-only chapter last), en reader sees the Hindi-only lesson in place with `language: "hi"`; previous/next across it; `lesson_count`/`total_minutes` count the union and are equal on both versions; running wagtail-localize's sync of the English course (as the translation editor does) leaves the Hindi-only lesson and its position intact (plan § Risks)
- [X] T013 [P] [US1] `apps/api/core/tests/test_clash_forms.py`: admin create/edit forms of `StandardPage`, `CoursePage`, `LessonPage`, `ArticlePage` refuse a clashing slug with `CLASH_MESSAGE`; the same item's other-language version with the same slug is allowed
- [X] T014 [P] [US1] `apps/api/search/tests/test_two_way.py` (course, lesson, page kinds): a Hindi-only course is found from an en and a hi query, once, `language: "hi"` in en; `apps/api/sharing/tests/test_sitemap_two_way.py`: Hindi-only course/lesson/page entries with `locales: ["hi"]`, English-only with `["en"]`, bilingual `["en","hi"]`; preview card of a Hindi-only course is drawn from the Hindi version

### Implementation (API)
- [X] T015 [US1] Rebuild `apps/api/cms/paths.py` on `core`: `find_live_page` → `core.addresses.resolve`; `canonical_path` → `core.addresses.address`; `localized` → `core.languages.serve`; `source_page` kept for callers that need the English page only, each caller reviewed (grep `source_page`) and switched to the lead where it decides visibility or address
- [X] T016 [US1] `apps/api/cms/api.py` + `cms/serializers.py`: `language` field on `CmsPage` (contracts/api.md § 1); `translations_of` lists only existing live versions; `cms/views.py` page view serves the lead and `fallback`
- [X] T017 [US1] Rebuild `apps/api/courses/public.py`: `courses_index` kept for the section page; `public_courses()` = `lead()` over live courses under a live courses section of their own language with `lesson_count > 0`; `public_course(slug)` searches those rows (English first); `public_chapters`/`public_lessons` return the merged union with anchors (research R4) as lead rows with `shown_language`; `public_lessons_by_key` on lead rows; `localized_pages`/`localized_page` delegate to `core.languages.serve`
- [X] T018 [US1] `apps/api/courses/api.py` + `courses/serializers.py`: `language` on `CourseCard`, `CourseDetail`, `ChapterRef`, lesson refs, `LessonDetail`, `LessonCourse`, `Masterclass`, `PathCard`, `LearningPathDetail`, `Subject`/`SubjectDetail`, `LearningCourse`; split `lesson_payload`/`course_payload`/`masterclass_payload` into a by-slug wrapper and a from-object builder (`build_*`) that US3 reuses; lesson lookup by slug over the merged union
- [X] T019 [US1] `apps/api/courses/totals.py` + `courses/signals.py`: recompute over the union (research R5) for any version's change; `apps/api/courses/management/commands/recompute_totals.py` (idempotent) called from `cms/site_setup.py` (`setup_site`)
- [X] T020 [US1] `apps/api/courses/redirects.py`: record a redirect when the lead changes address (English version published for a once-Hindi-only item with a different slug), not only on English renames
- [X] T021 [US1] Clash validation in `apps/api/core/slugs.py` `SlugFromTitleMixin` (every page form: `slug_is_free` steers the automatic slug away from a clash, `clean` adds `clash_message`), turned off on `ArticlePageForm`, which already checks both blogs (`blog.paths.slug_taken`); a `page_published` handler in `apps/api/core/signals.py` re-checks and logs `logger.error` (page id, type) without raising, for workflow and scheduled publishes (research R6)
- [X] T022 [US1] `apps/api/search/documents.py`: versions from every live version, lead first (replace "English source + `_translations`"); `public_keys` on lead rows; `search/signals.py` reindexes the item when any version changes; `search/results.py` rows carry `language`
- [X] T023 [US1] `apps/api/sharing/sitemap.py`: `pages_section`, `courses_section`, `lessons_section` from lead rows with the item's existing languages (blog pattern, FR-010); `sharing/cards.py` draws from the lead version when the reader's version is missing
- [X] T024 [US1] Review and switch the remaining English-only reads found by `grep -rn "DEFAULT_LANGUAGE\|source_page" apps/api --include=*.py` (cms blocks `course_listing`, `instructor_spotlight`, `testimonials`, `common`; `learning/bookmarks.py`, `learning/tasks.py`, `engagement/tasks.py`, `workspace` metrics, `courses/documents.py`, `courses/wagtail_hooks.py`): each either reads through the public functions or is noted in research R1 as deliberately English (site setup, seeds, "Hindi to update")
- [X] T025 [US1] Subjects and learning paths two-way in `apps/api/courses/public.py`: `public_subjects()` and `public_paths()` on `core.languages.lead()` (snippet candidates: `is_archived=False` / `live=True`, any locale); `localized_snippets`/`localized_snippet` two-way (no early return for English, research R1); subject and learning path detail lookups by slug over lead rows (English first); `courses/api.py` `subject_payload`, `path_cards`, `learning_path_payload` and the catalog subject filter use them, with `language`; tests in `apps/api/courses/tests/test_two_way.py` (Hindi-only subject and path listed once in en with `language: "hi"`, their detail endpoints 200 in both locales, catalog filter by the Hindi-only subject returns its courses)
- [X] T026 [US1] `apps/api/courses/management/commands/seed_courses.py`: `--hindi-only [N]` (dev/CI only, `core.seeding.refuse_in_production`; N optional, default 0, adds N generated Hindi-only courses `hi-vol-NNN` with 3 lessons each and N/2 Hindi-only lessons spread over existing bilingual courses, for timing at volume, research R11): Hindi-only page `/hindi-sample`, English-only page `/english-sample`, Hindi-only subject `kala` with the Hindi-only course `hindi-sample-course` and the mixed course `mixed-sample` (its Hindi version has `hindi-only-lesson`; changed from `algebra-basics`, whose counts other E2E tests check) (quickstart § 1); the CI stack's seed step runs it
- [X] T027 [US1] Register guard cases for US1 kinds in `apps/api/core/public_reads.py` (cms page by path, catalog, rows, subjects list, subject detail, learning paths list, learning path detail, course detail, lesson detail, masterclass, search courses/lessons/pages, sitemap pages/courses/lessons, card, engagement target resolve for course/lesson, progress lesson facts, bookmarks list, course listing block) and remove the US1 `xfail` marks
- [X] T028 [US1] `just gen-client` (contracts/api.md § 1)

### Implementation (web)
- [X] T029 [P] [US1] Strings in `apps/web/messages/en.json` and `hi.json`: `cms.onlyIn.en`, `cms.onlyIn.hi`, `cms.languageBadge.en`, `cms.languageBadge.hi` (texts: contracts/web.md § Strings); remove `cms.fallbackNotice` and `blog.badge` and switch every use to the new keys (`components/blog/ArticleCard.tsx`, `ArticleHeader.tsx`, the blog article route; one badge wording for every kind); `just i18n-check`
- [X] T030 [US1] `apps/web/src/components/courses/FallbackNotice.tsx` takes `language: "en" | "hi"` (required) and renders `cms.onlyIn.{language}`, `lang` on the notice; `components/cms/CmsPageView.tsx` uses it; content wrapper gets `lang={page.language}` when `fallback`
- [X] T031 [US1] `apps/web/src/components/courses/CourseCard.tsx` (`lang={course.language}`), `components/courses/Badges.tsx` (badge from `language`, never assumed English), lesson list and prev/next in the course and lesson routes, learning path and subject rows, `components/search/client/*` result line (badge), My Learning rows
- [X] T032 [US1] `apps/web/src/lib/seo.ts` + each route's `generateMetadata` (`[[...slug]]`, `courses/[course]`, `courses/[course]/[lesson]`, `masterclass/[course]`): canonical = the shown version's address (`/hi/...` for Hindi content), hreflang only for existing languages; Vitest `apps/web/tests/unit/seo.test.ts` cases for Hindi-only and English-only
- [X] T033 [US1] E2E `apps/web/e2e/no-lost-content.spec.ts` (imports `test`/`expect` from `e2e/helpers/test.ts`): `/hindi-sample` and `/hi/hindi-sample` (notice in en only, `lang="hi"` on content), `/hi/english-sample` (notice), catalog card badge for `hindi-sample-course`, course and a lesson in both locales, `mixed-sample` curriculum shows the Hindi-only lesson with the badge in place
- [X] T034 [US1] `just verify` (E2E included); commit `feat: Hindi-only pages and courses are public in both languages (018d US1)`

**Checkpoint**: quickstart § 1 for pages and courses passes on the dev stack.

---

## Phase 4: User Story 2 · A Hindi-only Question is public in both languages (Priority: P1)

**Goal**: Questions follow the same rule (Answers list, detail, similar, highlights block, search, sitemap, likes,
comments).
**Independent test**: quickstart § 1 for `hindi-sample-question`.

### Tests (write first)
- [X] T035 [P] [US2] `apps/api/qa/tests/test_two_way.py`: `questions/` (en: once with `language: "hi"`, `fallback: true`; hi: `false`), filters and paging count it once; `questions/{slug}/` 200 both; `questions/similar/` and block #8 (Q&A highlights) include it; unplayable video → hidden both; Hindi Answers section a draft → the Hindi-only Question hidden, while `questions/?locale=hi` still lists English Questions with `fallback: true`; like and comment accepted (`engagement` endpoints, `names.short_name` only); a share of the Question is recorded (`sharing.events.record`); Questions clash refused in the form (`QaPageBase`)
- [X] T036 [P] [US2] Extend `apps/api/search/tests/test_two_way.py` and `sharing/tests/test_sitemap_two_way.py` with the question kind

### Implementation
- [X] T037 [US2] Rebuild `apps/api/qa/public.py` on `core`: `answers_index` kept for the section page; `public_questions()` = `lead()` over live Questions under a live Answers section of their own language with `PLAYABLE_VIDEO`; `public_question(slug)` English first; `english_source`/`is_public`/`question_path` use the lead (address = lead slug)
- [X] T038 [US2] `apps/api/qa/selectors.py`, `qa/serializers.py`, `qa/views.py`: `language` on `QuestionCard`, `QuestionDetail`, `LessonQuestion`; serve both ways via `core.languages.serve`; split the detail builder into by-slug and from-object (US3 reuses it); `QaPageBase.clean` clash check (`apps/api/qa/models.py`)
- [X] T039 [US2] `apps/api/qa/signals.py`, `qa/tasks.py`, `engagement/targets.py` (question kind): resolve through the lead; `cms/blocks/qa_highlights.py` through `public_questions()`
- [X] T040 [US2] `apps/api/qa/management/commands/seed_qa.py`: `--hindi-only` adds `hindi-sample-question` (playable video from `seed-videos`) and an English-only Question; CI stack seed runs it
- [X] T041 [US2] Register guard cases (questions list, detail, similar, highlights block, search question, sitemap questions, engagement target question) in `core/public_reads.py`; remove US2 `xfail` marks
- [X] T042 [US2] `just gen-client`; web: Answers list card badge and Question page notice/`lang`/canonical in `apps/web/src/app/[locale]/(site)/answers/page.tsx`, `answers/[question]/page.tsx` and their components (`language` from the API)
- [X] T043 [US2] E2E in `apps/web/e2e/no-lost-content.spec.ts`: `/answers` badge, `/answers/hindi-sample-question` notice in en, no notice in hi, search finds it from the dialog in en
- [X] T044 [US2] `just verify`; commit `feat: Hindi-only Questions are public in both languages (018d US2)`

**Checkpoint**: quickstart § 1 for the Question passes; guard has no `xfail` left for US1/US2 kinds.

---

## Phase 5: User Story 3 · Editors preview every page type (Priority: P1)

**Goal**: the admin preview draws every page type with its real layout; "expired" only for old/bad tokens, a
distinct "couldn't be shown" for anything else (research R10, contracts/api.md § 3).
**Independent test**: quickstart § 2.

### Tests (write first)
- [X] T045 [P] [US3] `apps/api/cms/tests/test_preview_all_types.py`: enumerate every concrete `Page` subclass registered with Wagtail (`wagtail.models.get_page_models()`, excluding the root `Page`): for each, create a draft through the factory map (a missing factory fails the test naming the type), create a `PagePreview` token as the admin preview does, `GET /api/v1/cms/preview/?content_type=&token=` → 200, `Cache-Control: no-store`, expected `kind`, draft title in the payload, no like count, comments closed, no progress; unsaved new lesson and new Question (no pk) → 200; draft lesson whose chapter and course are drafts → 200; chapter draft → `kind: "course"` with the chapter's draft title in the curriculum (Clarifications Q3); expired/tampered token → 404 `preview_expired`; builder raising → 409 `preview_unavailable` and one `ERROR` log record with page id and type, no detail in the body
- [X] T046 [P] [US3] Vitest `apps/web/tests/unit/cms-preview.test.tsx`: each `kind` renders its view with `preview`; 404 result → expired message (`data-testid="preview-expired"`); any other failure → unavailable message (`data-testid="preview-unavailable"`)

### Implementation (API)
- [X] T047 [US3] `apps/api/cms/preview_builders.py` (new): `BUILDERS: dict[type[Page], Callable[[Page, str], dict]]` mapping `BasePage` → `cms.api.page_payload`, `CoursesIndexPage` → catalog page 1 + `{title, intro}`, `CoursePage` → `build_course` or `build_masterclass` by format, `ChapterPage` → `build_course(parent course, chapter override)`, `LessonPage` → `build_lesson(course, draft placed in the curriculum)`, `AnswersIndexPage` → questions page 1 + `{title, intro}`, `QuestionPage` → `build_question`, `ArticlePage` → blog article builder; builders read only public items around the draft and skip the public checks for the draft and its parents (FR-016); `preview=True` sets `likes: null`, `comments_open: false`, no progress, no edit link
- [X] T048 [US3] `apps/api/cms/views.py` `PreviewView`: token handling unchanged (404 `preview_expired`), then dispatch through `BUILDERS` by MRO; no builder or an exception → `logger.exception` (page id, type) and 409 `preview_unavailable`; wrap in `translation.override(language)` and `previewing()`; `cms/serializers.py` `PreviewPayload` (`oneOf` with discriminator `kind`, contracts/api.md § 3) and `extend_schema` responses 200/404/409
- [X] T049 [US3] `apps/api/blog/api.py` (or `blog/views.py`): split the article detail builder into by-slug and from-object for the preview
- [X] T050 [US3] `just gen-client`

### Implementation (web)
- [X] T051 [US3] Before extracting any view, take baseline screenshots with `just ui-shots courses`, `just ui-shots qa` and `just ui-shots blog` (CI stack, after US1 and US2 are committed, so only the extraction can change them); keep them in `.verify/ui-shots/018d-before/`
- [X] T052 [P] [US3] Extract server view components from the routes, behaviour unchanged for the public route: `apps/web/src/components/courses/views/CatalogView.tsx` (from `courses/page.tsx`), `CourseView.tsx` (from `courses/[course]/page.tsx`), `LessonView.tsx` (from `courses/[course]/[lesson]/page.tsx`), `MasterclassView.tsx` (from `masterclass/[course]/page.tsx`); each takes `(payload, locale, { preview })`; with `preview` it omits like, discussion, progress, bookmark, share and edit islands and keeps the video as the poster facade
- [X] T053 [P] [US3] Same for `apps/web/src/components/qa/views/AnswersView.tsx`, `QuestionView.tsx` (from `answers/page.tsx`, `answers/[question]/page.tsx`) and `apps/web/src/components/blog/views/ArticleView.tsx` (from `blog/[article]/page.tsx`)
- [X] T054 [US3] Routes render the views (`courses`, `masterclass`, `answers`, `blog/[article]` page files); `just ui-shots courses`, `qa`, `blog` again and compare with the baseline from T051: no visual change, noted in validation.md
- [X] T055 [US3] `apps/web/src/lib/cms.ts` `getPreview` returns `{ ok: true, payload } | { ok: false, reason: "expired" | "unavailable" }`; `apps/web/src/app/[locale]/(site)/cms-preview/page.tsx` dispatches by `kind` to the views with `preview`, keeps the banner, `dynamic = "force-dynamic"`, `noindex`; strings `cms.preview.unavailableTitle`, `cms.preview.unavailableBody` in `messages/en.json` and `hi.json` (contracts/web.md)
- [X] T056 [US3] Island guard tests (`engagement`, `qa` client, `sharing-guards`, `blog-guards`, `ui-kit-guard`) pass without new allow-list entries; if one needs an entry, add it with its reason
- [X] T057 [US3] E2E `apps/web/e2e/admin-preview.spec.ts` (host, against the CI stack, staff 2FA helper as `admin-workspace-comfort.spec.ts`): change the draft title of a lesson, a course, a Question and an article, open the preview panel, see the draft title in the type's layout and the banner, no Like button; time the lesson preview (< 3 s, SC-005, noted in validation.md); an expired token URL shows the expired message
- [X] T058 [US3] `just verify`; commit `feat: live preview for every page type (018d US3)`

**Checkpoint**: quickstart § 2 passes; every page type previews.

---

## Phase 6: User Story 4 · No public read can drop a language again (Priority: P2)

**Goal**: the guard covers every public read and fails for a new unregistered one (research R9).
**Independent test**: quickstart § 3.

- [X] T059 [US4] Register the remaining cases in `apps/api/core/public_reads.py`: blog (list, article, feeds, related, sitemap blog, article list block #37) as regression cover, home blocks that list items (course listing, instructor spotlight, testimonials' course links, Q&A highlights), My Learning rows, "Continue learning" payload, workspace public-lesson metric, share recording (`sharing.events.content_path` for every kind: course, lesson, path, Question, article)
- [X] T060 [US4] URL enumeration test in `apps/api/core/tests/test_no_lost_content.py`: walk the URL resolver under `/api/v1/`, collect views whose `GET` allows anonymous users; fail naming the view unless a registry case lists it (`Case.endpoints`) or it is in `NOT_CONTENT` (explained, permanent: session, health, tokens, edit-link, embed ticket…); a third check walks `wagtail.models.get_page_models()` and fails for a concrete page type that has neither one-language fixtures in the registry nor an entry in `ALWAYS_BILINGUAL` (home, institute, gallery, donate, blog index: single pages `setup_site` creates in both languages; reason written beside each, research R9)
- [X] T061 [US4] Remove every remaining `xfail`; demonstrate SC-003 once: revert `qa.public.public_questions()` to English-only locally, run the guard, paste the failure lines into validation.md § Guard demonstration, restore
- [X] T062 [US4] `just verify --fast`; commit `test: guard every public read against lost languages (018d US4)`

---

## Phase 7: Polish & Cross-Cutting

- [X] T063 `just language-load` after (same seed and volume as T002) into validation.md § Timings; fix anything over +10% (SC-004)
- [X] T064 [P] Docs: `docs/05-information-architecture.md` § Languages generalised from articles to every page kind (lead version, address, notice, badge, sitemaps); `docs/02-course-structure.md` mixed course trees and totals; `docs/adr/0017-two-way-language-fallback.md` (decision R1–R4, R6; alternatives)
- [X] T065 [P] `CLAUDE.md`: an "No lost content (slice 018d)" section (rule module `core.languages`, `core.addresses`, guard registry and how to register a read, preview builders, `seed_courses --hindi-only`, `just language-load`); update Courses (003) "Public rule" and CMS (002) "Paths follow the English page tree" lines
- [X] T066 Production read-only check (plan § Risks): `sudo hc-apps status`, and with `sudo hc-apps manage` a read-only shell query listing Hindi-only pages/courses/Questions and pairs of different items sharing an address across the two trees (expected none); record in validation.md § Production checks
- [ ] T067 Run `/slice-wrapup` (converge, verify, validation.md, roadmap ✅, PR with `full-ci`, merge on green CI)

## Dependencies

- Setup → Foundational → US1 → US2 → US3 → US4 → Polish.
- US1 and US2 share `core` (Phase 2) only; US2 could ship without US1's web work. US3 reuses the from-object builders
  split in T018, T038 and T049, so it follows US1 and US2. US4 needs the cases registered by US1 and US2.
- T002 must run on `main` behaviour before T015 changes anything.

## Parallel opportunities

- Phase 2: T005 ∥ T007 (tests), then T006 ∥ T008.
- US1: T010 ∥ T011 ∥ T012 ∥ T013 ∥ T014 (tests); T029 ∥ API tasks.
- US2: T035 ∥ T036.
- US3: T045 ∥ T046; T052 ∥ T053.
- Polish: T064 ∥ T065.

## Implementation strategy

MVP = Phase 2 + US1: it closes the gap the owner named for pages and courses, the main content. US2 completes the
loss fix; US3 gives editors previews (most useful for Hindi-first content); US4 makes the guard exhaustive. Each story
is committed green; one PR for the slice, labelled `full-ci` when it is otherwise ready.

# Tasks: Editor comfort (Slice 018b)

**Input**: Design documents from `specs/018b-editor-comfort/` (spec, plan, research R1–R11, data-model, contracts/)
**Tests**: required (constitution III: every story has an acceptance test; copies and slug rules are domain logic,
tests first).

**Order:** US2 before US1 (both P1; US2 is smallest and unblocks the Owner's Hindi articles, plan § Delivery order),
then US4, US3, US5. Commit after each story: `feat: … (018b USx)`; run `just verify --fast` per story, `just verify`
after stories with E2E (US1, US3).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Record the baseline: run `node scripts/home-js.mjs` against a production build of `main` (CI stack, `just e2e-ci` build) and write the value in a new `specs/018b-editor-comfort/validation.md` (format of `specs/018a-layout-tools/validation.md`) under "Budgets · before"
- [X] T002 Set the slice status to 🟦 in `docs/08-slice-roadmap.md` (table row 018b)

## Phase 2: Foundational

No shared blocking work: each story's helpers live in its own phase (`core/translations.py` US2, `core/transliterate.py` + `core/slugs.py` US4, `cms/blocks/help.py` US3).

---

## Phase 3: User Story 2 · Hindi pages can choose every author, category and tag (Priority: P1) 🎯 MVP

**Goal**: every Author, BlogCategory, Tag, Subject, Instructor, LearningPath, Testimonial exists in both languages, on create and after every deploy (R8).
**Independent test**: create an English author and category, choose them in a new Hindi article; backfill creates exactly one copy per missing item; second run creates 0.

### Tests (write first)
- [X] T003 [P] [US2] Tests in `apps/api/core/tests/test_translations.py`: (a) creating each of the 7 kinds in `en` creates exactly one `hi` row with the same `translation_key` and identical text; (b) creating in `hi` creates the `en` row; (c) editing either row after the copy exists never changes the other (FR-008); (d) `ensure_all_copies()` on items created with the receiver disconnected creates one copy each and returns per-kind counts, a second call returns 0; (g) every copy writes one `wagtail.create` log entry for the copy (with the editing user when made inside an admin save via `log_context`, none from the backfill), and a skipped copy writes none; (e) a copy whose slug is already used by another item in that language ("(slug, locale)" constraint) is skipped and reported, no exception; (f) an `IntegrityError` on `(translation_key, locale)` from a concurrent copy is swallowed inside a savepoint
- [X] T004 [P] [US2] Test in `apps/api/core/tests/test_setup_site.py`: `setup_site` creates missing copies and prints the counts line; extend `apps/api/core/tests/test_seed_demo.py` so `seed_cms`, `seed_courses`, `seed_blog`, `seed_qa` each run twice on an empty database without error and Hindi seeded names (e.g. a Hindi category name from `seed_blog`) are on the `hi` rows

### Implementation
- [X] T005 [US2] Create `apps/api/core/translations.py`: `COPIED_SNIPPETS` (the 7 models, imported lazily), `ensure_copies(instance) -> int` (for each `Locale` other than the instance's without `get_translation_or_none`: `with transaction.atomic(): copy = instance.copy_for_translation(locale); copy.save(); log(copy, "wagtail.create")` (`from wagtail.log_actions import log`, constitution VI); catch `IntegrityError`, log `snippet_copy_skipped` with model label and pk, never the text), `ensure_all_copies() -> dict[str, int]` (plus `skipped`)
- [X] T006 [US2] Call `ensure_copies` from Wagtail's `after_create_snippet` hook in `apps/api/core/wagtail_hooks.py` for the 7 models (research R8: a `post_save` receiver misses a learning path's child rows)
- [X] T007 [US2] Add `apps/api/core/management/commands/ensure_translations.py` (prints `created N copies (author A, category C, tag T, subject S, instructor I, path P, testimonial M), skipped K`) and call `ensure_all_copies()` from `apps/api/core/management/commands/setup_site.py` after `ensure_answers_index()`, printing the same line
- [X] T008 [US2] Update seeds to write Hindi text onto the copy the receiver made instead of creating it: `apps/api/courses/management/commands/seed_courses.py` (subjects, tags, instructors, paths: use `get_translation(self.hi)` then set fields and save), `apps/api/blog/management/commands/seed_blog.py` (categories, authors), `apps/api/institute/content.py` (instructors, line ~403 and `copy_for_translation` at ~364), `apps/api/cms/layout_sample.py`, and any testimonial seeding in `apps/api/cms/seed_content.py`; keep every seed idempotent
- [X] T009 [US2] Run `just test` for the changed apps and `just seed` on a fresh dev database; fix; commit `feat: Hindi copies of snippets on create and deploy (018b US2)`

---

## Phase 4: User Story 1 · Staff reach the admin and a page's editor from the site (Priority: P1)

**Goal**: "Admin workspace" in the avatar menu and the floating "Edit this page" pill for people who may edit the page; nothing for anyone else; no JS added (R1–R4, contracts/api.md, contracts/web.md).
**Independent test**: `e2e/staff-links.spec.ts` (Admin, Writer, Learner, Visitor; en and hi).

### Tests (write first)
- [X] T010 [P] [US1] API tests in `apps/api/accounts/tests/test_session.py`: `user.can_admin` true for Admin, Content Editor, Reviewer, Writer, Super Admin; false for Learner, Student, Front Desk, Instructor; visitors still `{"user": null}`; no other new key
- [X] T011 [P] [US1] API tests in `apps/api/accounts/tests/test_edit_link.py`: 200 `{"edit_url": "/cms-admin/pages/{id}/edit/"}` for an Admin on any page and a Writer on their own article; 404 for a Writer on a course, a Learner, anonymous, an unknown id; `Cache-Control: private, no-store`; throttle scope `edit_link` 60/min
- [X] T012 [P] [US1] API tests: `page_id` present and equal to the served version's id in each payload (`apps/api/cms/tests/test_api.py`, `apps/api/courses/tests/test_api.py` for course/lesson/masterclass/courses index, `apps/api/blog/tests/test_api.py` for blog and article incl. a Hindi fallback, `apps/api/qa/tests/` for Answers and Question, `apps/api/donations/tests/` for Donate)
- [X] T013 [P] [US1] Vitest in `apps/web/tests/unit/enhance-script.test.ts`: with a session `{can_admin: false}` no fetch and no DOM change; with `can_admin: true` the template is cloned once into `#account-menu` before its last child (also when the menu is inserted later), the edit-link is fetched once per `data-edit-page` id, the pill gets `href` and loses `hidden` on 200 and stays hidden on 404; extend the existing API-path-vs-OpenAPI check with `/api/v1/me/pages/{id}/edit-link/`
- [X] T014 [P] [US1] E2E `apps/web/e2e/staff-links.spec.ts` (imports `test`/`expect` from `e2e/helpers/test.ts`): Admin sees the menu item (opens `/cms-admin/`) and the pill on `/courses/algebra-basics` (opens the course editor) and on a Hindi article (opens the Hindi editor); Writer: no pill on a course, pill on own article; Learner and Visitor: on every route of every group in `e2e/helpers/routes.ts` (en), no visible `[data-staff-edit]`, no `[data-staff-link]` in the avatar menu and no `edit-link` request (SC-002); a staff user without admin access (Front Desk) sees neither on a sample of routes; pill does not overlap the WhatsApp button on `/institute` (bounding boxes)

### Implementation
- [X] T015 [US1] Add `can_admin = serializers.BooleanField()` to `SessionUserSerializer` and fill it with `user.has_perm("wagtailadmin.access_admin")` in `SessionView.get` in `apps/api/accounts/views.py`
- [X] T016 [US1] Add `PageEditLinkView` (`GET`, `IsAuthenticated` + manual 404s per contracts/api.md, `ScopedRateThrottle` scope `edit_link`, `@extend_schema(operation_id="me_page_edit_link")`, `Cache-Control: private, no-store`) in `apps/api/accounts/views.py`, route `me/pages/<int:page_id>/edit-link/` in `apps/api/accounts/urls.py`, rate `"edit_link": "60/min"` in `apps/api/config/settings/base.py` `DEFAULT_THROTTLE_RATES`
- [X] T017 [US1] Add `page_id` (the served page's pk) to the payload builders: `apps/api/cms/api.py`, `apps/api/courses/api.py` (`course_payload`, `lesson_payload`, `masterclass_payload`, the courses index payload), `apps/api/blog/api.py` (`blog_payload`, `article_payload`), the Answers/Question payloads in `apps/api/qa/`, the Donate payload in `apps/api/donations/`, and their serializers/`extend_schema` types so OpenAPI shows `page_id: integer` (required)
- [X] T018 [US1] Run `just gen-client`; commit regenerated `packages/api-client` files (never hand-edit)
- [X] T019 [P] [US1] (built as the server-only namespace `staff`, rendered by `StaffLinks`, so no client bundle carries it) Add `common.adminWorkspace` ("Admin workspace" / "एडमिन वर्कस्पेस") and `common.editThisPage` ("Edit this page" / "यह पेज एडिट करें") to `apps/web/messages/en.json` and `apps/web/messages/hi.json`; `just i18n-check`
- [X] T020 [P] [US1] Create server component `apps/web/src/components/shell/EditMark.tsx` rendering `<span hidden data-edit-page={pageId} />` (renders nothing for a missing id)
- [X] T021 [US1] In `apps/web/src/components/shell/SiteShell.tsx` render `<template data-staff-menu>` (an `<a href="/cms-admin/" data-staff-link>` with the AccountMenu item classes the Header already computes) and the hidden pill `<a hidden data-staff-edit suppressHydrationWarning>` (pencil icon not used by any shell client component, label, kit/token classes: fixed bottom-left, above the tab bar below `md`, 44 px min target, focus ring)
- [X] T022 [US1] Add the staff handler to `apps/web/src/components/shell/enhance-script.ts` per contracts/web.md (after `mocSession`; only when `can_admin`; menu clone once; fetch per mark id; observer handles marks and the menu inserted later; hide pill when no mark); document it in the file's header comment
- [X] T023 [US1] Add `<EditMark pageId={…page_id} />` to the routes of research R3: `app/[locale]/(site)/[[...slug]]/page.tsx`, `courses/page.tsx`, `courses/[course]/page.tsx`, `courses/[course]/[lesson]/page.tsx`, `masterclass/[course]/page.tsx`, `answers/page.tsx`, `answers/[question]/page.tsx`, `blog/page.tsx` (first page only), `blog/[article]/page.tsx`, `donate/page.tsx`
- [X] T024 [US1] `just verify` (incl. E2E); measure `node scripts/home-js.mjs` on the CI stack and record "after" in `validation.md` (must equal the baseline ± 0 for client chunks); commit `feat: admin links on the site for staff (018b US1)`

---

## Phase 5: User Story 4 · Slugs fill themselves, Hindi titles included (Priority: P2)

**Goal**: empty or admin-proposed Unicode slugs become `slugify(to_latin(title))` with a free suffix; snippet slugs sync from names (R9).
**Independent test**: sample titles save as drafts without typing a slug; typed slugs untouched.

### Tests (write first)
- [X] T025 [P] [US4] `apps/api/core/tests/test_transliterate.py`: sample list → expected (`"पढ़ने की आदत कैसे बनाएँ"` → `padhne-ki-aadat-kaise-banaen`, `"Python के लिए शुरुआत"` → `python-ke-liye-shuruaat`, `"हिंदी"` → `hindi`, `"भारत"` → `bharat`, `"गणित"` → `ganit`, `"विज्ञान"` → `vigyan`, `"क़लम"` → `qalam`, `"फ़िल्म"` → `film`, `"२०२६ की योजना"` → `2026-ki-yojna` (medial schwa dropped, the common URL spelling), emoji-only → `""`), plus 10 more common words chosen with the Owner's subjects (art, game development, maths)
- [X] T026 [P] [US4] Form tests in `apps/api/core/tests/test_slugs.py`: for a standard page, course, chapter, lesson, article, Question, Author, BlogCategory, Tag, Subject, LearningPath: empty slug + Hindi title → transliterated; slug equal to `slugify(title, allow_unicode=True)` → transliterated; typed ASCII slug kept; typed Devanagari slug different from the proposal → today's message "Use English letters, digits and hyphens only (transliterate Hindi titles)."; taken slug → `-2`; reserved article slug → suffix; editing a published page's title leaves its slug (FR-019)

### Implementation
- [X] T027 [US4] Create `apps/api/core/transliterate.py` `to_latin(text: str) -> str` (tables and schwa rules of research R9; Latin passes through; unknown characters dropped)
- [X] T028 [US4] Create `apps/api/core/slugs.py`: `SlugFromTitleMixin` (`slug_source`, `slug_max_length`, `slug_is_free(slug) -> bool` default: no sibling of `self.parent_page` / of the instance's parent; fills in `__init__` on bound data per R9) and `free_slug(base, is_free)` adding `-2`, `-3`…
- [X] T029 [US4] Apply the mixin: `CmsPageForm` in `apps/api/cms/models.py`, `CoursePageForm` and `LessonPageForm` (lesson: unique within its course) and a `ChapterPage` form in `apps/api/courses/models.py`, `ArticlePageForm` in `apps/api/blog/forms.py` (replace `_fill_slug_from_title`; free = not reserved and not `slug_taken`), `QuestionPageForm` in `apps/api/qa/models.py`, and the slug fill in `apps/api/qa/admin_views.py` (Question creation from a suggestion: use `to_latin`)
- [X] T030 [US4] Snippets: `base_form_class` with the mixin (`slug_source = "name"` or `"title"`; free = no item of the same locale) (the mixin replaces Django's "Enter a valid slug" error on a typed non-ASCII slug with the project's message `ascii_slug_error`, so pages and snippets say the same thing, FR-017) and `TitleFieldPanel("name", targets=["slug"])` (`"title"` for LearningPath) + `FieldPanel("slug")` for Author, BlogCategory (`apps/api/blog/models.py`), Tag, Subject, LearningPath (`apps/api/courses/models.py`)
- [X] T031 [US4] `just verify --fast`; commit `feat: slugs from Hindi titles and snippet names (018b US4)`

---

## Phase 6: User Story 3 · Each block in the picker shows what it is and what it looks like (Priority: P2)

**Goal**: description + real picture for every stream child (R5–R7, contracts/admin.md).
**Independent test**: completeness test passes; E2E sees description and picture in pickers.

### Tests (write first)
- [X] T032 [P] [US3] `apps/api/cms/tests/test_picker_help.py`: walk every StreamField of every page and snippet model (recurse into nested streams: Section columns, Columns, Tabs panels…), collect child names; each has a non-empty `BLOCK_HELP` sentence ≤ 120 chars, `child.get_description()` equals it, `child.is_previewable` is true, and `apps/api/cms/static/cms/block-previews/{name}.jpg` exists; allow-list only `saved_block` (with its reason); and `BLOCK_HELP` has no stale keys
- [X] T033 [P] [US3] E2E `apps/web/e2e/admin-picker-help.spec.ts` (Admin, CI stack): open a standard page editor, press "+", focus "Hero" and "Section": description text visible and the preview iframe shows an `<img>` that loaded (naturalWidth > 0); the same inside a Section column and in an article body; a public page load makes no request to `/static/cms/block-previews/`
- [X] T034 [P] [US3] E2E step (in `admin-picker-help.spec.ts`): create an English author and category, open "New article (Hindi)", both are offered in the choosers (covers US2 in the browser)

### Implementation
- [X] T035 [US3] Create `apps/api/cms/blocks/help.py`: `BLOCK_HELP` with one plain sentence per API block type used in any stream (catalogue #1–#40 incl. lesson and article blocks) and `apply_picker_help(stream_block)` setting each child's `meta.description` and `meta.preview_template = "cms/block_preview.html"`
- [X] T036 [US3] Call `apply_picker_help(self)` in `__init__` of `LibraryStreamBlock` (`apps/api/cms/blocks/streams.py`) and of every other body stream (lesson body, article body, Section column streams `apps/api/cms/blocks/section.py`, Columns `apps/api/cms/blocks/columns.py`, Tabs panels `apps/api/cms/blocks/tabs.py`, course about), confirming no migration is produced (`just makemigrations --check`; `meta` attributes are not deconstructed — if Wagtail deconstructs them, set them after deconstruction in the hook instead)
- [X] T037 [US3] Create `apps/api/cms/templates/cms/block_preview.html` (extends Wagtail's preview base if one exists, else a minimal document): one `<img src="{% static 'cms/block-previews/'|add:block_def.name|add:'.jpg' %}" alt="{{ block_def.get_description }}">` scaled to the frame width, white background
- [X] T038 [US3] In `apps/web/src/app/[locale]/(site)/dev/blocks/page.tsx` wrap the first example of each gallery type in `<div data-shot={type}>` (default theme, no frame chrome)
- [X] T039 [US3] Create `apps/web/e2e/tools/playwright.blockshots.config.ts` and `apps/web/e2e/tools/block-shots.spec.ts` (viewport 1280×900, `deviceScaleFactor: 0.5`, light theme via `localStorage.theme = "light"`, `/en/dev/blocks`, screenshot each `[data-shot]` as JPEG quality 70, height cap 1200 CSS px, to `apps/api/cms/static/cms/block-previews/{type}.jpg`; print count and gallery types without an example); add `block-shots` recipe to `justfile` (same stack start as `ui-shots`)
- [X] T040 [US3] Run `just block-shots` from the host against the VM's CI stack; check every file ≤ 80 KB and that each looks right (open a contact sheet of all files); commit the pictures
- [X] T041 [US3] Update `.claude/skills/new-cms-block/` (SKILL.md steps: add a `BLOCK_HELP` sentence; run `just block-shots` and commit the new picture)
- [X] T042 [US3] `just verify` (incl. E2E); commit `feat: descriptions and pictures in the block picker (018b US3)`

---

## Phase 7: User Story 5 · Every page type says what it is for (Priority: P3)

**Goal**: `page_description` on all 14 page models (R10).
**Independent test**: test fails when one lacks it; "Add child page" shows them.

- [X] T043 [P] [US5] Extend `apps/api/cms/tests/test_picker_help.py`: every model of `wagtail.models.get_page_models()` except `wagtailcore.Page` has a non-empty `page_description` ≤ 120 chars
- [X] T044 [US5] Add `page_description` to HomePage, StandardPage, LegalPage (`apps/api/cms/models.py`), DonatePage (`apps/api/donations/models.py`), InstitutePage, InstituteGalleryPage (`apps/api/institute/models.py`), BlogIndexPage, ArticlePage (`apps/api/blog/models.py`), AnswersIndexPage, QuestionPage (`apps/api/qa/models.py`), CoursesIndexPage, CoursePage, ChapterPage, LessonPage (`apps/api/courses/models.py`); `just makemigrations --check` (no migration expected)
- [X] T045 [US5] `just verify --fast`; commit `feat: page type descriptions (018b US5)`

---

## Phase 8: Polish & cross-cutting

- [X] T046 [P] Docs: mark built in `docs/05-information-architecture.md` (Way in, Everyday comfort 018b items), `docs/06-cms-blocks.md` § Help in the block picker (command, registry file), `docs/03-domain-model.md` § Hindi copies (command name), and add a short "Editor comfort (slice 018b)" section to `CLAUDE.md` (registry `cms/blocks/help.py` + `just block-shots`; `core.translations` invariant and seeds rule; `core.slugs`/`to_latin`; staff links live in the shell script, never in `AccountMenu`)
- [X] T047 [P] (deferred to the owner after deploy, see validation.md) `/ui-review` of the pill and menu item (en/hi, light/dark, phone/desktop, institute page with WhatsApp button)
- [X] T048 Run `/slice-wrapup` (converge, `just verify`, `full-ci` label, validation.md with home JS before/after, Lighthouse, production check after deploy: `sudo hc-apps manage ensure_translations` prints `created 0` once `setup_site` ran)

## Dependencies

- US2 (Phase 3) and US1 (Phase 4) are independent; US2 first by choice. US4 (Phase 5) is independent. US3 (Phase 6) T034 relies on US2 being done; the rest is independent. US5 (Phase 7) shares the test file with US3 (T032 before T043). Polish last.
- Within US1: T015–T017 → T018 (client) → T020–T023 → T024.
- Within US3: T035–T037 → T038–T040 (pictures) → T032 passes.

## Parallel examples

- US2: T003 and T004 together; then T005 → T006 → T007; T008 alongside T007.
- US1: T010, T011, T012, T013, T014 together; T019 and T020 together after T018.
- US4: T025 and T026 together; T027 before T028; T029 and T030 together.
- US3: T032, T033, T034 together; T035 and T038 together.

## Implementation strategy

MVP = US2 (Hindi articles can be finished) then US1 (the Owner's first complaint). Each story is committed and
verified on its own; the slice ships once all five pass `just verify` and CI with `full-ci`.

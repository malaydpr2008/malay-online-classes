# Research: No lost content (Slice 018d)

Inputs: the spec, the dev VM probe of 2026-12-08 (roadmap § 018d), and a read of the current public reads
(`cms.paths`, `courses.public`, `courses.api`, `qa.public`, `search.documents`, `sharing.sitemap`, `blog.public`,
`cms.views.PreviewView`). Format as `specs/000-foundation/research.md`.

## R1 · One rule, one module: the lead version

**Decision**: a small shared module `core/languages.py` holds the two-way rule for every page kind:

- `lead(queryset)` keeps one row per `translation_key` from a queryset of *public candidates in any language*: the
  English row when the item has a public English version, otherwise the other one (an `Exists` anti-join on
  `translation_key`, the pattern `blog.public.listed` already uses at 5,000 articles). Rows are annotated
  `shown_language`.
- `serve(pages, language)` (generalising `courses.public.localized_pages` and `cms.paths.localized`) returns
  `translation_key → (version to show, fallback?)` for **any** lead language: the reader's-language version when it
  is live and public, else the lead version with `fallback=True`. It no longer returns early for English.

`courses.public.public_courses()`, `public_lessons_by_key()`, `public_subjects()`, `public_paths()` (snippets:
`lead()` works on any model with `translation_key` and `locale`; for snippets the candidate rule is `is_archived=False`
or `live=True` instead of the page tree), `qa.public.public_questions()`, `cms.paths` and the search/sitemap readers are
rewritten on top of it; `localized_snippets` becomes two-way like `serve`; their names and call sites stay, so engagement, progress,
bookmarks, cards and workspace metrics (all keyed by `translation_key`) follow without their own change.

**Rationale**: the bug is one assumption ("the English row is the item") repeated in ~50 places; most callers already
go through five public functions. Fixing those five and the localisation helper covers the callers; the guard (R9)
catches the rest. The blog proved the anti-join at volume (018 SC-002).

**Alternatives**: (a) make Hindi-only items "virtual English pages" (create a hidden English copy on publish):
rejected, it invents content and breaks "Hindi to update" (018c) and search; (b) patch each caller: rejected, it is
how the bug spread.

## R2 · Public candidates in their own tree

**Decision**: an item version is a public candidate when it is live and every ancestor **in its own language tree**
below the site root is live (the 017 rule, today English-only, applied per language). Sections: a course candidate
is a child of a live `CoursesIndexPage` of its own language; a Question a child of a live `AnswersIndexPage` of its
own language (and has a playable video); a lesson lives in a live chapter of a candidate course of its own language.
All existing conditions (`PLAYABLE_VIDEO`, `VISIBLE_LESSON`, `lesson_count > 0`) still apply.

**Rationale**: Wagtail needs a parent in the same locale, so a Hindi-only course always has a Hindi courses section;
its being a draft means the editor has not published the Hindi side yet (the blog rule: "an article needs its own
blog live"). Lists in Hindi still show English items through the fallback.

## R3 · Addresses

**Decision**: an item's address is computed from its **lead ancestors**, segment by segment:
`address(page) = address(parent's item) + "/" + slug(lead version of page)`. For courses
`/courses/{slug}` (`/masterclass/{slug}`), lessons `/courses/{course}/{lesson}`, Questions `/answers/{slug}`: the
slug of the item's lead version.

Resolution walks the same way: for `/a/b`, find the item at `/a` (any language, English preferred), then among live
children of *any version* of that item the one with slug `b`, English preferred. `cms.paths.find_live_page` becomes
this walk (one query per segment; pages are ISR so it runs on revalidation only). `public_course(slug)`,
`public_question(slug)` and the lesson lookup in `courses.api.lesson_payload` search `lead(...)` rows by slug.

When a once-Hindi-only item gets an English version, the English lead takes over the address. wagtail-localize copies
the slug, so the address normally stays; if the English slug differs, the existing redirect machinery
(`courses/redirects.py`, ADR-0008) records the old address — the redirect signal is extended to fire when the lead
changes, not only on English renames.

**Rationale**: uses the parent's *address* rather than its Hindi `url_path`, so a Hindi page under a Hindi parent whose
slug differs from the English parent's still lands under the address readers know. Hindi slugs are Latin (018b).

**Alternatives**: Hindi-only addresses under a `/hi`-only tree (no English address): rejected, the spec requires both
addresses (owner rule: the other language stands in).

## R4 · Mixed course trees (owner answer, Clarifications Q1)

**Decision**: a course's chapters and lessons are the **union** of its versions' trees, one entry per
`translation_key`, in the lead tree's order; an entry that exists only in another version's tree is placed right
after the entry that precedes it in *its own* tree (its "anchor"), or first when it has none. `public_chapters` and
`public_lessons` return lead rows in that order, with `shown_language`. Previous/next, the curriculum, "Continue
learning", course progress and the masterclass lesson use the same list.

**Rationale**: keeps the editor's order in each language and needs no new field. Mixed trees are rare (the sync tools
create the same structure in both languages), so the merge runs in Python over at most a few hundred rows per course.

**Alternatives**: a sort-order field shared across languages: rejected (data migration, editor burden).

## R5 · Totals over the union

**Decision**: `courses.totals.recompute` counts the union (R4) once and writes `lesson_count` / `total_minutes` to
**every** version of the course; signals that fire for any version's lesson recompute the item. A one-off
`manage.py recompute_totals` (existing or new) runs in `setup_site` so production values stay right.

## R6 · Address clashes (owner answer, Clarifications Q2)

**Decision**: `core.addresses.clash(page)` returns the clashing item, or None: same address (R3) as a **different**
item (other `translation_key`) among the siblings of any version of the parent; for courses, across all courses
sections and both `/courses` and `/masterclass`; for lessons, within the course union; for Questions, across Answers
sections; articles already have this check across both blogs (`blog.forms.ArticlePageForm`, `blog.paths.slug_taken`,
slice 018), so their form keeps it. The check lives in `core.slugs.SlugFromTitleMixin`, which every page form uses
(it knows a new page's parent and also steers the automatic slug away from a clash); the article form turns the
mixin's copy off. (Corrected during implementation: the 2026-12-08 re-check looked only at `ArticlePage.clean` and
wrongly reported that articles had no check.) At read time English wins (R3; for articles, the original version, as
`article_for` returns today).
Publishing through workflows and schedules re-checks in the publish signal: a clash found there logs an error and the
English item keeps the address (never a 500).

## R7 · Shown language reaches the web

**Decision**: every payload that carries `fallback` also carries `language` (`"en" | "hi"`, the shown version's
language): CMS pages, course card, course, chapter, lesson ref, lesson, masterclass, Question card/detail, path card,
subject. The web uses it for `lang=` on the content, the badge (`हिंदी` / `English`) and the notice. The notice
becomes one string per shown language for every kind: `cms.onlyIn.en` "This page is available only in English." /
`cms.onlyIn.hi` "This page is available only in Hindi." (Hindi: "यह पेज केवल अंग्रेज़ी में उपलब्ध है।" / "यह पेज केवल
हिंदी में उपलब्ध है।"). `FallbackNotice` always takes `language`; `cms.onlyIn` replaces `cms.fallbackNotice`
everywhere (the blog keeps its own `blog.onlyIn` article wording). `CourseCard` stops assuming English (`lang={course.language}` when `fallback`).

## R8 · Search, sitemaps, cards

**Decision**: `search.documents` builds an item's versions from **all** its live versions (the lead first) instead of
"English source + translations"; `public_keys(kind)` uses the lead rows; `results.public_subset` already calls the
public functions. Sitemaps follow the blog (FR-010): one entry per item at the languages it exists in, from
`lead(...)` rows. Preview cards (`sharing.cards`) take the lead version when the reader's version is missing (they read
through the same payloads).

## R9 · The guard

**Decision**: `core/tests/test_no_lost_content.py` with a registry `core/public_reads.py`: a list of named cases, each
`(name, kind, read(language) -> set[translation_key])`, covering every public endpoint and helper (CMS page by path,
catalog, rows, subject, learning path, course detail, lesson, masterclass, Answers list, Question, similar
questions, search for each kind, sitemaps, cards, engagement target resolve, progress lesson facts, bookmarks, home
blocks that list items). A fixture builds one English-only and one Hindi-only item of every kind (and a mixed course);
the test asserts each read returns both items for both languages with the right `shown_language`/`fallback`.

A second test enumerates the public API's URL patterns (views under `/api/v1/` that allow anonymous `GET`) and fails
for a view that is neither covered by a registry case nor listed in `NOT_CONTENT` (an explained allow-list: session,
health, edit-link, tokens…). This is how "a new public read without the fallback" fails (SC-003).

**Out of the one-language fixtures, on purpose:** the home page, the institute page, the gallery, the donate page and
the two blog index pages. Each is a single page that `setup_site` creates in both languages and that the site cannot
run without, so a one-language version does not arise; they are still covered by the CMS page-by-path case through
the shared resolution walk, and they keep their own route tests (017, 009, 018). The registry lists them in
`ALWAYS_BILINGUAL` with this reason, so a new single-page type must be placed there or given fixtures.

## R10 · Preview for every page type

**Decision**: `PreviewView` dispatches on the page's class to a preview builder that reuses the public payload builder
with the draft object:

| Type | Builder | Web view |
|---|---|---|
| `BasePage` kinds | `cms.api.page_payload` (today) | `CmsPageView` |
| `CoursesIndexPage` | `courses.api.catalog_payload` (first page) + the page's own fields | `CatalogView` |
| `CoursePage` (course) | `courses.api.course_payload(draft)` | `CourseView` |
| `CoursePage` (masterclass) | `courses.api.masterclass_payload(draft)` | `MasterclassView` |
| `ChapterPage` | `course_payload(parent course, chapter override=draft)` (Clarifications Q3) | `CourseView` |
| `LessonPage` | `courses.api.lesson_payload(course, draft)` (draft placed in the curriculum) | `LessonView` |
| `AnswersIndexPage` | `qa` list payload (first page) + own fields | `AnswersView` |
| `QuestionPage` | `qa` detail payload (draft) | `QuestionView` |
| `ArticlePage` | `blog.api` article payload (draft) | `ArticleView` |

The builders are split into "find by slug" (public) and "build from object" (shared with preview); preview builds
skip the public checks for the draft itself and its parents (FR-016) but still read only public items around it.

Response: `PreviewPayload` = `{ kind, page | catalog | course | masterclass | lesson | answers | question | article }`
(one key set per kind, OpenAPI `oneOf` with discriminator `kind`). Errors: **404 `preview_expired`** for bad/old
tokens (unchanged); **409 `preview_unavailable`** for a page type without a builder or a builder exception (logged
with `logger.exception`, page id and type only). The web shows `cms.preview.expired*` for 404 and the new
`cms.preview.unavailable*` for anything else.

Web: each public route's body moves into a server view component (`components/{courses,qa,blog}/views/*View.tsx`)
taking `(payload, locale, { preview })`; the route and `/cms-preview` both render it. With `preview`, views omit
`LikeButton`, `DiscussionLoader`, progress UI, `ShareBar`, bookmarks and `EditMark`, and the player is the poster
facade only. The guards that pin which routes may import engagement/qa/sharing islands keep passing because preview
never imports them (views receive the islands as props from the route, or check `preview` before rendering the
dynamic import wrapper — chosen per view during implementation; guard tests are the judge).

**Rationale**: one layout per type, no second renderer to drift (SC-002); token rules and 404 behaviour stay.

**Alternatives**: render previews in Wagtail templates (server HTML in the admin): rejected, a second renderer.

## R11 · Performance

**Decision**: measure before/after with a new `just language-load` (API timings: catalog page 1, rows, course, lesson,
Answers page 1, Question, CMS page by path, sitemap courses/lessons) at `seed_blog --volume` + `seed_qa --questions
500` + `seed_courses --hindi-only N` (N = 200: 200 Hindi-only courses and 100 Hindi-only lessons in bilingual courses), on
both the `main` baseline run (where they are simply invisible) and the branch run, so both measure the same rows. Target SC-004: within 10% of the main-branch numbers.
`lead()` adds one anti-join per list; R3's walk adds one query per path segment on CMS pages (ISR, revalidation only).
No new web dependency; no client component on shared routes; preview views are server components on a dynamic route.

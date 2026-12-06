# Data model: Editor comfort (Slice 018b)

No new tables and no migrations of structure. The slice adds fields to responses, class attributes, static files and
rows of existing tables.

## Session summary (`GET /api/v1/me/session/`, response only)
| Field | Type | Rule |
|---|---|---|
| `user.full_name`, `user.email`, `user.avatar_url` | unchanged | — |
| `user.can_admin` | boolean, **new** | `user.has_perm("wagtailadmin.access_admin")` (R1). Absent when `user` is `null`. |

## Page payloads (response only)
| Payload | New field | Rule |
|---|---|---|
| CMS page (`/api/v1/cms/pages/…`) | `page_id` (int) | the page shown (already has `id`; `page_id` added for one name everywhere) |
| course, masterclass, lesson, article, blog index, Answers index, Question, Donate, courses index | `page_id` (int) | the id of the version actually served (the English page on a Hindi fallback) (R3) |

## Edit link (`GET /api/v1/me/pages/{id}/edit-link/`, response only)
| Field | Type | Rule |
|---|---|---|
| `edit_url` | string | `reverse("wagtailadmin_pages:edit", args=[id])`; only when `access_admin` and `can_edit()` (R4) |

## Translatable snippets (existing tables, rows added)
Kinds: `blog.Author`, `blog.BlogCategory`, `courses.Tag`, `courses.Subject`, `courses.Instructor`,
`courses.LearningPath`, `cms.Testimonial`.

- **Invariant (new):** for every item of these kinds there is one row per content language (`en`, `hi`) sharing its
  `translation_key`. Made on create (signal) and by the backfill (`ensure_all_copies`, run by `setup_site`).
- **Copy rule:** the copy is `copy_for_translation(locale)`: every field copied as it is (text in the source
  language until translated); later edits to either row never touch the other (FR-008).
- **Uniqueness (existing):** `(translation_key, locale)` (TranslatableMixin) and `(slug, locale)` for the kinds with a
  slug. A copy that would break `(slug, locale)` (another item already uses that slug in that language) is skipped and
  reported, never forced.
- **Deletion:** unchanged (each row deleted on its own; `PROTECT` from articles still applies).

## Slugs (existing fields, new filling rule)
| Model | Source | Free when |
|---|---|---|
| `StandardPage`, `LegalPage`, other `BasePage` types, `ChapterPage`, `CoursePage` | `title` | no sibling has it |
| `LessonPage` | `title` | no lesson of the same course has it (lesson URLs skip the chapter) |
| `ArticlePage` | `title` | not reserved, not taken by another article (`slug_taken`) |
| `QuestionPage` | `title` | no sibling has it |
| `Author`, `BlogCategory`, `Tag`, `Subject`, `LearningPath` | `name` (Author, BlogCategory, Tag, Subject); `title` (LearningPath) | no item of the same locale has it |

Filling applies only when the submitted slug is empty or the admin's own Unicode proposal (R9); the result is
`slugify(to_latin(source))` plus `-2`, `-3`… when needed. A typed slug is kept.

## Block help (code and static files)
- `cms/blocks/help.py` `BLOCK_HELP`: API block type → one sentence (English).
- `apps/api/cms/static/cms/block-previews/{type}.jpg`: one picture per block type (R6).
- Each stream child: `meta.description`, `meta.preview_template = "cms/block_preview.html"` (set at stream init, R5).

## Page type descriptions (class attributes)
`page_description` on: HomePage, StandardPage, LegalPage, DonatePage, InstitutePage, InstituteGalleryPage,
BlogIndexPage, ArticlePage, AnswersIndexPage, QuestionPage, CoursesIndexPage, CoursePage, ChapterPage, LessonPage.

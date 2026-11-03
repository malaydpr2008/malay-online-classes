# Data Model: Course Structure & Catalog (Slice 003)

New Django app `courses` (research R1). `T` = translatable (wagtail-localize, `TranslatableMixin`);
`S` = synchronised across translations (same value in every locale, research R3). Every model also has
the Wagtail/Django timestamps; pages carry Wagtail's revisions, logs and locks.

## Page tree
```
HomePage (cms, en root)
 └─ CoursesIndexPage        slug "courses"; max_count 1 per locale; subpage_types [CoursePage]
     └─ CoursePage          subpage_types [ChapterPage]
         └─ ChapterPage     subpage_types [LessonPage]
             └─ LessonPage  subpage_types []
```

### CoursesIndexPage (page)
| Field | Type | Notes |
|---|---|---|
| title, seo fields | Wagtail | catalog `<title>`/description (T) |
| intro | StreamField (page blocks) | optional block intro above the catalog rows (T) |

### CoursePage (page)
| Field | Type | Notes |
|---|---|---|
| title, slug | Wagtail | T / slug S, ASCII, not reserved (FR-012) |
| subtitle | Char 160 | T |
| format | choice `series` · `masterclass` · `text` | S |
| subject | FK Subject (PROTECT) | S, required |
| tags | ParentalManyToMany Tag | S |
| level | choice `beginner` · `intermediate` · `advanced` · `all` | S |
| content_language | choice `en` · `hi` · `bilingual` | S |
| cover | FK wagtailimages.Image + `cover_alt` Char 200 | image S, alt T; required (R17) |
| short_description | Char 160 | T, required |
| about | StreamField (lesson subset + Heading) | T |
| outcomes | StreamField of `outcome` (Char 160), 4–8 | T; `clean()` enforces 4–8 |
| prerequisites, audience | StreamField of Char 200, 0–8 each | T |
| instructors | orderable `CourseInstructor` (FK Instructor) | S |
| faq | StreamField of `{question, answer(rich text)}` | T |
| resources | orderable `CourseResource` (FK Document, optional label T) | S |
| related_courses | orderable `RelatedCourse` (FK CoursePage) | S, max 6 |
| featured | bool | S |
| sort_priority | int (default 100; lower first) | S |
| lesson_count, total_minutes | int, computed | per locale (R4); not editable |
| content_updated_at | datetime, computed | max `last_published_at` of course + public lessons |

Validation: `clean()` — outcomes 4–8; cover alt required; `short_description` ≤ 160.
Public rule (R4, FR-010): `live` and all ancestors live and `lesson_count > 0`.

### ChapterPage (page)
| Field | Type | Notes |
|---|---|---|
| title, slug | Wagtail | T / S; slug becomes the `#anchor` on the landing page |
| summary | Text 300, optional | T |
| is_preview_free | bool, default False | S, reserved (ignored) |
Order = Wagtail sibling order.

### LessonPage (page)
| Field | Type | Notes |
|---|---|---|
| title, slug | Wagtail | T / S; slug unique within the course (`clean()`, FR-011) |
| kind | choice `article` · `resource` · `video` | S; `video` hidden in the admin until slice 004; masterclass courses accept only `video` |
| body | StreamField (lesson-only subset) | T |
| resources | orderable `LessonResource` (FK Document, optional label T) | S |
| duration_minutes | int | article: computed from body words (R4); resource: editor-entered, default 5 |
| allow_comments | bool, default True | S, used in slice 006 |
| toc | JSON, computed on save | `[{id, text, level}]` from h2/h3 in the body (R8) |
Order = Wagtail sibling order; reading order = chapter order, then lesson order.

## Snippets

### Subject (snippet, T)
name (T), slug (S, unique per locale, reserved-slug guard), short_description (Char 200, T), colour
(choice of token names, e.g. `navy`, `saffron`, `emerald`, `sky`, `rose`, `violet`), icon (choice from the
icon set), intro (StreamField page blocks, T), sort_order (int), is_archived (bool).
Public page `/subjects/{slug}` when not archived.

### Tag (snippet, T)
name (T), slug (S, unique per locale).

### Instructor (snippet, T)
name, title (T), photo (FK Image, optional) + photo_alt (T), bio (Text 600, T), user (FK User, optional,
`SET_NULL`, never exposed by the public API), sort_order.

### LearningPath (snippet, T + draft/revision/lock/preview)
title (T), slug (S, unique, reserved-slug guard), description (Text 600, T), cover (FK Image) + cover_alt (T),
level (as CoursePage), featured (bool), sort_priority (int), items: orderable `PathItem` (FK CoursePage, note
Char 200 T). Computed on read: `estimated_hours` = Σ `total_minutes` of public courses ÷ 60, rounded to 0.5.

## Redirect (wagtail.contrib.redirects)
`old_path` (locale-free, e.g. `/courses/old-slug/lesson-a`), `site` = default, `is_permanent` = True,
`redirect_page` (pages) or `redirect_link` (snippet paths). Maintained by `courses/redirects.py` (R11):
chains flattened, entries shadowing live paths removed.

## Documents
Wagtail `Document` (existing), extensions and size limit per R13. Public iff referenced (ReferenceIndex)
by public content.

## Blocks added (`cms/blocks/`, see contracts/blocks.md)
`code` (17), `math` (18; plus inline `math` rich-text entity), `table` (19), `tabs` (21), `downloads` (22) —
in page and lesson streams; `course_carousel` (6), `path_showcase` (7) — page streams only (not lessons).

## Permissions (data migration `courses.0002`, contracts/permissions.md)
Page permissions are inherited from the 002 root grants (Admin / Editor / Reviewer). Snippet model
permissions: Subject, Tag, Instructor, LearningPath — Admin all; Content Editor add/change; Reviewer change
(+ publish for LearningPath). Redirects — Admin only. Instructor-role users: none (clarification 2).

## State transitions
- Pages: draft → (in review) → live / scheduled → unpublished; Wagtail standard; Content Editors go through the
  002 "Review before publishing" workflow.
- LearningPath: draft → live via snippet publish (Reviewer/Admin).
- Course public state is derived (R4), never stored.

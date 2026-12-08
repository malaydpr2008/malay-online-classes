# API contract changes: No lost content (Slice 018d)

All under `/api/v1/`. OpenAPI regenerated with `just gen-client`; no endpoint is added or removed.

## 1 · `content_locale` beside every `fallback` (research R7)

Every schema that has `fallback: boolean` gains `content_locale: "en" | "hi"` (required, read-only): the language of
the version shown. (Implementation, 2026-12-08: `CmsPage`, `CourseDetail`, `LessonBody` and `QuestionDetail` already
had a `content_locale` with this meaning, so the field keeps that name everywhere instead of adding `language`; see
validation.md § Decisions. Below, "`language`" means this field.) Affected: `CmsPage`, `CourseCard`, `CourseDetail`, `ChapterRef`, `LessonRef`/`LessonBody`,
`LessonCourse`, `LessonDetail`, `Masterclass`, `QuestionCard`, `QuestionDetail`, `LessonQuestion`, `PathCard`,
`LearningPathDetail`, `Subject`/`SubjectDetail`, `LearningCourse`, `SearchResult`, and block shapes that embed cards
(`CourseCarouselBlock`, `QaHighlightsBlock`). `ArticleCard`/`ArticleDetail` already carry `shown_language`; they keep
it (no rename, to avoid churn) and the web reads either.

Meaning, for a reader of language `L`: `fallback = (content_locale != L)`.

## 2 · One-language items are found (FR-001..FR-012)

No shape change; more rows. For a Hindi-only item:

| Endpoint | `?locale=en` | `?locale=hi` |
|---|---|---|
| `GET cms/pages/?path=/x` | 200, `language: "hi"`, `fallback: true`, `translations: [{locale: "hi"}]` | 200, `fallback: false` |
| `GET courses/`, `courses/rows/`, `subjects/{s}/`, `learning-paths/{s}/` | card with `language: "hi"`, `fallback: true` | `fallback: false` |
| `GET courses/{slug}/`, `courses/{slug}/lessons/{lesson}/`, `masterclasses/{slug}/` | 200 with fallback | 200 |
| `GET questions/`, `questions/{slug}/`, `questions/similar/` | listed / 200 with fallback | listed / 200 |
| `GET search/?q=` | result once, `language: "hi"` | result once |
| `GET seo/sitemap/?section=…` | entry `locales: ["hi"]` | same |
| likes / comments / bookmarks / progress for `(kind, key)` | accepted (public rule) | accepted |

A mixed course (`courses/{slug}/`) lists a Hindi-only lesson for `locale=en` in its place with `language: "hi"`,
`fallback: true`; `lesson_count`/`total_minutes` count it (R4, R5).

## 3 · `GET cms/preview/` (research R10)

Query unchanged: `content_type`, `token`. Response changes from `CmsPage` to `PreviewPayload`:

```text
PreviewPayload (oneOf, discriminator "kind"):
  { kind: "page",          page: CmsPage }
  { kind: "courses_index", catalog: CatalogPreview }      # CatalogPage + { title, intro }
  { kind: "course",        course: CourseDetail }          # also a ChapterPage draft (its course)
  { kind: "masterclass",   masterclass: Masterclass }
  { kind: "lesson",        lesson: LessonDetail }
  { kind: "answers_index", answers: AnswersPreview }       # QuestionList page 1 + { title, intro }
  { kind: "question",      question: QuestionDetail }
  { kind: "article",       article: ArticleDetail }
```

| Status | Body | When |
|---|---|---|
| 200 | `PreviewPayload`, `Cache-Control: no-store` | valid token |
| 404 | `{"detail": "preview_expired"}` | bad signature, expired token, unknown content type, no `PagePreview` row (unchanged) |
| 409 | `{"detail": "preview_unavailable"}` | a page type without a builder, or the builder raised (logged: page id, type, exception) |

Preview payloads never include like counts, comment threads, progress or edit links (`likes: null`,
`comments_open: false`, `page_id` of the draft only for the banner).

## 4 · Admin (server-rendered)

Page edit forms of every type: slug error on clash (data-model § Validation). No new admin URL.

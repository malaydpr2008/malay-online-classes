# Contract: Courses API (`/api/v1/`)

All endpoints are public (`AllowAny`), read-only, documented in OpenAPI (drf-spectacular) and consumed only
through `@moc/api-client` (`just gen-client`). Every endpoint takes `locale` (`en` default · `hi`). Localised
objects carry `fallback: true` when the Hindi translation is missing (English content returned). Only public
content is ever returned (research R4); anything else is 404. Responses send
`Cache-Control: public, max-age=60` (Next caches them under the `cms` tag).

## Shared shapes
```ts
Image        = { src, width, height, alt, sources: [{ type, srcset }] }            // 002 R13
SubjectRef   = { slug, name, colour, icon }
TagRef       = { slug, name }
InstructorRef= { name, title, photo: Image | null }
CourseCard   = { slug, title, subtitle, format, level, content_language, cover: Image,
                 subject: SubjectRef, instructors: string[], lesson_count, total_minutes,
                 featured, fallback }
DocumentRef  = { title, url, extension, size_bytes }           // url = /api/v1/documents/{id}/{filename}
LessonRef    = { slug, title, kind, duration_minutes, path }   // path = /courses/{c}/{l} (locale-free)
ChapterOut   = { slug, title, summary, lessons: LessonRef[] }
PathCard     = { slug, title, description, cover: Image | null, level, course_count, estimated_hours,
                 total_minutes, path, fallback }
```

## `GET /courses/` — catalog
Query (all optional, repeatable where noted): `subject` (slug, repeatable) · `format` (repeatable) ·
`level` (repeatable) · `language` (repeatable: `en|hi|bilingual`) · `duration` (repeatable: `lt1h` = `total_minutes` < 60 · `1to5h` = 60–300 inclusive · `gt5h` = > 300) ·
`tag` (slug, repeatable; used by carousels/subject pages, not a visible facet) · `featured=true` ·
`sort` (`recommended` default · `newest` · `shortest`) · `page` (≥ 1, default 1; 24 per page) ·
`through_page=true` (return pages 1…`page` together, for "Load more", max 10 × 24).
Unknown parameters and values are ignored (no 400).
```ts
200 { count, page, next_page: number | null, results: CourseCard[],
      facets: { subject: [{ value, label, count }], format: […], level: […], language: […], duration: […] },
      applied: { subject: string[], format: string[], … , sort } }   // only the values that were recognised
```
Facet `count` = matches with every *other* facet applied (research R5). Options with count 0 are still listed
when selected.

## `GET /courses/rows/` — catalog home rows (no filters)
```ts
200 { featured: CourseCard[] (≤ 12), paths: PathCard[] (≤ 6),
      subjects: [{ subject: SubjectRef, courses: CourseCard[] (≤ 12), total }] }   // subjects with ≥ 1 public course
```

## `GET /courses/{slug}/` — course landing
```ts
200 CourseCard & {
  about: Block[], outcomes: string[], prerequisites: string[], audience: string[],
  tags: TagRef[], instructors_full: (InstructorRef & { bio })[], faq: [{ question, answer_html }],
  resources: DocumentRef[], chapters: ChapterOut[], first_lesson: LessonRef,
  related: CourseCard[], paths: PathCard[], content_updated_at, seo: { title, description, image: Image },
  translations: [{ locale, path }] }   // live language versions (same shape as the CMS API)
404 { code: "not_found" }
```
Chapters and lessons listed are only the public ones (live chapter, live lesson).

## `GET /courses/{slug}/lessons/{lesson}/` — lesson reader
```ts
200 { course: { slug, title, format, fallback }, chapter: { slug, title },
      lesson: { slug, title, kind, duration_minutes, body: Block[], toc: [{ id, text, level }],
                resources: DocumentRef[], allow_comments, fallback },
      prev: LessonRef | null, next: LessonRef | null,       // across chapters, public lessons only
      position, total, curriculum: ChapterOut[], seo, translations }
404 { code: "not_found" }
```

## `GET /courses/paths/` — public course & lesson slugs (generateStaticParams)
`200 [{ course, lessons: string[], last_published_at }]`

## Subjects
- `GET /subjects/` → `200 SubjectRef & { short_description, course_count }[]` (not archived, sorted by `sort_order`).
- `GET /subjects/{slug}/` → `200 SubjectRef & { short_description, intro: Block[], course_count, fallback, seo, translations }`, 404.
  The subject page lists courses through `GET /courses/?subject={slug}`.

## Learning paths
- `GET /learning-paths/` → `200 PathCard[]` (live, sorted `-featured, sort_priority`).
- `GET /learning-paths/{slug}/` → `200 PathCard & { items: [{ course: CourseCard, note }], seo, translations }`, 404.
  Non-public courses are skipped and excluded from `estimated_hours` (US4-2).

## Instructors
Instructors are embedded in courses; no listing endpoint in this slice (block 9 arrives later).

## Redirects
`GET /redirects/resolve/?path=/courses/old` (locale-free path) → `200 { to: "/courses/new", permanent: true }`
· `404`. Called by the web only after a 404 (research R11).

## Documents
`GET /documents/{id}/{filename}` → `200` file stream (`Content-Disposition: attachment`,
`Cache-Control: public, max-age=3600`, `X-Content-Type-Options: nosniff`) only when referenced by public
content (research R13); otherwise `404`. Not under `/media/`.

## Errors and limits
- 404 bodies are `{ code: "not_found" }`.
- The catalog caps `page` at 10 with `through_page`, at 100 otherwise.
- Throttling: the global anonymous DRF throttle from slice 001 applies.

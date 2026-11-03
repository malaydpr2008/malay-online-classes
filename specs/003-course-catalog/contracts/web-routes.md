# Contract: Web routes (slice 003)

All routes exist under `/` (en) and `/hi/` (hi), read data only through `@/lib/courses` (wrapping
`@moc/api-client`, fetch tag `cms`, `revalidate: 300`, 3 s timeout, build-time soft fail — 002 R8), and on an
API 404 call `resolveRedirect(path)` → `permanentRedirect()` or `notFound()` (research R11).

| Route | File | Rendering | Notes |
|---|---|---|---|
| `/courses` | `app/[locale]/courses/page.tsx` | dynamic over cached data (R6) | rows (no filters) or grid; `<form method="get">` filters; `CatalogFilters` client component (route-local) auto-submits; "Load more" → `?page=n+1&…` |
| `/courses/[course]` | `app/[locale]/courses/[course]/page.tsx` | ISR + `generateStaticParams` | landing sections (spec US2-1); Course + FAQ JSON-LD; `alternates.languages` |
| `/courses/[course]/[lesson]` | `app/[locale]/courses/[course]/[lesson]/page.tsx` | ISR + `generateStaticParams` | reader (R8); metadata with canonical + `alternates.languages` (FR-021); `ReaderControls` (font size) + `TocHighlighter` client components, route-local; BreadcrumbList JSON-LD |
| `/subjects/[subject]` | `app/[locale]/subjects/[subject]/page.tsx` | dynamic over cached data | intro blocks + catalog grid with `subject` fixed (same components as `/courses`) |
| `/paths` | `app/[locale]/paths/page.tsx` | ISR | path cards |
| `/paths/[path]` | `app/[locale]/paths/[path]/page.tsx` | ISR + `generateStaticParams` | stepper |

Changes to slice-002 routes:
- `config/upcoming-routes.ts`: remove `/courses` (paths and subjects were never listed).
- `[[...slug]]`: on API 404, try `resolveRedirect` before `notFound()`.
- `/dev/blocks`: fixtures for the 7 new blocks.

Query parameters of `/courses` and `/subjects/[subject]` mirror the API (`contracts/courses-api.md`):
`subject, format, level, language, duration` (repeatable), `sort`, `page`. The web passes them through as is;
the API decides what is valid and returns `applied`, which the form uses to render checked state. Canonical URL
of a filtered catalog = `/courses` (filtered views are `noindex, follow`).

Client JS budget:
- Home: unchanged ≤ 153,600 B (CI). No new shell components, no client components in blocks.
- `/courses`: `CatalogFilters` only (target ≤ 3 KB gz on top of the shell).
- Lesson: `ReaderControls` + `TocHighlighter` (target ≤ 3 KB gz together).

Shared components (`src/components/courses/`): `CourseCard`, `CourseGrid`, `FormatBadge`, `LevelBadge`,
`Duration` (formats "1 h 20 min" / "1 घं 20 मि" via next-intl), `CurriculumAccordion`, `InstructorCard`,
`PathStepper`, `ResourceList`, `ReaderLayout`, `Toc`, `PrevNext`, `EmptyState`.

i18n namespaces (en + hi, `just i18n-check`): `catalog.*` (facet names and values, sorts, result count, empty
state, load more, clear filters, apply), `course.*` (hero badges and stats, section headings, start learning,
curriculum, kinds, related, paths), `lesson.*` (contents, reading time, font size, previous, next, back to course,
resources, curriculum, notes), `subjects.*`, `paths.*`, `duration.*`, plus `blocks.*` from contracts/blocks.md.
`catalog`, `lesson` (controls only) are added to the client namespaces in `LocaleDocument.tsx` only for the
route-local client components.

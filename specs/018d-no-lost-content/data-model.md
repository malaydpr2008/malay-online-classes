# Data model: No lost content (Slice 018d)

**No new table, no schema migration.** The slice changes how existing rows are read.

## Terms (spec § Key Entities)

| Term | Stored as | Rule |
|---|---|---|
| Item | the `translation_key` shared by a page's language versions (Wagtail / wagtail-localize) | the key clients use for progress, likes, comments, bookmarks, search documents, share events; the rows themselves point at the item's **anchor**, its first-created version (`core.languages.anchors`; validation.md § Decisions) |
| Language version | one `Page` row (`locale`) | public candidate when live and its own-language ancestors are live (research R2) |
| Lead version | computed (`core.languages.lead`) | English version if it is a public candidate, else the other candidate |
| Shown version | computed (`core.languages.serve`) | reader's-language candidate, else the lead with `fallback=True`; carries `language` |
| Address | computed (`core.addresses`) | parent item's address + lead slug (R3); English wins a clash at read time |

## Changed derived values

| Field | Before | After |
|---|---|---|
| `CoursePage.lesson_count`, `total_minutes` | English tree's public lessons, English row | union of all versions' public lessons (R4), written to every version (R5) |
| Engagement target page | English page for `(kind, key)` | lead version |
| Search `Document` versions | English source + translations | every live version, lead first |
| Sitemap entry locales | English item + translations | languages the item exists in (FR-010) |

## Validation (admin save)

- `slug` on `BasePage`, `CoursePageBase`, `QaPageBase`, `ArticlePage`: refused when `core.addresses.clash(page)`
  finds a different item at the same address (R6). Message: "Another page already uses this address: “{title}”
  ({language}). Choose a different slug."

## Data operations on deploy

- `setup_site` runs the totals recompute once (no-op on production today: no Hindi-only lessons on 2026-12-08).
- No content is moved or created.

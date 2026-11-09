# Contract: Search API (Slice 010)

All endpoints are public (`AllowAny`), read-only except the POST that only reads, documented in OpenAPI (drf-spectacular) and
consumed through `@moc/api-client` (`just gen-client`). Locale comes from `?locale=en|hi` (same as existing content endpoints).
Only public content appears (research R7). No endpoint sets cookies or stores the query.

## GET `/api/v1/search/`

Global search (palette, `/search` page).

| Param | Type | Notes |
|---|---|---|
| `q` | string, required | trimmed, cut to 200 chars; < 2 meaningful characters → `400 {"code": "query_too_short"}` |
| `locale` | `en` · `hi` | default `en` |
| `kind` | `course` · `lesson` · `question` · `path`, optional | absent → grouped preview; present → paged list of that kind |
| `page` | int ≥ 1 | only with `kind` |

**200, grouped preview (no `kind`):**
```json
{
  "query": "algbra",
  "semantic": true,
  "groups": [
    {"kind": "course", "total": 3, "results": [SearchResult, …≤5]},
    {"kind": "lesson", "total": 41, "results": […]},
    {"kind": "question", "total": 2, "results": […]},
    {"kind": "path", "total": 0, "results": []}
  ]
}
```
Groups are always returned in this order (the UI hides empty ones). `total` counts the fused candidates (max 50 per kind).

**200, paged (`kind` set):** `{"query", "semantic", "kind", "count", "next": int|null, "results": [SearchResult, …≤20]}`.

**SearchResult**
| Field | Type | Notes |
|---|---|---|
| `kind` | enum | |
| `key` | uuid | stable across languages |
| `title` | string | in the reader's language, else English |
| `context` | string | lesson → course title; question → subject name; course → format + lesson count label data (`lesson_count`); path → course count |
| `path` | string | locale-free path (`/courses/algebra/intro`, `/answers/what-is-x`, `/masterclass/…`, `/paths/…`); the web adds the prefix |
| `thumbnail` | `NullableImage` | cover / video poster, existing image shape |
| `fallback` | bool | true when only the English version exists (the page shows the existing notice) |
| `lesson_count` · `minutes` | int · null | as applicable |

`semantic: false` tells clients the meaning step was skipped (budget or error, FR-004); results are still valid.

Throttle scope `search`: 120/min per client (IP for Visitors, user for Learners).

## GET `/api/v1/courses/?q=…` (existing catalog endpoint, extended)

New optional `q`. With `q`, results are restricted to matches (R6) and, when `sort` is absent or `recommended`, ordered by relevance;
other sorts order the same matches. Facet counts reflect the query. Response shape unchanged.

## GET `/api/v1/questions/?q=…` (existing, behaviour changed)

`q` now uses the hybrid search (R6) instead of slice 007's word-only ranking. Shape and other params unchanged.

## POST `/api/v1/questions/similar/`

Similar answered Questions while typing a suggestion (R11).

Request `{"text": "string (≤ 1,000 chars, ≥ 3 words)", "locale": "en|hi"}`.
Response 200 `{"results": [QuestionCard, …≤5]}` (the existing slice 007 question card shape), empty when nothing passes `SIMILAR_MIN`.
`400` for fewer than 3 words. Throttle `search_similar` 30/min. The text is never logged, stored or cached.

## Existing detail payloads (extended)

| Endpoint | Field | Change |
|---|---|---|
| `GET /api/v1/courses/{slug}/` (+ masterclass) | `related` | manual first, then similar courses, up to 4 (R10) |
| `GET /api/v1/questions/{slug}/` | `related` | topic rule first, then similar Questions (R10) |
| lesson detail | `related_questions` (new) | up to 3 QuestionCards, `[]` when none pass `LESSON_QA_MIN` |

## Management commands (staff, FR-025)

`manage.py search_index [--rebuild] [--status] [--prune] [--kind K]` · `manage.py search_eval [--verbose]` ·
`manage.py seed_search_volume [--courses 500 --lessons 5000 --questions 1000]` (dev/CI only; refuses when `DEBUG` is off and
`SEARCH_ALLOW_VOLUME` is unset).

## Web routes

| Route | Rendering | Notes |
|---|---|---|
| `/{locale}/search?q=&kind=&page=` | dynamic, `noindex`, robots `Disallow` | full results page; no-JS form |
| `@modal/(.)search` | intercepted on client navigation | the search dialog (R1) |
| `/courses?q=…`, `/answers?q=…` | existing dynamic renders | shell script swaps `#catalog-results` while typing (R9) |

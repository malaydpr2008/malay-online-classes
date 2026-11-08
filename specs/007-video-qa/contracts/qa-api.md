# API Contract: Video Q&A (Slice 007)

Base `/api/v1`. Documented in OpenAPI (drf-spectacular), used only through the generated client. Language comes from the request as for other content. A Question that isn't public (not live, or its video isn't playable) answers 404.

## Questions (public)

| Method, path | Auth | Result |
|---|---|---|
| `GET /questions/?subject=&tag=&sort=newest\|liked&q=&page=` | Optional | `{ count, next_page, results: QuestionCard[], facets: { subjects: Facet[], tags: Facet[] } }`, 12 per page |
| `GET /questions/{slug}/` | Optional | `QuestionDetail` |

```text
QuestionCard   { key: uuid, slug, title, subject: SubjectRef, tags: TagRef[], thumbnail: Image|null,
                 duration_seconds: int|null, published_at, like_count: int|null }
QuestionDetail QuestionCard & { question: string, video: PlayableVideo, answer: Block[] (lesson block set),
                 related_content: CourseCard|LessonRef|null, related: QuestionCard[] (≤ 4),
                 asked_by: string|null, alternates: { en: path|null, hi: path|null } }
```

- `q` is 1–100 characters; results are ranked (R4); `sort` is ignored when `q` is present.
- `sort=liked` orders by like count, but `like_count` stays `null` below the threshold (006 FR-002).
- `PlayableVideo` is the existing 004 schema (self/HLS, YouTube).
- Unknown `subject` or `tag` slugs return an empty list, not an error.
- An old slug answers 301 through Wagtail redirects, as for courses.

## Engagement

The 006 routes accept `kind=question`, with `key` = the Question's `translation_key`. `EngagementSummary.can_moderate` follows the moderation permission only (no instructor). No other change.

## Suggestions (Learner)

| Method, path | Auth | Throttle | Result |
|---|---|---|---|
| `GET /me/question-suggestions/?cursor=` | Required | - | `{ next, results: Suggestion[] }`, newest first, 20 per page |
| `POST /me/question-suggestions/` | Required | `suggestion_write` 3/day | `{ title, details?, subject?, credit_consent? }` → 201 `Suggestion`; 200 for a duplicate within 10 min (R10) |
| `PATCH /me/question-suggestions/{id}/` | Required (owner) | - | `{ credit_consent }` only → `Suggestion` |
| `POST /me/question-suggestions/{id}/withdraw/` | Required (owner) | - | `new` only → `Suggestion`; otherwise 409 |

```text
Suggestion { id, title, details, subject: SubjectRef|null, status, decline_reason: string|null,
             staff_note: string|null, question: { slug, title, path }|null (only if public),
             credit_consent: bool, created_at, updated_at }
```

- Validation errors are 400 with field messages in the request language; throttling is 429 with `retry_after`.
- `flagged_words`, `decided_by` and other users' suggestions are never returned. Another user's id answers 404.
- Responses send `Cache-Control: no-store`.

## Block 8 (CMS page API)

`QaHighlightsBlock` in page streams:

```text
{ type: "QaHighlightsBlock", value: { heading: string, source: "latest"|"manual", limit: 3..6,
  questions: string[] (slugs, manual), cards: QuestionCard[], see_all_href: "/answers"|null }, ...shared options }
```

`cards` holds only public Questions in the page language; an empty `cards` renders nothing.

## Site

`GET /site/` navigation is unchanged; `/answers` becomes a live route on the web side.

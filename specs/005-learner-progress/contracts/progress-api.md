# Contract: Progress & Bookmarks API (Slice 005)

Documented through drf-spectacular; the web uses the generated client, except the shell script, which uses plain `fetch` as `AccountMenu` did (a test asserts its paths exist in `schema.yml`).

All endpoints: signed-in user only (401 otherwise), own data only, CSRF on writes for browser sessions. `{locale}` is the existing `?locale=en|hi` parameter for titles and paths.

## Progress

| Method & path | Body → response | Notes |
|---|---|---|
| `PUT /api/v1/me/progress/lessons/{lesson_key}/` | `{position, percent}` → `LessonState` | Throttle `progress_write` 60/min. 404 if not public. 400 if out of range |
| `POST /api/v1/me/progress/lessons/{lesson_key}/complete/` | — → `LessonState` | Mark complete, idempotent. Throttle `account_write` |
| `DELETE /api/v1/me/progress/lessons/{lesson_key}/complete/` | — → `LessonState` | Undo: clears completion, percent = 0. Throttle `account_write` |
| `GET /api/v1/me/progress/courses/{course_key}/` | → `CourseProgressDetail` | Course and lesson pages |
| `GET /api/v1/me/progress/courses/?keys=a,b` | → `CourseProgressSummary[]` | Rings; max 48 keys; keys without progress are omitted |
| `POST /api/v1/me/progress/merge/` | `{entries: MergeEntry[]}` (max 500) → `{merged, skipped}` | Throttle `progress_merge` 20/hour. Idempotent. A 400 means the body itself is unusable: the shell script drops the key |

```text
LessonState          { lesson_key, position, percent, completed_at|null, last_touched_at }
CourseProgressSummary{ course_key, completed, total, percent, status, last_touched_at,
                       resume: { key, title, path } | null }
CourseProgressDetail  CourseProgressSummary + { lessons: LessonState[], saved: bool, saved_lessons: key[] }
MergeEntry           { lesson_key, position, percent, completed_at|null, touched_at }
```

## My Learning

| Method & path | Response | Notes |
|---|---|---|
| `GET /api/v1/me/learning/continue/` | `ContinueItem[]` (max 6) | Home and catalog row. In-progress only, newest first |
| `GET /api/v1/me/learning/courses/?status=in_progress\|completed&page=` | paged `LearningCourse` | Non-public courses left out |
| `GET /api/v1/me/learning/paths/?page=` | paged `LearningPathProgress` | Paths with any progress |
| `GET /api/v1/me/learning/paths/{path_key}/` | `LearningPathProgress` | Path page: per-course progress, `continue` course |
| `GET /api/v1/me/bookmarks/?page=` | paged `SavedItem` | Newest first; non-public left out |

```text
ContinueItem / LearningCourse  { course: CourseCard, progress: CourseProgressSummary }
LearningPathProgress           { key, title, path, courses: [{ course_key, progress }], continue: { key, path } | null }
SavedItem                      { type: "course"|"lesson", key, saved_at, course: CourseCard, lesson: { key, title, path } | null }
```

## Bookmarks

| Method & path | Response | Notes |
|---|---|---|
| `PUT /api/v1/me/bookmarks/{type}/{key}/` | 200 `{saved: true}` | Idempotent; `type` = `course` or `lesson`; 404 if not public. Throttle `account_write` |
| `DELETE /api/v1/me/bookmarks/{type}/{key}/` | 200 `{saved: false}` | Idempotent |

## Changed public endpoints

- Catalog: `sort` enum gains `most_watched`. The count is never returned.
- Course, lesson and path responses gain `key`; lesson detail gains `auto_complete_at` (see [data-model.md](../data-model.md)).
- `/api/v1/me/export/` file: `learning` section, `format_version: 2`.

## New CMS block (`docs/06-cms-blocks.md` #34)

`continue_learning`: `{ heading (translatable, optional; default from i18n) }`. Renders nothing visible for Visitors. Server-only component; the shell script enhances it.

## Web routes and shell

| Route | Change |
|---|---|
| `/me/learning` | Replaces the "Coming soon" placeholder: In progress, Completed, Saved, Paths |
| `/courses/{course}` | Resume CTA, ticks, course progress, Save |
| `/courses/{course}/{lesson}` | Tracker, resume, Mark complete, countdown, ticks, Save |
| `/masterclass/{course}` | Tracker, resume, Mark complete, Save |
| `/paths/{path}` | Learner's per-course progress and Continue path |
| `/courses` | "Continue learning" (unfiltered), rings, Most watched sort |
| `/` | Block #34, rings |
| Shell script | New: `window.mocSession`, `continue-learning`, rings, merge |

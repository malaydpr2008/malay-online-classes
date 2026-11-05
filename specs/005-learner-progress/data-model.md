# Data Model: Learner Progress (Slice 005)

New Django app: `apps/api/learning/`. See [research.md](research.md) for the reasoning.

## LessonProgress

| Field | Type | Rules |
|---|---|---|
| `id` | BigAutoField | |
| `user` | FK → User, `CASCADE` | Purged with the account |
| `lesson` | FK → `courses.LessonPage` (English source), `CASCADE` | Resolved from the public `key` (R3) |
| `position` | PositiveIntegerField, default 0 | Video: seconds. Article: reading depth 0–100. Follows the latest report |
| `percent` | PositiveSmallIntegerField, default 0 | 0–100. Only rises; undo resets it to 0 (FR-004) |
| `completed_at` | DateTimeField, null | Set once; only undo clears it (FR-009) |
| `last_touched_at` | DateTimeField | Server time on reports; on merge, the newer side, clamped to now |
| `created_at` | DateTimeField, auto | "Started" time |

**Constraints:** unique `(user, lesson)`; check `percent BETWEEN 0 AND 100`.

**Indexes:** `(user, -last_touched_at)` for My Learning and rows. `lesson` for the daily count comes from the FK.

### State transitions

```text
(none) ─report/open─▶ in progress ─percent ≥ auto_complete_at, or Mark complete─▶ completed
                          ▲                                                          │
                          └───────────── undo: completed_at = null, percent = 0 ─────┘
```

| Kind | `auto_complete_at` | First touched by |
|---|---|---|
| video | 90 | first play |
| article | 95 (one-screen article: client reports 100 after 5 s on screen) | first scroll, or leaving the page |
| resource | null (Mark complete only) | opening the page |

### Report rules (`learning.services.report`)

1. Lock or create the row. 2. `position` = reported value, clamped to the duration when known. 3. `percent` = `max(stored, computed)`, computed per R5. 4. If not complete and the **reported** percent ≥ threshold, set `completed_at = now`. 5. `last_touched_at = now`.

### Merge rules (`learning.services.merge`)

For each valid entry, per FR-017: `completed_at` = earliest non-null side (or the entry's touched time, if its percent reaches the threshold); `percent` = max; `position` and `last_touched_at` from the newer side. Invalid UUIDs, non-public lessons and out-of-range values are skipped and counted.

## Bookmark

| Field | Type | Rules |
|---|---|---|
| `id` | BigAutoField | |
| `user` | FK → User, `CASCADE` | |
| `content_type` | FK → ContentType, `CASCADE` | Limited to `CoursePage`, `LessonPage` in this slice (FR-025) |
| `object_id` | PositiveBigIntegerField | English source page id |
| `created_at` | DateTimeField, auto | |

**Constraints:** unique `(user, content_type, object_id)`. **Indexes:** `(user, -created_at)`.

A `post_delete` signal on `CoursePage` and `LessonPage` removes bookmarks of deleted pages (generic relations don't cascade). Unpublished items are filtered on read and kept.

## CoursePage (changed)

| Field | Type | Rules |
|---|---|---|
| `learners_started` | PositiveIntegerField, default 0, `editable=False` | Written only by `learning.refresh_course_counts` via `.update()`. Never serialized (FR-024a) |

## Derived: CourseProgress (not stored)

`learning.progress.course_progress(user, courses)`, batched for a list of courses:

| Value | Definition |
|---|---|
| `total` | Public lessons of the course (`courses.public`, including `VISIBLE_LESSON`) |
| `completed` | The user's completed rows among those lessons |
| `percent` | `floor(100 * completed / total)`; 100 only when all are complete |
| `resume` | Last touched public lesson; if complete, the next unfinished public lesson after it; if none, the first (FR-012) |
| `last_touched_at` | Newest row among public lessons |
| `status` | `in_progress` (≥ 1 row, not all complete), `completed` (all complete, total ≥ 1), `not_started` (FR-021) |

## Public API additions (read models)

| Serializer | New field |
|---|---|
| Course card, course detail | `key` (UUID) |
| Lesson ref (curriculum, prev/next), lesson detail | `key` (UUID) |
| Lesson detail | `auto_complete_at` (int or null) |
| Path detail | `key` (UUID) |

## Local progress (device only, not a database entity)

`localStorage["moc-progress"]`: `{ v: 1, lessons: { [lessonKey]: { course, position, percent, completed_at, touched_at } } }`. Capped at 500 lessons. See R6.

## Data export (changed)

`accounts.privacy.export_payload` gains `learning: { progress: [...], bookmarks: [...] }`, each entry with course and lesson titles and timestamps. `format_version` becomes 2.

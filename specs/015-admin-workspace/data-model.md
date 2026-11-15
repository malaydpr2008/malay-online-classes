# Data Model: Admin Workspace & Dashboard (Slice 015)

This slice stores almost nothing. It adds permissions, two audit kinds and two per-staff preferences; everything else
is derived when a page loads.

## Stored

### `workspace.Access` (permission-only model)

No rows are ever created. `managed = True`, `default_permissions = ()`.

| Permission | Meaning | Granted to (migration `0002_grant_roles`) |
|---|---|---|
| `workspace.view_kpis` | KPIs and the checklist on the dashboard | Admin |
| `workspace.view_course_analytics` | Course analytics (list, funnel, download) | Admin, Instructor (own courses only, by query scope; the migration also gives Instructor `wagtailadmin.access_admin`) |
| `workspace.view_learners` | Learners list and detail | Admin |
| `workspace.view_audit` | Audit page | Admin |

Super Admin is a superuser and holds all of them. The migration's reverse removes the grants.

### `accounts.AuthEvent.Kind` (two new values; the table stays append-only)

| Value | Written when | Fields used |
|---|---|---|
| `learner_viewed` | a staff member opens a Learner's page | actor = staff, subject = the Learner |
| `report_exported` | a staff member downloads a report | actor = staff, detail = report name and period |

No email, name or free text is stored in the detail.

### Staff preferences (Wagtail `UserProfile.dismissibles`, research R3)

| Key | Values | Default |
|---|---|---|
| `workspace-period` | `"7"`, `"30"`, `"90"` | `"30"` |
| `workspace-checklist` | absent, `"dismissed"`, `"done"` | absent (shown while a required step is open) |

### Indexes (only if T006 measures a need)

`learning.LessonProgress(last_touched_at)`, `learning.LessonProgress(completed_at)`: additive.

## Derived (never stored)

### Period

`days ∈ {7, 30, 90}` → `[start, end)` in UTC, where `end` is now and `start` is 00:00 Asia/Kolkata, `days − 1` days
before today; the previous period is the same length immediately before `start`. "All time" has no start and no
previous period.

### Attention kind (registry in `workspace.attention`)

| Kind | Owner app | Count | Allowed | Opens |
|---|---|---|---|---|
| Comments to review | engagement | `selectors.queue_count()` | its `ModerationPolicy` | the queue |
| Suggested questions | qa | suggestions with status `new` | its viewset's policy | the list filtered to New |
| Donation reports | donations | reports not yet verified | its viewset's policy | the list filtered to waiting |
| Failed videos | videos | `VideoAsset` with status `failed` | change permission on videos | the list filtered to Failed |
| Sync problems | ytsync | `SyncProblem` with `cleared_at` null | the sync page's permission | the sync page |

### KPI

`{value, previous, change}` where `change` is a percentage, `"new"` when `previous == 0 < value`, or none when both
are 0. Metrics: `new_learners`, `active_learners`, `completions`, and `top_courses` (five rows: course, active
Learners, completions).

### Course report row

`{course, started, completed, rate | None, drop_off | None}`. `rate` and `drop_off` are `None` when `started < 5`.

### Lesson funnel row

`{lesson, position, started, completed, is_drop_off}` in course order, public lessons only.

### Learner facts (Super Admin and Admin only)

`{name, email, joined, last_active, sign_in_methods, roles, language, comment_count, suggestion_count}`.
`last_active` is the later of last sign-in and last lesson activity (a date only). No per-person progress, bookmarks or
likes (slice 005 FR-027).

### Audit row

`{when, actor, kind, subject label, detail}` merged from `AuthEvent` and `auditlog.LogEntry` (models `Comment`,
`QuestionSuggestion`, `DonationIntent`, `User`). The subject label is the model's `__str__` (no comment text).

### Checklist step

`{key, label, optional, done, url}`: see research R8.

# API Contract: Engagement (Slice 006)

Base `/api/v1`. Documented in OpenAPI, called only through the generated client. `kind` is `course` or `lesson`; `key` is the content's `translation_key`. Content that isn't public (or a masterclass's lesson key) answers 404 on every route below.

## Summary and likes

| Method, path | Auth | Throttle | Result |
|---|---|---|---|
| `GET /engagement/{kind}/{key}/` | Optional | - | `EngagementSummary` |
| `PUT /me/likes/{kind}/{key}/` | Required | `like_write` | Idempotent. `LikeState` |
| `DELETE /me/likes/{kind}/{key}/` | Required | `like_write` | Idempotent. `LikeState` |

```text
EngagementSummary { like_count: int|null, liked: bool, comment_count: int, comments_open: bool, can_moderate: bool,
                    your_name: string|null }   // how the signed-in viewer appears on comments
LikeState         { like_count: int|null, liked: bool }
```

`like_count` is `null` below the threshold, for everyone including staff. Authenticated responses send `Cache-Control: no-store`.

**Course cards and details** (`CourseCardSerializer` and everything built on it) gain `like_count: int|null`.

**Site API:** `settings.like_threshold` is removed (R5).

## Comments

| Method, path | Auth | Throttle | Result |
|---|---|---|---|
| `GET /engagement/{kind}/{key}/comments/?cursor=` | Optional | - | `{ next, pinned: Comment|null, results: Comment[] }`, 20 top-level. `pinned` on the first page only, and left out of `results` |
| `POST /engagement/{kind}/{key}/comments/` | Required | `comment_write` | `{ text, parent? }` → 201 `Comment`; 200 for a duplicate within 60 s (R13) |
| `GET /comments/{id}/` | Optional | - | The whole top-level thread containing `id`, for deep links; 404 if the viewer can't see it |
| `GET /comments/{id}/replies/?cursor=` | Optional | - | `{ next, results: Comment[] }`, 20 per page, oldest first |
| `PATCH /comments/{id}/` | Author | `account_write` | `{ text }` → `Comment`. 403 `edit_window_over` after 15 min |
| `DELETE /comments/{id}/` | Author | `account_write` | 204 |
| `POST /comments/{id}/report/` | Required | `comment_report` | `{ reason, note? }` → 201; 200 if already reported; 403 on one's own comment; 404 if it can't be seen |

```text
Comment {
  id: int, parent: int|null,
  status: "visible" | "held" | "hidden" | "placeholder_deleted" | "placeholder_removed",
  text: string|null,                      // null on placeholders
  author: { name: string|null, is_instructor: bool } | null,   // name null → UI shows "Learner"
  created_at: datetime, edited: bool,
  is_pinned: bool, is_instructor_answer: bool,
  reply_count: int,                       // visible replies, on top-level comments
  replies: Comment[],                     // the 3 earliest, on top-level comments in lists
  viewer: { mine: bool, can_edit: bool, editable_until: datetime|null, can_delete: bool,
            can_report: bool, reported: bool, can_moderate: bool }
}
```

`held` and `hidden` reach only the comment's author. The response never contains the full profile name, email, phone, avatar, `flagged_words`, `held_reason`, report details or user IDs. A `POST` returns `status: "held"` when the comment waits for review, so the form can say so.

**Error codes** (`{ code, detail }`): `comments_closed` (403), `parent_unavailable` (409), `invalid_text` (400), `edit_window_over` (403), `throttled` (429 with `Retry-After`).

## Instructor and moderator actions

Allowed to the course's linked instructors and to holders of `engagement.moderate_comment`. All need the staff 2FA policy, answering 403 `staff_2fa_required` otherwise, and 403 `forbidden` for anyone else. Throttle `account_write`.

| Method, path | Result |
|---|---|
| `PUT /comments/{id}/pin/`, `DELETE` | `Comment`. Replaces an earlier pin on that content. 409 `not_available` unless top-level and visible |
| `PUT /comments/{id}/instructor-answer/`, `DELETE` | `Comment`. 409 `not_available` unless visible |
| `POST /comments/{id}/hide/` | 204. 409 `already_handled` if not visible |

## Admin queue (not part of the public API)

`/cms-admin/` snippet for `CommentForReview`: list of open items oldest first; filters Reason (reported, profanity, new account) and a Hidden view; columns text, author (name and email), age, report count and reasons, matched words, content link; bulk actions Approve (which also restores a hidden comment) and Hide, on one or many. An item handled by someone else meanwhile is skipped with a message.

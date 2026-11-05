# Data Model: Engagement (Slice 006)

New app `engagement`. All content references are `(content_type, object_id)` to the **English source page** (research R3).

## Like

| Field | Type | Notes |
|---|---|---|
| user | FK User, CASCADE | |
| content_type, object_id | FK ContentType, PositiveBigInt | |
| created_at | datetime | |

Constraints: unique `(user, content_type, object_id)`. Index `(content_type, object_id)`.

## Comment

| Field | Type | Notes |
|---|---|---|
| author | FK User, SET_NULL, null | Null only on placeholders after a purge |
| content_type, object_id | as above | A reply repeats its parent's values |
| parent | FK self, CASCADE, null | Always top-level: replying to a reply stores the reply's parent |
| text | Text, max 2,000 | Plain; empty only when `deleted`. Control characters stripped, NFC normalised, trimmed |
| state | `visible` / `held` / `hidden` / `deleted` | See below |
| held_reason | `""` / `profanity` / `new_account` | Set with `held` |
| flagged_words | JSON list | The matched entries, for moderators only |
| is_pinned | bool | Top-level and visible only |
| is_instructor_answer | bool | |
| edited_at | datetime, null | "edited" label |
| reviewed_by / reviewed_at | FK User SET_NULL / datetime, null | Last moderator decision |
| notified_at | datetime, null | Instructor email already queued (R14) |
| created_at, updated_at | `TimeStampedModel` | |

Constraints and indexes:
- Partial unique `(content_type, object_id) WHERE is_pinned`: one pin per content.
- Check: a pinned comment has `parent IS NULL` and `state='visible'`.
- Check: `text=''` only when `state='deleted'`.
- Partial index `(content_type, object_id, created_at DESC, id DESC) WHERE parent IS NULL`: the list.
- Index `(parent, created_at, id)`: replies.
- Index `(author, created_at DESC)`: own records, export, purge.
- Partial index `(created_at) WHERE state='held'`: the queue.

Custom permission: `moderate_comment` ("Can moderate comments"), granted by migration to Reviewer, Admin, Super Admin.

Proxy `CommentForReview`: the admin queue. Audit: `state`, `is_pinned`, `is_instructor_answer` only (R15).

### State transitions

| From | Event | To |
|---|---|---|
| (new) | Clean text, pre-moderation doesn't apply | `visible` (+ notify) |
| (new) | Listed word | `held`, `profanity` |
| (new) | Account < 24 h and pre-moderation on | `held`, `new_account` |
| `visible` | Author edits within 15 min, listed word found | `held`, `profanity` |
| `held` | Author edits within 15 min, clean, reason was `profanity` | `visible` (+ notify if never notified) |
| `held` | Moderator approves | `visible`, reports closed (+ notify if never notified) |
| `held` / `visible` | Moderator or course instructor hides | `hidden`, reports closed, pin cleared |
| `hidden` | Moderator approves it from the Hidden filter | `visible` |
| any but `deleted` | Author deletes, or account purged | Row removed if it has no replies in any state, otherwise `deleted` with empty text; reports closed |

A `new_account` hold is not lifted by an edit. An approved comment is rechecked only when edited.

**Public read:** `state=visible AND author.is_active`, plus placeholders (`held`, `hidden`, `deleted`, or a visible comment whose author is inactive) only for top-level comments with at least one visible reply, without text or author. A reply can only be added to a `visible` parent. The author themselves also sees their `held` and `hidden` comments.

## Report

| Field | Type | Notes |
|---|---|---|
| comment | FK Comment, CASCADE | |
| reporter | FK User, CASCADE | |
| reason | `spam` / `abuse` / `inappropriate` / `other` | |
| note | Char 300, blank | Moderators only |
| created_at | datetime | |
| closed_at / closed_by | datetime / FK User SET_NULL, null | Closed by a moderation decision or by deletion |

Constraint: unique `(comment, reporter)`, so a reporter whose report was dismissed can't re-report, and "already reported" is permanent. Partial index `(comment) WHERE closed_at IS NULL`.

## Changes to existing models

| Model | Change |
|---|---|
| `cms.SiteSettings.like_threshold` | Default 25, min 1, help text "Likes needed before a public like count is shown". Data migration: 10 → 25 |
| `cms.SiteSettings.premoderate_new_accounts` | New bool, default false |
| `cms.SiteSettings.blocked_words` | New text, starter list by data migration (R10). Not exposed by any API |
| `courses.CoursePage.allow_comments` | New bool, default true, same settings panel as the lesson. The English source page's value applies to every language |
| `accounts.privacy.export_payload` | Adds `engagement`; `format_version` 3 |

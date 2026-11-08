# Data Model: Video Q&A (Slice 007)

New app `qa`. Pages are translatable through wagtail-localize. Engagement rows point at the English source page (006 R3).

## AnswersIndexPage (page)

| Field | Type | Notes |
|---|---|---|
| intro | StreamField `PageBodyBlock`, blank | Optional blocks above the list |

Parent `cms.HomePage`; children `qa.QuestionPage`; `max_count = 2` (one per language); slug must be `answers`.

## QuestionPage (page)

| Field | Type | Notes |
|---|---|---|
| title | Page title | 10–150 characters (form check) |
| question | Text, max 1,500 | Plain text; translated |
| video | FK `videos.VideoAsset`, PROTECT | Required to publish, must be playable (R3). Synchronised across languages |
| answer | StreamField `LessonBodyBlock`, blank | Optional written answer; translated |
| subject | FK `courses.Subject`, PROTECT | Synchronised |
| question_tags | Orderable `QuestionTag` → `courses.Tag` | Same as `CourseTag` |
| related_page | FK `wagtailcore.Page`, SET_NULL, null | Limited to `CoursePage` or `LessonPage` in the chooser; shown only if public |
| source_suggestion | FK `QuestionSuggestion`, SET_NULL, null | Not translated; read-only in the admin after creation |
| allow_comments | bool, default true | Settings panel; the English source's value applies |
| first_published_at | Page field | "Published" date and newest order |

Validation: slug ASCII (as courses); `video` playable on publish; `related_page` must be a course or lesson page.

Indexes: none new (≤ 2,000 rows; R4). Queries filter `live`, `locale`, and `video__status`.

## QuestionTag (orderable)

`page` (ParentalKey QuestionPage, `related_name="question_tags"`), `tag` (FK `courses.Tag`). Unique `(page, tag)`.

## QuestionSuggestion

| Field | Type | Notes |
|---|---|---|
| user | FK User, CASCADE | Purged with the account (R15) |
| title | Char 150 | Min 10; NFC, trimmed, control characters stripped |
| details | Text, max 1,500, blank | Same cleaning |
| subject | FK `courses.Subject`, SET_NULL, null | A hint |
| language | `en` / `hi` | Interface language at submission |
| credit_consent | bool, default false | R8; the Learner can change it while not withdrawn |
| status | `new` / `accepted` / `answered` / `declined` / `withdrawn` | See below |
| decline_reason | `""` / `duplicate` / `out_of_scope` / `unclear` / `other` | Required when declined |
| staff_note | Char 500, blank | Shown to the Learner |
| question | FK `QuestionPage`, SET_NULL, null | The answer (set on answered) or an existing answer (on decline) |
| flagged_words | JSON list | Staff only |
| decided_by / decided_at | FK User SET_NULL / datetime, null | Last staff decision |
| notified_at | datetime, null | Answered email queued (R9) |
| created_at, updated_at | `TimeStampedModel` | |

Indexes: `(status, created_at)` for the queue; `(user, created_at DESC)` for "My questions" and export.

Custom permission: `review_suggestion`, granted by migration to Super Admin, Admin, Content Editor, Reviewer.

### State transitions

| From | Event | By | To |
|---|---|---|---|
| (new) | Submitted | Learner | `new` |
| `new` | Accept | Staff | `accepted` |
| `new`, `accepted` | Decline (reason required) | Staff | `declined` |
| `declined` | Reopen | Staff | `new` (reason and note cleared) |
| `new` | Withdraw | Learner | `withdrawn` (final) |
| `new`, `accepted` | A Question with `source_suggestion` = this is first published | System | `answered` (+ email once) |

Any other transition is refused (409). A concurrent decision: the first stands, the second is told it was already handled (as 006).

**Public read of the credit:** `QuestionPage.asked_by` = `public_name(source_suggestion.user)` when `source_suggestion.credit_consent` and the user is active; otherwise null.

## Changes to existing code

| Where | Change |
|---|---|
| `engagement/targets.py` | `QUESTION` kind; `Target.course` may be None; path `/answers/{slug}` |
| `engagement/tasks.py` / `services.py` | Instructor notification and badge skip targets without a course |
| `cms.HomePage.subpage_types` | Adds `qa.AnswersIndexPage` |
| `accounts/privacy.py` | `questions` section; `format_version` 4 |
| `cms/blocks` | `QaHighlightsBlock` (#8) in the page stream (not lessons) |
| `apps/web/src/config/upcoming-routes.ts` | `/answers` removed (live) |

# Research: Engagement (Slice 006)

Format: Decision / Rationale / Alternatives. Findings marked **(code)** were checked in the repository on 2026-11-05.

## R1. Where the code lives

**Decision:** A new `engagement` Django app, and route-local web code in `components/engagement/` and `lib/engagement/`. An ESLint rule keeps both out of `blocks/` and `components/shell/`.

**Rationale:** moderation, privacy and rate limits are a separate concern from progress, and slice 007 reuses them. The `learning` app's route-local rule protects the home budget the same way (005 R1).

**Alternatives:** extending `learning` (it is personal data only, while comments are public).

## R2. Comments on cached pages

**Decision:** Public pages stay ISR. The discussion is fetched by the browser when its section nears the viewport (or its mobile tab opens). `DiscussionLoader` is a tiny route-local component that calls `import()` inside an effect, so the discussion's code stays out of the route's first-load JS. Comment text is not in the server-rendered HTML.

**Rationale:** revalidating a page per comment would defeat ISR, and server rendering personal state is forbidden by ADR-0010. A below-the-fold fetch can't delay LCP. Not rendering comments on the server also keeps learners' names and user-written text away from search engines, which fits the privacy decision in the clarifications. Slice 008 may revisit this for Q&A.

**Alternatives:** server-rendered first page (stale, adds query cost to each render, indexes minors' names); `next/dynamic` alone (Next can place it in the route's entry chunk, 002 R16).

## R3. Identity of content

**Decision:** Clients address content as `(kind, key)` where kind is `course` or `lesson` and key is the `translation_key`, as Save does **(code: `learning/bookmarks.py`)**. Rows store `(content_type, object_id)` pointing at the English source page (docs/03). `engagement/targets.py` holds the registry, so slice 007 adds `question` with one entry (FR-031). Generic relations don't cascade, so a `post_delete` receiver removes rows with the page, as `learning/signals.py` does.

A masterclass uses its course as the target. Its lesson URL already redirects to the masterclass page **(code: `courses/[course]/[lesson]/page.tsx:82`)**, and `targets.resolve` refuses a masterclass's lesson key, so a like can't land where no card counts it.

**Alternatives:** a `key` column with no page link (orphans).

## R4. Like counts

**Decision:** Count from the indexed `Like` table on read, never stored. `engagement.likes.public_count(n)` returns `n` when `n ≥ threshold`, otherwise `None`; every response passes through it. Cards get counts from one `GROUP BY` per card list in `courses.api.course_cards`. The threshold is read through a 60 s cache cleared when site settings are saved.

**Rationale:** at most a few hundred courses and a page of cards per list. A stored total needs signals and can drift (constitution VIII). Cached pages bound the query rate. Cards lag by their page's revalidation: 300 s on the routes declaring it **(code)**. `/courses/page.tsx` declares none, so T016 confirms its behaviour; the spec allows up to 1 hour.

**Alternatives:** a stored counter like `learners_started` (that one is expensive to derive, this isn't); the shell script fetching live counts for cards (home budget, request per card).

## R5. The threshold setting

**Decision:** Correct the existing `SiteSettings.like_threshold`: default 25, new help text, minimum 1. A data migration moves an unchanged 10 to 25. Remove `like_threshold` from the public site API, where nothing reads it **(code: only `cms/api.py`, its serializer and one test)**.

**Rationale:** slice 002 reserved it with the wrong meaning and default (10, "before a comment is highlighted"), contradicting docs/02 and the acceptance criterion. Exposing it invites the UI to re-implement the rule (constitution I).

## R6. Public name

**Decision:** `engagement.names.public_name(user, course_instructors)`: a linked instructor shows the `Instructor.name`. Otherwise first word of `full_name` + first letter of the last word + "."; a one-word name stays as is; an empty name returns `None`, and the UI shows the translated "Learner". The initial takes one base character plus its combining marks, dropping a virama, so "प्रिया शर्मा" gives "प्रिया श.". No profile photo is published.

**Rationale:** the owner's clarification. A public photo would undo the privacy of a shortened name, particularly for minors.

## R7. Comment states and the queue

**Decision:** `state` is `visible | held | hidden | deleted`. A comment is in the queue when it is `held`, or `visible` with an open report. Author deletion erases the text immediately. If it has no replies in any state the row is deleted; otherwise it stays as a `deleted` row, so another person's reply waiting in the queue isn't lost with it. A placeholder is shown only while a visible reply exists. Hidden comments keep their text so a moderator's decision can be reversed in the queue's "Hidden" filter.

**Rationale:** the queue is derived, so an item can't get out of step with its comment. No auto-hide from reports (clarification), so reports never change `state`.

## R8. Where moderators work

**Decision:** A `SnippetViewSet` for a proxy model `CommentForReview` in `/cms-admin/`, with no add or edit, filters by reason, bulk **Approve** and **Hide** via `SnippetBulkAction`, and a menu label carrying the open count. A custom permission `engagement.moderate_comment` is granted by migration to Reviewer, Admin and Super Admin; Content Editor doesn't get it.

**Rationale:** Reviewers already work in Wagtail, `videos/wagtail_hooks.py` proves customising `SnippetViewSet` **(code)**, slice 015's dashboard panels live there, and `/cms-admin/` already enforces staff 2FA. **To verify at T030:** the count in the menu label costs one indexed query per admin page; acceptable for staff-only pages.

**Alternatives:** Django admin (simple, but a second place for Reviewers).

## R9. Instructors' on-site tools and 2FA

**Decision:** Pin, Instructor answer and Hide are API actions on a comment, allowed to the course's linked instructors and to moderators, and need `accounts.policy.staff_admin_allowed(request).allowed` **(code)**. Failure answers 403 with code `staff_2fa_required`, and the UI links to the existing sign-in re-authentication. Instructors approve nothing: held comments belong to the queue, because Wagtail access for the Instructor role is still deferred (docs/04).

**Rationale:** docs/04's "RU own courses" without opening the CMS to instructors; constitution VI requires 2FA for staff.

## R10. Profanity matching

**Decision:** `engagement/profanity.py`, pure functions. Normalise: NFKC, casefold, remove zero-width characters, map common substitutions (`@→a 0→o 1→i 3→e $→s`), strip symbols inside words, join runs of single letters ("f u c k"), reduce a letter repeated 3 or more times to one. Tokenise with an explicit class that includes the Devanagari block, because Python's `\w` splits words at combining vowel signs. Match whole tokens or token sequences only. The list is one word or phrase per line in `SiteSettings.blocked_words`, with lines starting `#` as comments; a starter list is loaded by data migration from `engagement/data/starter_words.txt`. Editors extend the list themselves. Admins only.

**Rationale:** whole-token matching avoids the classic false positives ("class", "assess"), and the list is short enough to compile per post. Staying a plain text field is the simplest editable list (constitution VIII).

**Alternatives:** a third-party filter (weak Hindi coverage; another dependency); a word table (adds screens for no gain).

## R11. Rate limits

**Decision:** New DRF scopes: `comment_write` 5/min (create only), `comment_report` 10/hour, `like_write` 60/min. Edits, deletes and moderator actions use the existing `account_write` (30/min). CI settings raise `comment_write`, as they already do for sign-ups **(code: `settings/ci.py`)**. A 429 keeps the typed text in the form (FR-014).

## R12. Reading a discussion efficiently

**Decision:** Keyset (cursor) paging on `(created_at, id)`, so new comments can't shift pages, with a partial index on top-level visible comments. Replies: a `ROW_NUMBER() OVER (PARTITION BY parent)` query for the 3 earliest per parent on the page. Instructor names: one query per request. Hard limit of queries per list, asserted in tests. Visible means `state=visible AND author.is_active`. A purged author's comments are already removed or placeholders, so no other case exists.

**Rationale:** SC-007 at 1,000 comments, on one Postgres.

## R13. Double submission

**Decision:** On create, under a short transaction, look for the same author, target, parent and text within 60 s; if found, return it with 200 rather than 201.

**Alternatives:** an idempotency key (the mobile app could use it, but this also catches a human double press without client work).

## R14. Notifications

**Decision:** `transaction.on_commit` queues `engagement.notify_instructors(comment_id)`, which sets `notified_at` so an edit or re-approval never sends twice, then renders one bilingual `.txt` template per recipient and calls the existing `accounts.send_email` (5 retries) **(code)**. The link is `{WEB_BASE_URL}/{locale}{path}#comment-{id}`; the discussion loads that thread through `GET /comments/{id}/`, so it works however old the comment is.

**Rationale:** reuses tested mail code; a broker or SMTP failure can't fail a post (FR-025).

## R15. Audit

**Decision:** `auditlog.register(Comment, include_fields=["state", "is_pinned", "is_instructor_answer"])`, as `accounts/admin.py` does for users **(code)**. Comment text is never included, so erasing a comment truly erases it. Actor comes from auditlog's middleware.

## R16. Account deletion and export

**Decision:** Public reads require `author.is_active`, which hides a user's comments during the grace period and brings them back on cancellation. A `pre_delete` receiver on `User` applies the deletion rule from R7 to each comment, so both the purge and an admin delete are covered; `Comment.author` is `SET_NULL`, `Like` and `Report.reporter` are `CASCADE`. `accounts.privacy.export_payload` gains `engagement` (comments with text and state, likes, reports), `format_version` 3.

**Side effect, accepted:** deactivating an account in `/admin/` hides its comments, which is what a moderator wants for a persistent abuser.

## R17. Performance measurement

**Decision:** `just lcp-compare` covers `/`, `/hi`, `/courses`, `/hi/courses` **(code)**; CI's Lighthouse legs add the masterclass. Add a course and a lesson path to the script's page list via seed data, so SC-006 is measured on the pages this slice changes.

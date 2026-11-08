# Research: Video Q&A (Slice 007)

Decisions for this slice. They reuse the patterns proven in `specs/000-foundation/research.md`, 003 (pages, blocks resolved by the API) and 006 (engagement registry, queue in the CMS admin).

## R1. Where the code lives

- **Decision:** a new Django app `qa` holding `AnswersIndexPage`, `QuestionPage`, `QuestionSuggestion` and their API. Engagement gains a `question` kind in `engagement/targets.py`.
- **Rationale:** Questions have their own routes, queue and lifecycle; the 006 registry was built for this addition (006 FR-031).
- **Alternatives:** putting Questions in `courses` (mixes two page trees and grows an already large app); in `cms` (not CMS layout content).

## R2. A Question is a Wagtail page, not a snippet

- **Decision:** `QuestionPage` under a single `AnswersIndexPage` (slug `answers`, child of `HomePage`, one per language), like `CoursesIndexPage` (003 R2).
- **Rationale:** pages give drafts, the review workflow, scheduled publishing, revisions, headless preview, wagtail-localize translation and slug redirects for free. FR-002, FR-003 and User Story 1 scenario 4 need all of these.
- **Alternatives:** a translatable snippet: no workflow, preview or redirects without custom code.

## R3. Publishing needs a playable video

- **Decision:** `QuestionPageForm.clean` refuses `action-publish` when `video` is missing or `not video.is_playable`, reusing `courses.models.unready_reason`. The public queryset also requires a playable video, so scheduled publishing and workflows can't bypass it (as for lessons, 004 FR-016).
- **Rationale:** clarification Q4.

## R4. Word search (clarification Q1)

- **Decision:** PostgreSQL full-text search with the `simple` configuration over `title` (weight A) and `question` (weight B) of the page in the request's language, with a `SearchVector` built per query, ranked by `SearchRank`, then newest. Terms are `websearch_to_tsquery` with prefix matching on the last word. No new index this slice: a sequential rank over ≤ 2,000 short rows is a few milliseconds; a GIN index is added in 010 together with trigram.
- **Rationale:** `simple` doesn't stem, so Devanagari works as whole words, and English still matches exact words. Wagtail's database backend would index every page type and its ranking is harder to control. Boring and enough for the spec (FR-007, SC-004).
- **Alternatives:** Wagtail search (`wagtail.search.backends.database`): heavier index, less control. pgvector and trigram: slice 010.
- **Note for 010:** the search function is one selector (`qa/selectors.search`), so 010 replaces its body.

## R5. Related questions

- **Decision:** up to 4 public Questions in the same language, ordered by shared-tag count (desc), then same subject, then newest; excluding self. One query.
- **Rationale:** FR-008; meaning-based related content is 010.

## R6. Suggestion states

- **Decision:** `new → accepted → answered`, `new|accepted → declined`, `new → withdrawn` (by the Learner). `answered` is set automatically when a linked Question is first published (a `page_published` signal), never by hand. A declined suggestion may be reopened to `new` by staff.
- **Rationale:** FR-011, FR-013; reopening covers a mistaken decline without a separate undo.

## R7. Where staff work the suggestion queue

- **Decision:** a Wagtail `ModelViewSet` "Suggested questions" with a status filter, open-count menu badge, and actions accept, decline (form: reason, note, optional Question), reopen, "Create Question" (opens the Wagtail add-page view under `AnswersIndexPage` with title, question and subject prefilled and `source_suggestion` set). Like 006 R8, staff use one admin.
- **Rationale:** FR-012; the Wagtail admin already enforces the staff 2FA policy.
- **Permission:** new `qa.review_suggestion` granted by migration to Super Admin, Admin, Content Editor, Reviewer.

## R8. Asker credit (clarification Q2)

- **Decision:** `QuestionSuggestion.credit_consent` (default false). The page shows `asked_by` only when its `source_suggestion` has consent and the Learner's account is active; the name is computed at read time with `engagement.names.public_name`, so unticking or account deletion removes it at once. Editors can't type a free-text name.
- **Rationale:** DPDP, minors, and the 006 name format.

## R9. Answered email (clarification Q3)

- **Decision:** Celery task `qa.tasks.notify_answered(suggestion_id)` queued `on_commit` when a suggestion becomes `answered`; idempotent through `notified_at`; the Learner's `preferred_language` picks the template and the link's locale. Retries like 006 R14.

## R10. Suggestion limits and duplicates

- **Decision:** DRF scoped throttle `suggestion_write` = 3/day per user. A duplicate is the same normalised title (casefold, whitespace collapsed) from the same user within 10 minutes: return the existing one with 200.
- **Profanity:** `engagement.profanity.match` against the site list; matches are stored in `flagged_words` and shown in the queue. Suggestions are never public, so they aren't held (FR-015).

## R11. Engagement on Questions

- **Decision:** add `QUESTION = "question"` to `engagement/targets.py` (`resolve`, `of_comment`, `Target.course` returns None, `Target.path` is `/answers/{slug}`). Instructor notification and badge are skipped when `course` is None. `QuestionPage.allow_comments` (default true) in settings panels. Rows point at the English source page, as 006 R3.
- **Rationale:** FR-018 with no change to existing rows.

## R12. Block 8 Q&A highlights

- **Decision:** `QaHighlightsBlock(LibraryBlock)` resolved by the API like the course carousel (003 R14): `source` latest/manual, `limit` 3–6, `questions` page chooser list; it serialises `cards: QuestionCard[]`. The web block is a server component of plain links and thumbnails, no client JavaScript, page streams only.
- **Rationale:** FR-019, home JS budget.

## R13. Pages and caching

- **Decision:** `/[locale]/answers` and `/[locale]/answers/[question]` are ISR server pages using the existing revalidation signal (tag `cms`). Filters, sort, search and paging are search params: the list renders on the server per request for searches (`q` present) and from ISR otherwise. `/answers` leaves `upcoming-routes.ts`. The Question page uses the existing `VideoPlayer` facade (YouTube player for YouTube assets, PR #26), `LikeButton` and `DiscussionLoader`.
- **Rationale:** FR-009, SC-003. Search results are not cacheable per query and are cheap.

## R14. "Ask a question" and "My questions"

- **Decision:** `/[locale]/answers/ask` (client form, route-local, needs sign-in through the existing `?next=` round trip; a draft is kept in `sessionStorage` for that round trip only) and `/[locale]/me/questions` (client list). Both are excluded from ISR and from search engines (`noindex`).

## R15. Data export and deletion

- **Decision:** `accounts.privacy.export_payload` adds `questions` (suggestions with status and dates); `format_version` 4. Purge deletes the Learner's suggestions (CASCADE); a Question's `source_suggestion` is `SET_NULL`, so credit disappears.

## R16. Audit

- **Decision:** django-auditlog registers `QuestionSuggestion` (fields `status`, `decline_reason`, `question`, `credit_consent`), never the title or details. Page publishing is already in Wagtail's log and our audit hook.

## R17. Performance measurement

- **Decision:** `scripts/lcp-compare.sh` gains `/answers` and one Question page. CI Lighthouse adds both URLs; the home budget check stays as is with block 8 in the seeded home page.

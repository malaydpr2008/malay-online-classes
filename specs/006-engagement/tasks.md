# Tasks: Engagement (Slice 006)

**Input**: `specs/006-engagement/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [ ] T001 Create the `engagement` app (`apps/api/engagement/`, `tests/`, `conftest.py` clearing the cache) and register it, its throttle scopes (`comment_write` 5/min, `comment_report` 10/hour, `like_write` 60/min) in `apps/api/config/settings/base.py`, a raised `comment_write` in `settings/ci.py`, and its routes in `apps/api/config/urls.py`
- [ ] T002 [P] Extend the ESLint `no-restricted-imports` group in `apps/web/eslint.config.*` so `src/blocks/**` and `src/components/shell/**` can't import `@/components/engagement/*` or `@/lib/engagement/*`
- [ ] T003 [P] Add all en/hi strings from the plan's table to `apps/web/messages/en.json` and `hi.json` under `engagement`; create `apps/web/src/components/engagement/{labels.ts,server-labels.ts}` on the `progress` pattern

## Phase 2: Foundational (blocks all stories)

- [ ] T004 Use `/new-api-resource engagement Like`, then add `Comment`, `CommentForReview`, `Report` per `data-model.md` in `apps/api/engagement/models.py`, with all constraints, indexes and the `moderate_comment` permission; migration granting it to Reviewer, Admin, Super Admin
- [ ] T005 [P] Write `apps/api/engagement/tests/test_targets.py` and implement `apps/api/engagement/targets.py`: `(kind, key)` → English public page; registry for slice 007; `course_of(target)`; masterclass lesson refused; unpublished returns nothing
- [ ] T006 Add `post_delete` receivers for pages in `apps/api/engagement/signals.py`, removing likes and comments (R3), tested in `test_targets.py`
- [ ] T007 Fix `SiteSettings.like_threshold` (default 25, min 1, help text, data migration 10 → 25), add `premoderate_new_accounts`, `blocked_words` and their panels in `apps/api/cms/models.py`; remove `like_threshold` from `apps/api/cms/{api,serializers}.py` and update `cms/tests/test_site_api.py`
- [ ] T008 Add `CoursePage.allow_comments` with its settings panel and migration in `apps/api/courses/models.py`
- [ ] T009 Add `apps/api/engagement/management/commands/seed_engagement.py` (idempotent, refused in production, `--comments N`) and the `just seed-engagement` recipe
- [ ] T010 [P] Create `apps/web/src/lib/engagement/api.ts`, a generated-client wrapper over `@/lib/api`, after `just gen-client`

**Checkpoint**: models migrate, targets resolve, the threshold is right. Run `just verify --fast`.

## Phase 3: User Story 1 - Likes and the threshold (P1) 🎯 MVP

**Goal**: one like per user, and no count below the threshold anywhere. **Independent test**: 24 hidden, 25 shown, threshold change followed.

- [ ] T011 [P] [US1] Write `apps/api/engagement/tests/test_likes.py`: 24 → `null`, 25 → number on summary, like response, cards and details; threshold change; idempotent PUT and DELETE; shared across languages; anonymous 401; non-public 404; `like_write` scope
- [ ] T012 [US1] Implement `public_count()` and the cached threshold (cleared on settings save) in `apps/api/engagement/likes.py`
- [ ] T013 [US1] Add `GET /engagement/{kind}/{key}/`, `PUT`/`DELETE /me/likes/{kind}/{key}/` per the contract in `apps/api/engagement/{serializers,views,urls}.py`; `just gen-client`
- [ ] T014 [US1] Add `like_count` with one `GROUP BY` per list to `course_cards` and the serializers in `apps/api/courses/{api,serializers}.py`, with a query-count test
- [ ] T015 [US1] Build `LikeButton` in `apps/web/src/components/engagement/LikeButton.tsx`: fixed size, reserved count slot, `aria-pressed`, summary requested when idle, uses `window.mocSession`, Visitor round trip via sessionStorage as `SaveButton` does, last press wins across quick presses
- [ ] T016 [US1] Build `apps/web/src/components/courses/LikeCount.tsx` (plain markup, no state and no `server-only`: `MyLearning` renders cards in a client component), add it to `CourseCard.tsx`, and confirm the catalog's refresh interval is within FR-005's 1 hour (`courses/page.tsx` declares no `revalidate`)
- [ ] T017 [US1] Mount `LikeButton` on `apps/web/src/app/[locale]/courses/[course]/page.tsx`, `.../[lesson]/page.tsx` and `.../masterclass/[course]/page.tsx` (masterclass passes the course key)
- [ ] T018 [US1] Write `apps/web/e2e/engagement-likes.spec.ts`: seeded 24 and 25, like and unlike, two contexts, Hindi page shares state, Visitor round trip, axe

## Phase 4: User Story 2 - Reading and writing comments (P1) 🎯 MVP

**Goal**: anyone reads, Learners write. **Independent test**: Visitor reads; Learner posts, replies, edits, deletes.

- [ ] T019 [P] [US2] Write `apps/api/engagement/tests/test_names.py` and implement `apps/api/engagement/names.py` (R6)
- [ ] T020 [P] [US2] Write `apps/api/engagement/tests/test_comments_write.py`: edit window at 14:59 and 15:01, reply to a reply, 60 s duplicate, parent gone, length, control characters, closed comments, `comment_write` scope, delete with and without replies
- [ ] T021 [P] [US2] Write `apps/api/engagement/tests/test_comments_read.py`: anonymous list, order, keyset paging stable under new posts, 3 earliest replies, placeholders, field allow-list (no full name, email, avatar, IDs, flagged words), asserted query count, inactive authors hidden, deep link thread
- [ ] T022 [US2] Implement create, edit and delete in `apps/api/engagement/services.py` (visible path; holds arrive in T030) and reads in `apps/api/engagement/selectors.py` (keyset, window for replies, R12)
- [ ] T023 [US2] Add the comment and replies endpoints per the contract in `apps/api/engagement/{serializers,views,urls}.py`; `just gen-client`
- [ ] T024 [US2] Build `DiscussionLoader` (IntersectionObserver + `import()`, min-height placeholder, Retry, `commentsTab` trigger) and `Discussion`, `CommentItem`, `CommentForm` in `apps/web/src/components/engagement/`: plain text with `whitespace-pre-wrap`, counter near the limit, name notice, relative dates, edit and delete controls from `viewer`, `#comment-{id}` deep link, text kept on failure, focus and `aria-live` handling
- [ ] T025 [US2] Mount the discussion on course, lesson and masterclass pages; add the Comments tab to the lesson's mobile tabs (`tabCount` + 1) in `apps/web/src/app/[locale]/courses/[course]/[lesson]/page.tsx`; check that playback and the saved position are undisturbed
- [ ] T026 [US2] Write `apps/web/e2e/engagement-comments.spec.ts`: Visitor reads on all three pages in en and hi, post, reply to a reply, edit, delete with placeholder, 429 keeps text, closed comments, load failure doesn't affect the page, axe, keyboard-only post; a Vitest test that no route statically imports `Discussion`

## Phase 5: User Story 3 - Reports and moderation (P1) 🎯 MVP

**Goal**: reported and flagged comments reach a working queue. **Independent test**: report → queue → approve; listed word → held; Content Editor refused.

- [ ] T027 [P] [US3] Write `apps/api/engagement/tests/test_profanity.py` (flagged set and harmless set for SC-005) and implement `apps/api/engagement/profanity.py` (R10) with `data/starter_words.txt` and its data migration
- [ ] T028 [P] [US3] Write `apps/api/engagement/tests/test_reports.py`: once per user, not own, stays public, closed reports, `comment_report` scope
- [ ] T029 [P] [US3] Write `apps/api/engagement/tests/test_queue.py`, `test_permissions.py`, `test_audit.py`: membership, approve, hide, restore, two moderators, bulk, Content Editor refused, 2FA, no comment text in the audit log
- [ ] T030 [US3] Add holds to `services.py` (listed word, pre-moderation, recheck on edit) and held/hidden states for authors in `selectors.py`, with tests added to `test_comments_write.py`
- [ ] T031 [US3] Add report, approve, hide and restore services and `POST /comments/{id}/report/`; register auditlog per R15; `just gen-client`
- [ ] T032 [US3] Build the queue in `apps/api/engagement/wagtail_hooks.py`: `CommentForReview` `SnippetViewSet`, filters, columns, bulk and row actions, menu label with open count (R8)
- [ ] T033 [US3] Build `ReportDialog` and the "awaiting review" and "removed" states in `apps/web/src/components/engagement/`
- [ ] T034 [US3] Write `apps/web/e2e/engagement-moderation.spec.ts`: report → Reviewer's queue → approve; listed word held and invisible to a Visitor; hide removes it; axe on the dialog

## Phase 6: User Story 4 - Instructors (P2)

**Goal**: instructors are told and can act on their own courses. **Independent test**: email arrives; controls work on own course and fail on another.

- [ ] T035 [P] [US4] Write `apps/api/engagement/tests/test_instructor.py`: badge follows assignment, own course only, 2FA gate answers `staff_2fa_required`, one pin per content, hide clears a pin
- [ ] T036 [P] [US4] Write `apps/api/engagement/tests/test_notify.py`: one email, recipient's language, not to self, none while held, sent on approval, no resend on edit, broker failure doesn't fail the post, no linked account sends nothing
- [ ] T037 [US4] Add instructor checks in `apps/api/engagement/permissions.py` and pin, instructor-answer, hide endpoints; add `author.is_instructor` and `can_moderate` to reads; `just gen-client`
- [ ] T038 [US4] Implement `notify_instructors` in `apps/api/engagement/tasks.py` with `templates/engagement/email/new_comment_{subject,message}.txt` (R14), queued on commit from `services.py`
- [ ] T039 [US4] Build `ModeratorMenu`, badges and the pinned position in `apps/web/src/components/engagement/`, with the 2FA prompt linking to re-authentication
- [ ] T040 [US4] Write `apps/web/e2e/engagement-instructor.spec.ts`: email in Mailpit, reply with badge, pin, mark answer, hide, refused on another course

## Phase 7: Polish and cross-cutting

- [ ] T041 Add the `engagement` export section and `format_version` 3 in `apps/api/accounts/privacy.py`; `pre_delete` handling in `apps/api/engagement/privacy.py`; `apps/api/engagement/tests/test_privacy.py` (export, grace period hides, cancel restores, purge keeps others' replies); update `learning/tests/test_export.py`
- [ ] T042 [P] Add a course and a lesson path to `scripts/lcp-compare.sh` (R17)
- [ ] T043 [P] Update `docs/02-course-structure.md` § 6, `docs/03-domain-model.md`, `docs/04-roles-permissions.md`, `docs/06-cms-blocks.md` if needed, and add an "Engagement (slice 006)" section to `CLAUDE.md`
- [ ] T044 Run `/ui-review` on the discussion in both languages and themes, and review the Hindi strings
- [ ] T045 Measure the first comment page at 1,000 comments (`just seed-engagement --comments 1000`), and record it with JS sizes and the time to post a comment on a throttled phone profile (SC-004) in `specs/006-engagement/validation.md`
- [ ] T046 Run the quickstart demo in the dev stack, then `/slice-wrapup`

## Dependencies

- Phase 2 blocks everything. US1 needs only Phase 2. US2 needs Phase 2. US3 needs US2. US4 needs US2, and T037's hide reuses US3's service. Phase 7 follows the stories.
- After each story: `just verify --fast` (`just verify` when it has E2E), commit `feat: … (006 USx)`.

## Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001–005 | T007, T011–T018 |
| FR-006–010, FR-013 | T019–T026 |
| FR-011 | T019, T021 |
| FR-012 | T008, T020, T026 |
| FR-014 | T001, T011, T020, T028 |
| FR-015–022 | T027–T034, T007 |
| FR-023–025 | T035–T040 |
| FR-026 | T041 |
| FR-027 | T013, T023, T031, T037 |
| FR-028 | T003, T038, T044 |
| FR-029 | T018, T026, T034, T044 |
| FR-030 | T002, T024, T026, T042, T045 |
| FR-031 | T005 |

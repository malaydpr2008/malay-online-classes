# Tasks: Video Q&A (Slice 007)

**Input**: `specs/007-video-qa/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [ ] T001 Create the `qa` app (`apps/api/qa/`, `tests/`, `conftest.py` clearing the cache) and register it, its throttle scope (`suggestion_write` 3/day) in `apps/api/config/settings/base.py`, and its routes in `apps/api/config/urls.py`
- [ ] T002 [P] Extend the ESLint `no-restricted-imports` group in `apps/web/eslint.config.*` so `src/blocks/**` and `src/components/shell/**` can't import `@/components/qa/client/*` or `@/lib/qa/*`
- [ ] T003 [P] Add all en/hi strings from the plan's table to `apps/web/messages/en.json` and `hi.json` under `qa`; create `apps/web/src/components/qa/{labels.ts,server-labels.ts}` on the `engagement` pattern

## Phase 2: Foundational (blocks all stories)

- [ ] T004 Add `AnswersIndexPage`, `QuestionPage` (+ `QuestionPageForm`), `QuestionTag` per `data-model.md` in `apps/api/qa/models.py`; add `qa.AnswersIndexPage` to `HomePage.subpage_types` in `apps/api/cms/models.py`; migrations
- [ ] T005 Use `/new-api-resource qa QuestionSuggestion` to add `QuestionSuggestion` per `data-model.md` with indexes, the `review_suggestion` permission, and a migration granting it to Super Admin, Admin, Content Editor, Reviewer
- [ ] T006 [P] Write `apps/api/qa/tests/test_public.py` and implement `apps/api/qa/public.py`: `public_questions(language)` = live, locale, playable video
- [ ] T007 Add `apps/api/qa/site_setup.py`: create the Answers section in both languages (slug `answers`) and page permissions for groups as on `CoursesIndexPage`; wire it into the existing site setup command
- [ ] T008 Add `apps/api/qa/management/commands/seed_qa.py` (idempotent, refused in production, `--questions N`) and the `just seed-qa` recipe
- [ ] T009 [P] Create `apps/web/src/lib/qa/api.ts`, a generated-client wrapper over `@/lib/api`, after `just gen-client`

**Checkpoint**: models migrate, the Answers section exists in both languages. Run `just verify --fast`.

## Phase 3: User Story 1 - Publish a question with a video answer (P1) 🎯 MVP

**Goal**: staff publish; Visitors watch. **Independent test**: publish with a ready video in en and hi; refused while processing.

- [ ] T010 [P] [US1] Write `apps/api/qa/tests/test_publish.py`: ready video publishes; processing, failed or missing refused with the reason; Editor to review with the workflow on; Learner and Instructor have no admin access; unpublish → 404; slug ASCII; `related_page` only course or lesson
- [ ] T011 [US1] Implement `QuestionPageForm.clean` (R3, reusing `courses.models.unready_reason`) and panels (content, tags, related, settings `allow_comments`) in `apps/api/qa/models.py`
- [ ] T012 [US1] Implement `GET /questions/{slug}/` (`QuestionDetail` without `related`) in `apps/api/qa/{serializers,views,urls}.py`; old slugs 301; `just gen-client`
- [ ] T013 [US1] Add `apps/api/qa/signals.py`: publish, unpublish and delete of Questions call `cms.revalidate.schedule()`; test in `test_publish.py`
- [ ] T014 [US1] Build `apps/web/src/app/[locale]/answers/[question]/page.tsx` (ISR, metadata, `notFound`, fallback notice for untranslated) with the existing video player facade, question text, written answer through `BlockStream`, related course/lesson card, published date
- [ ] T015 [US1] Write `apps/web/e2e/qa-publish.spec.ts`: seeded Question plays in en and hi, related card, axe both themes

## Phase 4: User Story 3 - Suggestion queue (P1) 🎯 MVP

**Goal**: a suggestion goes New → Answered. **Independent test**: submit, accept, create, publish, see Answered; decline with link.

- [ ] T016 [P] [US3] Write `apps/api/qa/tests/test_suggestions.py`: lengths, cleaning, duplicate within 10 min, throttle 3/day, withdraw only from new, PATCH only `credit_consent`, other users' ids 404, profanity flagged not held, `no-store`
- [ ] T017 [US3] Implement `submit`, `withdraw`, `set_credit` in `apps/api/qa/services.py` and the `/me/question-suggestions/` endpoints per the contract; `just gen-client`
- [ ] T018 [P] [US3] Write `apps/api/qa/tests/test_queue.py`: accept, decline needs reason, reopen, refused transitions 409, concurrent decision, Editor and Reviewer allowed, Learner refused, 2FA, audit without text
- [ ] T019 [US3] Implement `accept`, `decline`, `reopen` services and the Wagtail "Suggested questions" viewset with status filter, open-count badge and action views in `apps/api/qa/{wagtail_hooks,admin_views}.py`; register auditlog fields (R16)
- [ ] T020 [US3] Add "Create Question" from a suggestion: Wagtail add-page view under the Answers section with title, question and subject prefilled and `source_suggestion` set; test in `test_queue.py`
- [ ] T021 [P] [US3] Write `apps/api/qa/tests/test_answered.py`: first publish marks answered once; email once in the Learner's language; no email on decline; broker failure doesn't fail publishing; unpublished answer hides the link
- [ ] T022 [US3] Implement `mark_answered` on `page_published` in `apps/api/qa/signals.py` and `notify_answered` with templates `apps/api/qa/templates/qa/email/answered_{subject,message}.txt` (en, hi) in `apps/api/qa/tasks.py`
- [ ] T023 [P] [US3] Write `apps/api/qa/tests/test_credit.py` and implement `asked_by` in the detail serializer (R8)
- [ ] T024 [US3] Build `apps/web/src/app/[locale]/answers/ask/page.tsx` with `components/qa/client/SuggestionForm.tsx`: sign-in round trip with sessionStorage draft, counters, subject select, credit checkbox showing the Learner's public name, 429 keeps text, `noindex`
- [ ] T025 [US3] Build `apps/web/src/app/[locale]/me/questions/page.tsx` with `components/qa/client/MySuggestions.tsx`: statuses, reason, note, link, withdraw, credit toggle; add the link to the `/me` navigation
- [ ] T026 [US3] Write `apps/web/e2e/qa-suggestion.spec.ts`: Learner submits → Editor accepts and creates → Reviewer publishes → Learner sees Answered and the link; decline path; axe; keyboard-only submission

## Phase 5: User Story 2 - Browse and find answers (P1)

**Goal**: list, filter, sort, search, related. **Independent test**: 30 Questions, filters and search in en and hi.

- [ ] T027 [P] [US2] Write `apps/api/qa/tests/test_list.py`: newest order, 12 per page, subject and tag filters, facets, liked sort with hidden counts below threshold, English and Devanagari search ranked, empty results, unknown slugs empty, bounded queries, timing at 2,000
- [ ] T028 [US2] Implement list, facets and `search` (R4) in `apps/api/qa/selectors.py` and `GET /questions/` per the contract; `just gen-client`
- [ ] T029 [P] [US2] Implement `related` (R5) in `apps/api/qa/selectors.py`, add it to the detail response, test in `test_list.py`
- [ ] T030 [US2] Build `apps/web/src/app/[locale]/answers/page.tsx` (ISR; dynamic when `q` is present) with `components/qa/{QuestionCard,QuestionFilters,SearchBox}.tsx` as server markup: link chips, GET search form, "Load more" as a link, empty states with "Ask a question"; add `RelatedQuestions` to the detail page; remove `/answers` from `apps/web/src/config/upcoming-routes.ts`
- [ ] T031 [US2] Write `apps/web/e2e/qa-browse.spec.ts`: filter, sort, search en and hi, load more, shareable URL, nav link and mobile tab, axe

## Phase 6: User Story 4 - Likes and discussion on answers (P2)

**Goal**: 006 rules on Questions. **Independent test**: threshold, comment, report into queue.

- [ ] T032 [P] [US4] Extend `apps/api/engagement/tests/test_targets.py` for `question` and parametrise the like-threshold and comment tests over it; add "no instructor email" to `test_notify.py`
- [ ] T033 [US4] Add the `question` kind to `apps/api/engagement/targets.py` (course None, path `/answers/{slug}`), skip instructor badge and email when there's no course in `engagement/{services,tasks}.py`, show "Question" in the moderation queue context; `post_delete` cleanup covers `QuestionPage`
- [ ] T034 [US4] Add `like_count` to `QuestionCard` with one grouped query per list in `apps/api/qa/selectors.py`; mount `LikeButton` and `DiscussionLoader` on the Question page; `LikeCount` on `QuestionCard`
- [ ] T035 [US4] Write `apps/web/e2e/qa-engagement.spec.ts`: like, comment, reply, report appears in "Comments to review", shared across en and hi

## Phase 7: User Story 5 - Block 8 Q&A highlights (P2)

**Goal**: highlights on CMS pages. **Independent test**: latest and manual in both languages; home budget holds.

- [ ] T036 [US5] Use `/new-cms-block QaHighlights` to add `apps/api/cms/blocks/qa_highlights.py` (R12) to the page stream (not lessons) and `apps/web/src/blocks/QaHighlightsBlock.tsx` (server component) with registry, fixtures and `/dev/blocks` entry
- [ ] T037 [P] [US5] Write tests in `apps/api/cms/tests/test_blocks.py` (latest, manual, 3–6, unpublished skipped, language, empty) and a Vitest render test (renders nothing when empty)
- [ ] T038 [US5] Add block 8 to the seeded home page in `seed_qa` and confirm revalidation on Question publish refreshes it

## Phase 8: Polish and cross-cutting

- [ ] T039 [P] Write `apps/api/qa/tests/test_privacy.py` and add the `questions` export section (`format_version` 4) and purge behaviour in `apps/api/qa/privacy.py` and `apps/api/accounts/privacy.py`
- [ ] T040 [P] Add `/answers` and one seeded Question page to `scripts/lcp-compare.sh` and the Lighthouse CI URL list
- [ ] T041 [P] Vitest guard: `SuggestionForm` and `MySuggestions` are imported only by their routes
- [ ] T042 Update docs: `docs/02-course-structure.md` § 7 "As built", `docs/03-domain-model.md`, `docs/04-roles-permissions.md` (Q&A section), `docs/05-information-architecture.md` (`/answers/ask`, `/me/questions`), `docs/06-cms-blocks.md` (status: block 8), `CLAUDE.md` if a new recipe
- [ ] T043 `/ui-review /answers`, a Question page, `/answers/ask`, `/me/questions` in both languages and themes; fix findings
- [ ] T044 Measure list and search at 2,000 Questions (`just seed-qa --questions 2000`, SC-004), JS sizes of the new routes, the time for an Editor to create a Question with an existing video (SC-001) and for a Learner to submit a suggestion on a throttled phone profile (SC-005); record in `specs/007-video-qa/validation.md`
- [ ] T045 Run the quickstart demo in the dev stack, then `/slice-wrapup`

## Dependencies

- Phase 2 blocks everything. US1 needs Phase 2. US3 needs US1 (a Question to publish). US2 needs US1. US4 needs US1 and touches `engagement`. US5 needs US1 and `QuestionCard` from US2. Phase 8 follows the stories.
- US3 comes before US2 because it holds the second half of the acceptance criterion.
- After each story: `just verify --fast` (`just verify` when it has E2E), commit `feat: … (007 USx)`.

## Requirement coverage

| Requirements | Tasks |
|---|---|
| FR-001–005 | T004, T010–T014 |
| FR-006–009 | T027–T031, T034, T040 |
| FR-010–017 | T005, T016–T026 |
| FR-018 | T032–T035 |
| FR-019 | T036–T038 |
| FR-020 | T039 |
| FR-021 | T012, T017, T028 |
| FR-022 | T003, T022, T043 |
| FR-023 | T015, T026, T031, T035, T043 |
| FR-024 | T018, T019 |
| SC-001, SC-004, SC-005 | T044 |
| SC-002 | T026 |
| SC-003 | T040, T044 |
| SC-006 | T032 |

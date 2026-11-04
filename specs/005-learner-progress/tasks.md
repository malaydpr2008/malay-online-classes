# Tasks: Learner Progress (Slice 005)

**Input**: `specs/005-learner-progress/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Create the `learning` app (`apps/api/learning/{__init__,apps,models,services,progress,serializers,views,urls,signals,tasks}.py`, `tests/`) and register it, the `/api/v1/me/` routes and throttle scopes `progress_write: 60/min`, `progress_merge: 20/hour` in `apps/api/config/settings/base.py` and the URL config
- [X] T002 [P] Add an ESLint `no-restricted-imports` rule in `apps/web/eslint.config.*` so `src/blocks/**` and `src/components/shell/**` can't import `@/components/progress/*` (plan, Performance budgets)
- [X] T003 [P] Add all en/hi strings from the plan's table to `apps/web/messages/en.json` and `hi.json`; add the `learning` namespace to `AuthMessages`/`LocaleDocument.tsx` scoping only where the route needs it, then run `just i18n-check`

## Phase 2: Foundational (blocks all stories)

- [X] T004 Use `/new-api-resource learning LessonProgress`: model per `data-model.md`: `position` PositiveIntegerField default 0; `percent` PositiveSmallIntegerField default 0, check `percent BETWEEN 0 AND 100`; `completed_at` null; `last_touched_at`; `created_at` auto; FK `lesson` → English `LessonPage` CASCADE; FK `user` CASCADE; unique `(user, lesson)`; index `(user, -last_touched_at)`, in `apps/api/learning/models.py` and a migration
- [X] T005 Add `key` to course card, course detail, lesson ref, lesson detail and path detail serializers, and `auto_complete_at` (video 90, article 95, resource null) to lesson detail, in `apps/api/courses/serializers.py`; update tests in `apps/api/courses/tests/`; run `just gen-client`
- [X] T006 Add `public_lesson_by_key(key)` (English source + public rule, 60 s cache per key, research R4) to `apps/api/courses/public.py`, with a test in `apps/api/courses/tests/test_public.py`
- [X] T007 Move the session request into the shell script as promise `window.mocSession` in `apps/web/src/components/shell/enhance-script.ts`; make `apps/web/src/components/shell/AccountMenu.tsx` read it; extend `apps/web/e2e/shell.spec.ts` to assert exactly one `/me/session/` request per load
- [X] T008 Add `data-course-key` / `data-progress-label` to `apps/web/src/components/courses/CourseCard.tsx`, and `data-lesson-key` plus a fixed-size hidden tick slot with "Completed" text to `LessonRow` in `apps/web/src/components/courses/Curriculum.tsx`, with the CSS for `[data-done]` in the global stylesheet; confirm no visual change
- [X] T009 Add `moc:video-state {state, time, duration}` and `moc:video-resume {time}` to `apps/web/src/components/video/events.ts`; dispatch state from `Player.tsx`; make `VideoStage.tsx` pass a resume time to the player's `start` prop on press, with `?t=` winning (research R7, R8)
- [X] T010 Create `apps/web/src/lib/progress/api.ts`: generated-client wrapper over `@/lib/api`, including a `keepalive` send helper with the CSRF header

**Checkpoint**: keys are public, the session is shared, the player emits state. Home JS unchanged or smaller.

## Phase 3: User Story 1 - Resume on any device (P1) 🎯 MVP

**Goal**: a Learner's position follows them across devices. **Independent test**: two sessions, one user, video and article, resume within 15 s.

- [X] T011 [P] [US1] Write `apps/api/learning/tests/test_report.py`: position follows latest, percent only rises, video percent computed from duration when known (R5), range validation (percentage 0–100, position ≥ 0), 404 for non-public, concurrent reports on one row, position past the end of a shortened video clamps
- [X] T012 [P] [US1] Write `apps/api/learning/tests/test_permissions.py`: anonymous 401; another user's data unreachable; `progress_write` throttle scope applied
- [X] T013 [US1] Implement `report()` in `apps/api/learning/services.py` (row lock, insert retry, rules from `data-model.md`)
- [X] T014 [US1] Implement `course_progress()` (batched; `total`, `completed`, `percent`, `resume`, `last_touched_at`, `status`, FR-012, FR-021) in `apps/api/learning/progress.py`, with `apps/api/learning/tests/test_derivation.py` including a query-count assertion
- [X] T015 [US1] Add `PUT /me/progress/lessons/{lesson_key}/` and `GET /me/progress/courses/{course_key}/` in `apps/api/learning/{serializers,views,urls}.py` per `contracts/progress-api.md`; run `just gen-client`
- [X] T016 [US1] Build `LessonTracker` in `apps/web/src/components/progress/LessonTracker.tsx` (15 s while playing; pause, end, `visibilitychange: hidden`, `pagehide`; keepalive; retry newest; first-touch rules; 30 s short-video rule; article depth at most every 15 s; one-screen 5 s rule), with a fake-timer Vitest test proving at most one report per 15 s
- [X] T017 [US1] Build `ResumeNotice` (reserved-height slot; "Resuming from mm:ss · Start over"; completed or last 5% starts from the beginning; article "Continue reading" button) in `apps/web/src/components/progress/ResumeNotice.tsx`
- [X] T018 [US1] Build `ResumeCta` (Start learning / Resume lesson X) in `apps/web/src/components/progress/ResumeCta.tsx`
- [X] T019 [US1] Mount tracker, notice and CTA in `apps/web/src/app/[locale]/courses/[course]/[lesson]/page.tsx`, `courses/[course]/page.tsx` and the masterclass route
- [X] T020 [US1] Write `apps/web/e2e/progress-resume.spec.ts`: two contexts one user, self-hosted and YouTube, article, `?t=` wins, completed restarts, a saved position past the end of a replaced video starts from the beginning, trailers report nothing, request count during playback (SC-001, SC-005)

## Phase 4: User Story 2 - Completion and course progress (P1) 🎯 MVP

**Goal**: lessons complete by the server's rules; course progress is visible. **Independent test**: thresholds, ticks, Mark complete and undo, countdown.

- [X] T021 [P] [US2] Write `apps/api/learning/tests/test_completion.py`: 89/90 video, 94/95 article, resource never automatic, undo resets percent to 0 and can complete again, completed date unchanged on rewatch, en/hi share one record, new lessons reopen a course, unpublished lessons don't count (SC-003)
- [X] T022 [US2] Add completion to `report()` and `POST`/`DELETE /me/progress/lessons/{lesson_key}/complete/` (throttle `account_write`) in `apps/api/learning/{services,views,urls}.py`; run `just gen-client`
- [X] T023 [US2] Build `CompleteButton` (real toggle, Mark complete / Completed: undo) in `apps/web/src/components/progress/CompleteButton.tsx` and add it to the lesson footer and masterclass page
- [X] T024 [US2] Build `CourseProgressLayer` (sets `data-done` on `[data-lesson-key]`, shows "{completed} of {total}") in `apps/web/src/components/progress/CourseProgressLayer.tsx`; mount on course and lesson pages; update immediately when a lesson completes
- [X] T025 [US2] Build `NextCountdown` (5 s after `ended`, Cancel by mouse/keyboard/touch, `aria-live="polite"`, reduced motion, autoplay flag in `sessionStorage`, none on the last lesson) in `apps/web/src/components/progress/NextCountdown.tsx`; honour the flag in `VideoStage.tsx`
- [X] T026 [US2] Write `apps/web/e2e/progress-complete.spec.ts`: automatic completion, ticks and progress, undo, language switch, countdown and cancel by keyboard, axe on footer and countdown in both themes and languages

## Phase 5: User Story 3 - Anonymous progress merges at sign-in (P2)

**Goal**: Visitors' on-device progress moves to their account. **Independent test**: all four merge scenarios in SC-002.

- [X] T027 [P] [US3] Write `apps/api/learning/tests/test_merge.py`: rules from FR-017, idempotent repeat, invalid/non-public skipped with others kept, 500 cap, future dates clamped, throttle scope
- [X] T028 [US3] Implement `merge()` and `POST /me/progress/merge/` in `apps/api/learning/{services,views,urls}.py`; run `just gen-client`
- [X] T029 [P] [US3] Build the device store (`moc-progress`, v1, 500 cap oldest first, corrupt-data recovery, storage-unavailable safe, thresholds from `auto_complete_at`) in `apps/web/src/lib/progress/local.ts` with `local.test.ts`
- [X] T030 [US3] Make `LessonTracker`, `ResumeNotice`, `ResumeCta`, `CompleteButton` and `CourseProgressLayer` use the store when `mocSession` resolves to no user, on course and lesson pages only (clarification 2)
- [X] T031 [US3] Build the dismissible `SignInNote` in `apps/web/src/components/progress/SignInNote.tsx`; mount on course and lesson pages for Visitors with local progress
- [X] T032 [US3] Add the merge step to `apps/web/src/components/shell/enhance-script.ts` (signed-in + non-empty key → ensure CSRF cookie, POST, remove key on 2xx or 400; keep it and retry on next load otherwise)
- [X] T033 [US3] Write `apps/web/e2e/progress-merge.spec.ts`: sign-up, sign-in with overlap, interrupted then retried, mocked social, sign-out shows no account progress, Visitor's requests contain no progress calls

## Phase 6: User Story 4 - My Learning and "Continue learning" (P2)

**Goal**: stored progress brings Learners back. **Independent test**: sections, row, rings, path; Visitor sees no row or ring.

- [X] T034 [P] [US4] Write `apps/api/learning/tests/test_learning_lists.py`: section membership, order, paging, unpublished left out and returning, continue max 6 and no completed courses, path `continue`
- [X] T035 [US4] Add `GET /me/learning/continue/`, `/me/learning/courses/`, `/me/learning/paths/`, `/me/learning/paths/{path_key}/` (returning `next_course`) and `GET /me/progress/courses/?keys=` (max 48) in `apps/api/learning/{serializers,views,urls}.py`; run `just gen-client`
- [X] T036 [US4] Build `MyLearning` (In progress, Completed, Saved placeholder wired in US5, Paths; empty states; paging) in `apps/web/src/components/progress/MyLearning.tsx` and replace the placeholder in `apps/web/src/app/[locale]/me/learning/page.tsx`
- [X] T037 [US4] Use `/new-cms-block ContinueLearning`: block #34 in `apps/api/cms/blocks/continue_learning.py` and `apps/web/src/blocks/ContinueLearning.tsx` (server-only: hidden section, `data-enhance`, `<template>`), registry, gallery, `docs/06-cms-blocks.md`, and home seed position per `docs/05`; confirm how `seed_cms` treats an existing home page
- [X] T038 [US4] Add `continue-learning` (fill, reveal, `moc-continue` hint and pre-paint reserved height, R9) and rings (collect keys, batch, absolute `conic-gradient`, R10) to `apps/web/src/components/shell/enhance-script.ts`, signed-in only; record the added size; add a Vitest test that every path in the script exists in `packages/api-client/schema.yml`
- [X] T039 [US4] Render the row in the unfiltered catalog via `apps/web/src/components/courses/CatalogBrowser.tsx`
- [X] T040 [US4] Build `PathProgress` (per-course progress, Continue path; Learners only) in `apps/web/src/components/progress/PathProgress.tsx`; mount on the path route
- [X] T041 [P] [US4] Add `learners_started` (PositiveIntegerField default 0, `editable=False`, never serialized) to `CoursePage` with a migration in `apps/api/courses/`; add the daily `learning.refresh_course_counts` task in `apps/api/learning/tasks.py` and beat entry in `config/settings/base.py`; test distinct users in `apps/api/learning/tests/test_counts.py`
- [X] T042 [US4] Add sort `most_watched` (`["-learners_started", *recommended]`) to `apps/api/courses/catalog.py`, `views.py` and `serializers.py`, and the option to `CatalogBrowser.tsx`; test the order and the count's absence in `apps/api/courses/tests/test_catalog.py`; run `just gen-client`
- [X] T043 [US4] Write `apps/web/e2e/progress-learning.spec.ts`: sections, empty states, row and rings, path page, Most watched, Visitor with local data sees no row or ring, axe on My Learning; `/ui-review /me/learning`

## Phase 7: User Story 5 - Save for later (P3)

**Goal**: Learners save courses and lessons. **Independent test**: toggle, second device, Visitor round trip.

- [X] T044 [P] [US5] Use `/new-api-resource learning Bookmark`: `content_type` FK limited to `CoursePage`/`LessonPage`, `object_id` PositiveBigIntegerField, `created_at` auto, unique `(user, content_type, object_id)`, index `(user, -created_at)`; `post_delete` cleanup in `apps/api/learning/signals.py`; tests in `apps/api/learning/tests/test_bookmarks.py`
- [X] T045 [US5] Add `GET /me/bookmarks/`, `PUT`/`DELETE /me/bookmarks/{type}/{key}/` and `saved`, `saved_lessons` in `CourseProgressDetail` in `apps/api/learning/{serializers,views,urls}.py`; run `just gen-client`
- [X] T046 [US5] Build `SaveButton` (`aria-pressed`, optimistic with rollback and message, Visitor pending-save via `sessionStorage` per R13) in `apps/web/src/components/progress/SaveButton.tsx`; mount on course, lesson and masterclass pages; wire Saved into `MyLearning.tsx`
- [X] T047 [US5] Write `apps/web/e2e/progress-save.spec.ts`: toggle, two contexts, double press, Visitor round trip, axe

## Phase 8: Polish & cross-cutting

- [X] T048 Add the `learning` section and `format_version: 2` to `apps/api/accounts/privacy.py`; extend `apps/api/accounts/tests/test_privacy.py` for export contents and purge leaving nothing (FR-027, SC-008)
- [X] T049 [P] Write `scripts/progress-load.py` (stdlib, threads, seeded users, 15 s reports, latency sampling, R12); add a `just` recipe
- [X] T050 Write `docs/adr/0010-personal-data-on-cached-pages.md` (shell script, session promise, Visitor mirror; research R1, R2, R6); check the seeded privacy text in `apps/api/cms/seed_content.py` mentions on-device storage; update `docs/02-course-structure.md` § 5, `docs/03-domain-model.md` and `CLAUDE.md` (new "Progress (slice 005)" section: shell session promise, `components/progress` import rule, keys, public rule for personal data)
- [ ] T051 Run `specs/005-learner-progress/quickstart.md` and the measured-once items (SC-004 signed-in CLS, SC-005, SC-006); `/ui-review` on lesson and course pages; refine Hindi strings
- [ ] T052 Run `/slice-wrapup`: converge, `just verify`, CI, `validation.md` (SC-001…SC-008, budgets, shell script size), set slice 005 ✅ in `docs/08-slice-roadmap.md`, PR, merge on green

## Dependencies

```text
Setup → Foundational → US1 → US2 → US3 → US4 → US5 → Polish
```

- **US2** extends `report()` and needs the course derivation from US1.
- **US3** needs the tracker and the completion UI (US1, US2), which it switches to the device store.
- **US4** needs `course_progress()` (US1); T041 can start any time after T004.
- **US5** only needs Phase 2 and `MyLearning.tsx` (T036) for the Saved section; the API can be built in parallel with US3 or US4.

### Parallel examples

```text
Phase 1: T002 ∥ T003
US1:     T011 ∥ T012 → T013 → T014 → T015 → T016 → T017, T018 → T019 → T020
US3:     T027 ∥ T029 → T028 → T030 → T031, T032 → T033
US4:     T034 ∥ T041 → T035 → T036, T037 → T038 → T039, T040, T042 → T043
```

## Implementation strategy

1. **MVP** = Setup + Foundational + US1 + US2: resume across devices, with completion. The first roadmap acceptance criterion is met.
2. US3 meets the second acceptance criterion. Then US4 and US5, each demoable.
3. After each story: `just verify --fast` (and `just verify` when it has E2E), commit `feat: … (005 USx)`, continue to the next story.

## Notes

- Deferred by design: likes, comments and the Comments tab (006); Share and share at current time (008); search (010); per-learner staff reports (later); home-server timing of SC-006 (014).
- Watch the home JS after T007 and T038. Anything above 153,600 B fails the slice.

## Phase 9: Convergence

- [X] T053 Keep the page's language in the sign-in return link of `SaveButton.tsx` and `SignInNote.tsx` per FR-018, FR-026 (partial)
- [X] T054 Show course progress in the mobile Curriculum tab of the lesson page per FR-013 (partial)
- [X] T055 Disable `SaveButton` until the session is known, so a Visitor's early press can't reach the API per FR-026 (partial)
- [X] T056 Don't report a short video at first play in `LessonTracker.tsx` per Edge Cases: very short videos (contradicts)
- [X] T057 Test the row-creation retry in `apps/api/learning/tests/test_report.py` per T011 (partial)
- [X] T058 Test that trailers and embeds report nothing in `apps/web/e2e/progress-resume.spec.ts` per T020 and Edge Cases (partial)
- [X] T059 Test that a Visitor gets no gap from block #34 in `apps/web/e2e/progress-merge.spec.ts` per FR-022 (partial)

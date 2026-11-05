# Implementation Plan: Learner Progress (Slice 005)

**Branch**: `005-learner-progress` | **Date**: 2026-11-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/005-learner-progress/spec.md`

## Summary

Learners resume lessons on any device, lessons complete by server-decided rules, Visitors' on-device progress merges at sign-in, and My Learning, "Continue learning", rings, Save and the Most watched sort bring people back.

A new `learning` Django app holds `LessonProgress` and `Bookmark`. Public pages stay ISR and identical for everyone: personal data is layered on after load. Because the home page has only **961 B of JS budget left**, home and catalog personal work runs in the existing shell script (outside the JS budget), and course, lesson and account pages use route-local client components.

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Celery, Wagtail 8.1; Next.js 16, next-intl. **No new dependencies.**

**Storage**: PostgreSQL (hub DB `malay_online_classes_db`): two new tables, one new `CoursePage` column. Redis: throttles and the 60 s public-lesson cache. Browser localStorage and sessionStorage on the device.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI

**Target Platform**: Docker on Windows dev PC; home Ubuntu server (i7-4770K, 32 GB) later

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: 200 concurrent viewers ≈ 13 durable writes/s, page response times unaffected. At most one report per 15 s during playback.

**Constraints**: home JS ≤ 153,600 B (now 152,639 B); LCP ≤ 2.0 s; CLS ≤ 0.1; no client components in blocks; public pages stay ISR.

**Scale/Scope**: 5 user stories, 31 functional requirements, 1 new app, about 13 endpoints, 1 new block, 1 beat task

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | Every capability is an endpoint ([contract](contracts/progress-api.md)) through the generated client. Rules are in `learning.services`; `auto_complete_at` comes from the API. The shell script's plain `fetch` and the Visitor's display-only mirror use the two exceptions added in constitution 1.1.0 | ✅ |
| II. Vertical slices | Spec Kit flow; branch and spec folder match; demoable in the dev stack | ✅ |
| III. Test-first | Completion, merge and derivation tests written with the code; every story has API and E2E acceptance tests (table below) | ✅ |
| IV. Bilingual, structured | All strings en + hi (table below); block #34 has one matching component | ✅ |
| V. Premium, accessible, fast | Tokens only; axe on all new UI; budgets section below | ✅ |
| VI. Secure, private | Own data only; export and purge included; no per-learner staff view; no anonymous data on the server | ✅ |
| VII. Self-hosted | No new services or containers; one new beat task | ✅ |
| VIII. Simplicity | Direct DB writes; no new table for counts; no new dependencies | ✅ |
| IX. Automate | `/new-api-resource`, `/new-cms-block`; `scripts/progress-load.py` is reusable | ✅ |

Post-design re-check: no new violations.

## Project Structure

### Documentation

```text
specs/005-learner-progress/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/progress-api.md
├── checklists/requirements.md
└── validation.md          (at wrap-up)
```

### Source Code

```text
apps/api/
├── learning/                  # NEW: models, services (report, merge), progress (derivation),
│                              # serializers, views, urls, signals, tasks, tests/
├── courses/{catalog,serializers,views}.py   # key, auto_complete_at, most_watched
├── courses/models.py + migration            # learners_started
├── cms/blocks/continue_learning.py          # block #34
├── accounts/privacy.py                      # export section
└── config/settings/base.py                  # app, throttles, beat task

apps/web/src/
├── components/shell/enhance-script.ts       # mocSession, continue-learning, rings, merge
├── components/shell/AccountMenu.tsx         # reads mocSession
├── components/progress/                     # NEW, route-local only:
│   ├── LessonTracker · ResumeNotice · CompleteButton · NextCountdown
│   ├── CourseProgressLayer · ResumeCta · SaveButton · SignInNote · PathProgress
│   └── MyLearning (sections, empty states)
├── components/video/{Player,VideoStage,events}  # moc:video-state, moc:video-resume
├── components/courses/{CourseCard,Curriculum,CatalogBrowser}  # data attributes, tick slot, sort option
├── blocks/ContinueLearning.tsx              # block #34 (server only)
├── lib/progress/{api,local}.ts              # @/lib/api wrapper; device store
└── app/[locale]/me/learning/page.tsx        # replaces the placeholder

apps/web/e2e/progress-*.spec.ts · scripts/progress-load.py · docs/{02,03,06,08}, CLAUDE.md
```

**Structure Decision**: a new `learning` app rather than extending `courses`: progress is personal data with its own privacy and export rules, and `courses` serves only public content through `courses.public`. `learning` imports `courses.public`, never the reverse (`learners_started` is written by `learning`).

## Performance budgets

| Budget | How it holds |
|---|---|
| Home JS ≤ 153,600 B | No new shell or block client code. `AccountMenu` loses its fetch, so it should shrink. `components/progress/` is imported only by non-CMS routes. CI decides; an ESLint `no-restricted-imports` rule stops `blocks/` and `components/shell/` importing it |
| CLS ≤ 0.1 | Visitors: nothing is added. Rings are absolutely positioned. Ticks use a fixed slot. Resume, Complete and Save have reserved sizes. Row height is reserved by a hint for returning Learners (R9) |
| LCP ≤ 2.0 s | LCP remains server-rendered text and images. Personal fetches start after the inline script and don't block |
| Shell script size | It ships in every page's HTML. Added code targets ≤ 2.5 KB minified; size is recorded in `validation.md`. All enhancement is skipped for Visitors after `mocSession` resolves |
| Server | 60 s cache for the public check, short transactions, daily count task. Verified by SC-006 |

## en/hi strings

Namespace `learning`, plus additions to `lesson` and `course`. `just i18n-check` enforces both. Hindi is a first draft, to be reviewed with `/ui-review`.

| Key | English | Hindi |
|---|---|---|
| `lesson.resumingFrom` | Resuming from {time} | {time} से जारी |
| `lesson.startOver` | Start over | शुरू से देखें |
| `lesson.continueReading` | Continue reading | पढ़ना जारी रखें |
| `lesson.markComplete` | Mark complete | पूरा हुआ चिह्नित करें |
| `lesson.completedUndo` | Completed: undo | पूरा हुआ: वापस लें |
| `lesson.nextIn` | Next lesson in {seconds} s | {seconds} सेकंड में अगला पाठ |
| `lesson.cancelNext` | Cancel | रद्द करें |
| `lesson.completed` | Completed | पूरा हुआ |
| `course.resumeLesson` | Resume {lesson} | {lesson} जारी रखें |
| `course.progress` | {completed} of {total} lessons complete | {total} में से {completed} पाठ पूरे |
| `course.percentComplete` | {percent}% complete | {percent}% पूरा |
| `course.save` / `course.saved` | Save / Saved | सहेजें / सहेजा गया |
| `course.saveFailed` | Couldn't save. Please try again. | सहेजा नहीं जा सका। कृपया फिर कोशिश करें। |
| `course.sortMostWatched` | Most watched | सबसे ज़्यादा देखे गए |
| `learning.continueLearning` | Continue learning | सीखना जारी रखें |
| `learning.inProgress` | In progress | जारी |
| `learning.completedSection` | Completed | पूरे हुए |
| `learning.savedSection` | Saved | सहेजे गए |
| `learning.paths` | Paths | लर्निंग पाथ |
| `learning.continuePath` | Continue path | पाथ जारी रखें |
| `learning.nextLesson` | Next: {lesson} | अगला: {lesson} |
| `learning.empty.inProgress` | Courses you start will appear here. | आप जो कोर्स शुरू करेंगे, वे यहाँ दिखेंगे। |
| `learning.empty.completed` | Courses you finish will appear here. | आप जो कोर्स पूरे करेंगे, वे यहाँ दिखेंगे। |
| `learning.empty.saved` | Press Save on a course or lesson to keep it here. | किसी कोर्स या पाठ पर "सहेजें" दबाएँ, वह यहाँ रहेगा। |
| `learning.empty.paths` | Learning paths you start will appear here. | आप जो लर्निंग पाथ शुरू करेंगे, वे यहाँ दिखेंगे। |
| `learning.browseCourses` | Browse courses | कोर्स देखें |
| `learning.signInNote` + `learning.signIn` (link) | Your progress is only on this device. Sign in to keep it on all your devices | आपकी प्रगति सिर्फ़ इस डिवाइस पर है। सभी डिवाइस पर रखने के लिए साइन इन करें |

## Tests that prove each acceptance criterion

| Criterion | Tests |
|---|---|
| **Roadmap: resume across devices** / US1 / SC-001 | `e2e/progress-resume.spec.ts`: two browser contexts, one user (self-hosted and YouTube, article, `?t=` wins, completed restarts) |
| US2 / SC-003 | `learning/tests/test_completion.py`: 89/90, 94/95, resource never automatic, undo, sticky date, en/hi share a record, new lessons reopen a course. `e2e/progress-complete.spec.ts`: ticks, countdown and cancel by keyboard |
| **Roadmap: anonymous merge** / US3 / SC-002 | `learning/tests/test_merge.py`: rules, idempotent, invalid and non-public skipped, 500 cap, clamped dates. `e2e/progress-merge.spec.ts`: sign-up, sign-in with overlap, interrupted then retried, social (mocked), sign-out shows nothing. Vitest `lib/progress/local.test.ts`: cap, corrupt data |
| US4 | `learning/tests/test_derivation.py` (status, resume, unpublished left out, query counts). `e2e/progress-learning.spec.ts`: sections, empty states, row, rings, path; Visitor with local data sees no row or ring |
| US5 | `learning/tests/test_bookmarks.py`. `e2e/progress-save.spec.ts`: toggle, two contexts, Visitor round trip |
| FR-005, privacy | `learning/tests/test_permissions.py`: anonymous 401, other users' data unreachable, non-public 404, ranges, throttle scope |
| FR-024a | `courses/tests/test_catalog.py`: sort order; count absent from responses. `learning/tests/test_counts.py`: distinct users |
| FR-027 / SC-008 | `accounts/tests/test_privacy.py`: export section; purge leaves nothing |
| FR-030 / SC-004 | CI Lighthouse and JS budget; manual signed-in CLS in `validation.md` |
| SC-005 | `e2e/progress-resume.spec.ts` counts requests over simulated playback; Vitest fake-timer test of `LessonTracker` |
| SC-006 | `scripts/progress-load.py`, recorded once |
| SC-007 | axe in `e2e/account-a11y.spec.ts` and the new specs: both themes and languages |
| Shell script paths | Vitest: paths in `enhance-script.ts` exist in `schema.yml` |

## Complexity Tracking

| Exception | Why needed | Simpler alternative rejected because |
|---|---|---|
| Completion rules also run on the Visitor's device (constitution I, exception b) | Visitors have no server record but must see ticks and resume. Thresholds come from the API (`auto_complete_at`), and the server re-decides everything at merge | Server records for anonymous users: needs an anonymous identity, against FR-015 and privacy by default |
| Personal features inside the shell script, not React (constitution I, exception a; ADR-0010) | Only way to keep home JS inside the 961 B left (R1) | A client component lands in the home entry chunk, even via `dynamic()` |

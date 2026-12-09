# Quickstart: validate No lost content (Slice 018d)

Dev VM, dev stack up (`sudo hc-dev exec malay-online-classes -- just dev-up`), seeds run (`just seed`, `seed-courses`,
`seed-videos`, `seed-qa`, `seed-blog`).

## 1 · One-language content (US1, US2)

1. `just seed-courses --hindi-only` (new, dev/CI only): publishes a Hindi-only standard page `/hindi-sample`, a
   Hindi-only subject `kala` holding a Hindi-only course `hindi-sample-course` (1 chapter, 2 lessons) and a bilingual
   course `mixed-sample` whose Hindi version has one more lesson (`hindi-only-lesson`, in the middle), and (with
   `seed-qa`) a Hindi-only Question `hindi-sample-question`; plus an English-only standard page `/english-sample` with
   no Hindi. (The samples have their own subject and level "intermediate", so the demo courses' counts and reading
   order, which other E2E tests check, stay as they were; implementation note, 2026-12-08.)
2. Open in both locales and check the notice, `lang`, badge and canonical:
   `/hindi-sample`, `/hi/hindi-sample`, `/courses/hindi-sample-course`, one of its lessons, `/answers`,
   `/answers/hindi-sample-question`, `/courses/mixed-sample` (Hindi-only lesson listed with the badge in its place),
   `/english-sample` and `/hi/english-sample`.
3. Catalog, subject page, search (`hindi sample` and a Hindi word), `/sitemaps/courses.xml` (`hreflang` hi only).
4. Sign in as a Learner: like the Hindi-only course's lesson, comment on the Question, finish a lesson; the course
   ring and "Continue learning" show it.
5. In `/cms-admin/`, create an English page with slug `hindi-sample` beside it: the slug is refused (clash).

Expected: nothing answers "No page at this path"; every list shows each item once.

## 2 · Preview (US3)

In `/cms-admin/`, for each of: courses section, course, masterclass, chapter, lesson (video and text), Answers
section, Question, article, standard page: change the title in the draft, open the preview panel → the draft title in
the type's real layout under the preview banner, no like/comment/progress controls. Then open an old preview URL
(token > `CMS_PREVIEW_MAX_AGE`) → "This preview has expired"; force a builder error (dev: a lesson whose video was
deleted mid-edit) → "This preview couldn't be shown", one log line in `just logs api`.

## 3 · Guard (US4)

`just test -k no_lost_content` passes. Temporarily change `qa.public.public_questions()` back to English-only →
the guard fails naming `questions_list` and `hi`. Revert.

## 4 · Checks

`just verify --fast` while iterating, `just verify` at the end; `just language-load` before (on `main`) and after,
recorded in `validation.md` (SC-004); CI Lighthouse and JS budget on the PR (`full-ci`).

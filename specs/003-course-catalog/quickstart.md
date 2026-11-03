# Quickstart: Course Structure & Catalog (Slice 003)

Validation guide for the slice acceptance ("an admin creates a 3-chapter text course in admin and it is
browsable, filterable and readable in both languages"). Shapes: [contracts/](contracts/); model:
[data-model.md](data-model.md).

## Prerequisites
- Dev stack up: `just dev-up`, `just migrate`, `just seed-cms`, `just seed-courses`.
- A staff account with the Admin role and TOTP (`manage.py grant_role`, `just totp <secret>`).

## 1 · Seeded content (fast check)
1. Open `http://127.0.0.1:8080/courses` → Featured row, Learning paths row, one row per subject.
2. `/hi/courses` → same rows, Hindi labels and content.
3. API: `curl "http://127.0.0.1:8080/api/v1/courses/?format=text&locale=hi"` → the seeded text course, `facets`.

## 2 · Author a 3-chapter text course (SC-001, SC-002 — time it)
1. `/cms-admin/` → Snippets → Subjects: add "Mathematics" (if not seeded); Tags: "board-exam"; Instructors: one.
2. Pages → Courses → Add child page → Course: format Text, subject, tag, level, content language, cover + alt,
   short description, 4 outcomes, about, FAQ (2 items), one course resource (PDF).
3. Add 3 chapters; in each add 2 article lessons (rich text with h2/h3, a callout, a code and a math block in
   chapter 2, a table in chapter 3); add 1 resource lesson with a worksheet to chapter 3.
4. Publish the lessons, chapters and course (or "Publish" with descendants from the course's action menu).
5. Translate: course → Translate → Hindi (wagtail-localize), translate all segments, publish; repeat for chapters
   and lessons (or "Translate subtree").
Expected: the course appears in `/courses` within 10 s; lesson count 7, total duration = sum of reading times.

## 3 · Browse and filter (US3)
1. `/courses?subject=mathematics&format=text` → grid with the new course, result count, checked filters.
2. Copy the URL into a private window → identical results (SC-003).
3. Add `&level=advanced` (no match) → empty state with "Clear filters".
4. Disable JavaScript → change a filter, press Apply → same URL behaviour.
5. `/subjects/mathematics` and `/hi/subjects/mathematics` → intro + courses.

## 4 · Read (US2)
1. `/courses/{slug}` → hero, outcomes, curriculum (chapter 1 expanded), about, instructor, resources, FAQ.
2. Start learning → lesson 1; Next through all 7 lessons; the last links back to the course.
3. TOC jumps, progress bar fills while scrolling, font size A/A+/A++ survives a reload.
4. `/hi/courses/{slug}/{lesson}` → Hindi content, `lang="hi"`, Devanagari line-height ≥ 1.75.
5. View source of the landing → `Course` and `FAQPage` JSON-LD.

## 5 · Learning path (US4)
Snippets → Learning paths → add 3 courses with a note on the second → Publish → `/paths`, `/paths/{slug}`, and the
path appears on each course's landing page.

## 6 · Redirects (US6)
Change a published lesson's slug → Publish → open the old URL in `/` and `/hi/` → 308 to the new URL.
Settings → Redirects lists it (Admin only).

## 7 · Automated checks
- `just verify --fast` while iterating; `just verify` before pushing (E2E: `e2e/courses-*.spec.ts`).
- CI Lighthouse matrix includes `/courses` and `/hi/courses` (gates) and one course landing (advisory).
Record results in [validation.md](validation.md).

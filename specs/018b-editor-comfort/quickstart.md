# Quickstart: validating Editor comfort (Slice 018b)

Prerequisites: the dev VM running (`sudo hc-dev start`, `sudo hc-dev hub up`), the dev stack up
(`sudo hc-dev exec malay-online-classes -- just dev-up`), seeds loaded (`just seed-cms`, `just seed-courses`,
`just seed-blog`, `just seed-qa`). E2E and pictures run from the host against the VM's CI stack.

## 1 · Links into the admin (US1)
1. Sign in as the seeded Admin (`just totp <secret>` for the second step). On `/`, open the avatar menu: "Admin
   workspace" is listed; it opens `/cms-admin/`.
2. Open `/courses/algebra-basics` and `/hi/blog/<a Hindi article>`: the "Edit this page" pill shows bottom-left and opens
   the course's and the Hindi article's editor.
3. Sign in as the seeded Writer: no pill on a course; the pill shows on their own article.
4. Sign in as a Learner, then sign out: no menu item, no pill; the network panel shows no `edit-link` request.
Automated: `e2e/staff-links.spec.ts`.

## 2 · Hindi copies (US2)
1. In `/cms-admin/` → Blog → Authors, add "Test Author" (English). The Hindi listing shows it at once.
2. Blog → "New article (Hindi)": choose "Test Author" and any English-created category; save a draft.
3. Backfill: `just manage ensure_translations` → `created 0 copies` on seeded data; on a database with an English-only
   tag (create one with the signal disconnected in a test), it creates one, then 0 on a second run.
Automated: `core/tests/test_translations.py`, `e2e/admin-picker-help.spec.ts` (chooser step).

## 3 · Block picker help (US3)
1. Edit any standard page, press "+": hover "Hero", "Section", "Feature grid": a sentence and a picture each.
2. Inside a Section column, an article body and a lesson body: the same.
3. `just verify --fast` passes; delete one picture locally and `just test` names the block.
4. Retake pictures: `just block-shots`, then `git status` lists changed `.jpg` files only for blocks that changed.

## 4 · Slugs (US4)
1. New Hindi article titled "पढ़ने की आदत कैसे बनाएँ", leave the slug alone, save draft: slug
   `padhne-ki-aadat-kaise-banaen`.
2. New standard page "Python के लिए शुरुआत": `python-ke-liye-shuruaat`. Create a second one: `…-2`.
3. New tag "गणित": slug `ganit` filled while typing/at save.
Automated: `core/tests/test_transliterate.py` (sample list), form tests per model.

## 5 · Page types (US5)
"Add child page" under the home page lists each type with its sentence. Automated: `cms/tests/test_picker_help.py`.

## 6 · Budgets
`just verify` (home JS unchanged), CI Lighthouse on the PR with `full-ci` (home JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s);
`node scripts/home-js.mjs` before/after recorded in `validation.md`.

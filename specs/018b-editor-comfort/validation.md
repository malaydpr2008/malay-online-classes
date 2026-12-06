# Validation Record: Editor comfort (Slice 018b)

## Summary: success criteria (2026-12-06)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 one click into the admin | from any CMS-managed page an Admin reaches the dashboard or that page's editor in one click | Menu item and pill: E2E `staff-links.spec.ts` (Admin opens a course's editor from the pill; Hindi catalog shows the Hindi pill; menu item links `/cms-admin/`). Every route that draws one admin page renders `EditMark` (catch-all incl. home and institute pages, catalog, course, masterclass, lesson, answers, Question, blog, article, donate); payload ids tested in `core/tests/test_page_ids.py`. Who may edit what: `accounts/tests/test_edit_link.py` | ✅ (E2E on the PR's `full-ci` run) |
| SC-002 no links for others | 0 pages show a link to Learners, Students, Visitors, staff without admin access | Unit `staff-links.test.ts` (no request, no DOM change for a visitor or `can_admin: false`); `test_session.py` parametrised roles (Front Desk, Instructor, Student, a Learner → `can_admin` false); E2E sweeps two routes of five groups in en and hi as Visitor and Learner (no pill, no menu item, 0 edit-link requests); a Writer gets 404 and no pill on a course | ✅ |
| SC-003 budgets | home JS no increase; CLS ≤ 0.1, LCP ≤ 2.0 s | Home JS identical to `main` (below); the pill is `position: fixed` and starts hidden (no layout shift). Lighthouse gates on the PR's `full-ci` run | ✅ |
| SC-004 help everywhere | 100 % of picker blocks and page types described, 100 % of blocks pictured | `cms/tests/test_picker_help.py`: every child of the 9 library streams (37 blocks; `saved_block` allow-listed, it shows the saved block's name) has a sentence ≤ 120 chars, `get_description()`, `is_previewable` and a picture; no stale entries; the preview view returns the picture; all 14 page types have a `page_description`. 37 pictures, 368 KB, largest 17.7 KB | ✅ |
| SC-005 Hindi article choices | author and category made in English choosable at once in a new Hindi article | `core/tests/test_translations.py` (admin create view for every kind → copy at once, audit-logged; backfill counts; skips taken slugs); E2E `admin-picker-help.spec.ts` (creates an author and a category, both offered in a new Hindi article); production: `setup_site` runs the backfill on deploy (`test_setup_site.py`) | ✅ (production check after deploy: owner) |
| SC-006 no slug typed | Hindi-titled items save as drafts with a readable slug | `core/tests/test_slugs.py` (6 page types × empty and admin-proposed slug; typed slugs kept; taken → `-2`; reserved skipped; published slug kept; 5 snippet kinds; Devanagari typed slug gets the page message); `blog/tests/test_forms.py` (a Hindi article saved through the admin twice → `padhne-ki-aadat-kaise-banaen-2`, `-3`); spelling reference `test_transliterate.py` (25 samples) | ✅ |
| SC-007 no picture on public pages | 0 requests to block pictures from public pages | Pictures are referenced only by the admin's preview template; E2E counts requests on `/about` after visiting the admin | ✅ |

## Budgets

- Home JS, measured side by side on 2026-12-06 (T001, T024): the branch's CI stack (`just shots-up`) and `main`'s
  web image (`00353c9e`, same build args, beside the same API), `node scripts/home-js.mjs` (gzip of every
  `<script src>`): **main 189,334 B, branch 189,334 B (8 scripts each), identical** for `/` and `/hi`. The staff
  links are server HTML and the inline shell script, so no script file changed. (This script's gzip is not
  Lighthouse's transfer size, which CI gates at 153,600 B; only the comparison counts here.)
- `main` CI run 47650517045 (`00353c9e`, docs only): Lighthouse `hi` (performance 0.85) and `catalog-hi` (0.78,
  LCP 3,087 ms simulated) failed the 0.9 score gate; no code changed since the green run 47625186630, so this is
  runner timing. The failed jobs were rerun on 2026-12-06 and passed (run green, so `main` stays deployable).

## Tests

- `just verify --fast` (dev VM, 2026-12-06, the committed tree): API **1,980 passed**, 10 skipped (pytest, 47 min);
  web **57 files passed** (Vitest); ruff, mypy (580 files), ESLint, Prettier, i18n (en = hi keys), gate parity.
  The contract step then failed only because the regenerated client was not yet committed; after the commits
  `just gen-client` leaves no diff.
- New suites: `core/tests/test_translations.py`, `test_seed_copies.py`, `test_page_ids.py`, `test_slugs.py`,
  `test_transliterate.py`; `accounts/tests/test_edit_link.py`; `cms/tests/test_picker_help.py`; web
  `staff-links.test.ts`; E2E `staff-links.spec.ts`, `admin-picker-help.spec.ts` (run on GitHub: the dev VM has no
  browsers and the host has no Docker for `grant_role`).

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | `can_admin`, `page_id` and the edit-link endpoint are in OpenAPI; the shell script's paths are checked against the schema (`progress-shell.test.ts`); the web never decides who may edit |
| II. Vertical slices | specify → clarify (3 owner answers) → plan → tasks → analyze (C1, I1, G1, A1 applied) → implement (5 stories) → converge (no gaps) |
| III. Test-first | Each story has API tests; completeness tests fail on a missing sentence, picture or page description |
| IV. Bilingual, structured | Staff labels in en and hi; Hindi snippet copies; Hindi titles get readable slugs |
| V. Premium, accessible, fast | Kit button for the pill (min 44 px, keyboard link); no new client JS; pictures never on public pages |
| VI. Secure, private | 404 for every refusal, throttled, `no-store`; the admin's 2FA policy unchanged; copies audit-logged |
| VII. Self-hosted | No new service or origin; pictures are static files of the API |
| VIII. Simplicity | Wagtail's hook, `copy_for_translation`, `page_description`, block `meta`; ~110 lines of transliteration instead of a dependency |
| IX. Automate | `ensure_translations` in `setup_site`; `just shots-up` + `just block-shots`; `new-cms-block` skill updated |

## Quickstart results per story

| Story | Result |
|---|---|
| US2 Hindi copies | ✅ admin create of all 7 kinds makes the copy; backfill idempotent; seeds keep their Hindi |
| US1 Staff links | ✅ menu item and pill for Admin; Writer only on own article; none for others |
| US4 Slugs | ✅ Hindi titles and names give readable slugs; typed slugs kept |
| US3 Picker help | ✅ 37 sentences and pictures; Section pictured by its 3-column example; Continue learning by a sample learner's row (the tool answers its two API calls) |
| US5 Page types | ✅ 14 descriptions |

## Known issues and decisions

- **"yojna", not "yojana"**: the medial-vowel rule that gives "padhne" also gives "yojna" (the usual URL spelling);
  the task's sample was changed. A final "a" is kept after र/य/व clusters (chitra, satya), dropped otherwise (film).
- **Who sees the links**: anyone with Wagtail's `access_admin` (Admin, Content Editor, Reviewer, Writer), not
  `is_staff`; the session field is `can_admin`.
- **Staff labels** are a server-only `staff` namespace, not `common` (no client bundle carries them).
- **`just block-shots` runs on the host** against `just shots-up` in the dev VM (`CI_BIND=0.0.0.0`; CI keeps
  127.0.0.1). Shooting inside the whole gallery took ~3 min per block, so the tool keeps one example per load
  (7.3 min for all).
- **Visual review (T047)** of the pill was not done with screenshots: staff sign-in needs `grant_role` through
  Docker, which the host lacks. The pill uses the kit's outline button on `bg-surface`; overlap with the WhatsApp
  button is checked by E2E. Owner: look at it after deploy.
- **Caught by the PR's first `full-ci` run:** the staff menu item first sat in a server-rendered `<template>`. A
  browser moves a template's children into `template.content`, so React's hydration missed them (error #418) and
  re-rendered every page in the browser, undoing the shell script (theme, text size, dismissed bars): 17 E2E tests
  and Lighthouse `blog-hi` failed. The item now sits in a hidden `<div>`; a probe of `/`, `/courses`, `/dev/ui`,
  `/about` on the production build shows 0 page errors and the stored theme applied. Unit tests ran the script in
  jsdom, which doesn't hydrate React, so they could not see it.
- **Local E2E from the host** (`just shots-up` now also opens Mailpit and allows the VM's host name): the new specs
  pass (6/6) and the specs that failed in CI pass (60/62); the 2 left are copy buttons, which stay hidden on
  `http://10.30.0.2` because the clipboard API needs a secure origin (CI uses 127.0.0.1).

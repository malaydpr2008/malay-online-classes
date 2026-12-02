# Validation Record: Site-wide Visual Refresh (Slice 016a)

## Summary: success criteria (2026-12-02)

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 Owner approvals | Preview approved before pages; a review per group; final sign-off | Preview **approved** 2026-12-02; all 5 page-group galleries **approved** 2026-12-03 (§ Owner reviews) | ✅ |
| SC-002 `/ui-review` on every route | 100% of routes, en/hi, light/dark, 360/1280 | 39 route views captured at 360 and 1280 px in en/hi × light/dark and reviewed (§ Route review) | ✅ |
| SC-003 budgets | Home JS ≤ 153,600 B (target ≤ 152,824 B), LCP ≤ 2.0 s, CLS ≤ 0.1 | Local advisory home JS **189,323 B**, below the US1 build and within 82 B of the 016 note (§ Budgets). CI Lighthouse: § CI | ⏳ CI |
| SC-004 AA contrast | 0 failures | `tokens-contrast.test.ts`: 197 checks over 4 palettes (22 new kit pairs per palette), 0 failures | ✅ |
| SC-005 one component per element | no ad-hoc copies | One `CourseCard` (guard); 0 colour literals outside tokens except 7 explained (QR, theme-color); raw form controls only in the kit plus 5 explained (player sliders, theme radios, share start-at, bot trap, photo picker); hand-styled buttons moved onto `buttonClasses` (convergence T053–T054) | ✅ |
| SC-006 no behaviour change | all existing tests pass | `just verify`: unit **607**, E2E **614 passed, 0 failed** (Chromium + mobile WebKit). Test edits were selectors only (§ Test changes) | ✅ |
| SC-007 axe | 0 violations on every route, both themes | `ui-a11y.spec.ts`: **132 views** (33 routes × en/hi × light/dark), 0 violations, no clipped Hindi kit text; `ui-preview.spec.ts` 4/4; forced-colours check | ✅ |

**Test totals:** web Vitest **607** (new: `ui-kit.test.tsx`, `ui-kit-guard.test.ts`, `ui-tokens-guard.test.ts`,
`ui-preview-gate.test.tsx`, extended `tokens-contrast.test.ts`). E2E: full suite **614 passed** in `just verify`; new
specs `ui-preview`, `ui-states`, `ui-a11y` (132 views + forced colours). API untouched (`git diff main -- apps/api
packages/api-client`: 0 lines).

## Constitution re-check (after implementation)

| Principle | Result |
|---|---|
| I. API-first | No API or client change; no rule re-implemented in the UI (like threshold, comment visibility, UTM, progress unchanged) |
| II. Vertical slices | specify → clarify (3 Owner answers) → plan → tasks → analyze → implement (6 stories) → converge (6 tasks) |
| III. Test-first | Guards and kit tests written before the pages moved; each story verified with its E2E specs on the CI stack |
| IV. Bilingual, structured | Every new string in en + hi (`just i18n-check`); Devanagari checked at every kit size (sweep: no clipping) |
| V. Premium, accessible, fast | One kit on tokens; AA test; axe 0 on every route; home JS lower than before the button rewrite; error.tsx dropped for the budget |
| VI. Secure, private | No new data or origins; `/dev/ui` only in dev/CI builds; screenshots use seeded demo data and are not committed |
| VII. Self-hosted | No CDN, font or image service; drawings are inline SVG |
| VIII. Simplicity | No new dependency (no `cva`, `tailwind-merge`, Radix); native `<dialog>`/`popover` |
| IX. Automate | `just ui-shots <group>`; guard tests instead of manual checks |

**PASS** (CI green on PR #65; Owner approved every gallery 2026-12-03).

## Owner reviews

| Group | Sent | Owner's verdict | Changes made |
|---|---|---|---|
| preview (US1) | 2026-12-02 (gallery of `/dev/ui`, en/hi × light/dark × 360/1280) | **approved** 2026-12-02 | centred heading alignment and in-card progress ring fixed before sending |
| home-shell (US2) | 2026-12-02 (gallery: home, About, Contact, Privacy, Menu, account menu) | **approved** 2026-12-03 | footer cleared the phone tab bar |
| learning (US3) | 2026-12-02 (gallery: catalog, subject, paths, course, masterclass, lessons, My Learning) | **approved** 2026-12-03 | designed cover fallback |
| engage (US4) | 2026-12-02 (gallery: Answers, a video answer, ask, My questions, search dialog and results, Donate, I donated) | **approved** 2026-12-03 | search-dialog shot retaken with a real query |
| account (US5) | 2026-12-02 (gallery: login, signup, verify, reset, error, profile, security, privacy) | **approved** 2026-12-03 | — |
| states (US6) | 2026-12-02 (gallery: empty My Learning, empty search, empty catalog, loading, not-found) | **approved** 2026-12-03 | one empty message on `/search` (was shown twice) |

## Route review (`/ui-review`)

Method: every route was captured by `just ui-shots` at 360 and 1280 px in en/hi × light/dark (8 views each) and
reviewed against `.claude/skills/ui-review/SKILL.md`. The automated items (tokens only, AA, axe, Hindi clipping,
tap targets ≥ 44 px on kit controls, no raw controls, one course card) are enforced by tests on every view. The
visual items (rhythm, radius, shadows, hierarchy, Devanagari line height) were checked on the screenshots; findings
are in the "fixed" column. ✅ = passed in all four language/theme views.

| Route (also `/hi`) | Views | axe (4) | Fixed during review |
|---|---|---|---|
| `/dev/ui`, `/dev/blocks` | ✅ | ✅ | centred heading, ring in card |
| `/`, Menu, account menu | ✅ | ✅ | footer under tab bar; Hindi sign-in wrap; avatar name (2.5.3) |
| `/about`, `/contact`, `/legal/privacy` | ✅ | ✅ | fallback notice as info notice |
| `/courses`, filtered, `/subjects/mathematics` | ✅ | ✅ | empty state, kit filters |
| `/paths`, `/paths/first-steps` | ✅ | ✅ | — |
| `/courses/algebra-basics`, `/masterclass/thinking-with-shapes` | ✅ | ✅ | — |
| lesson (text), lesson (video) | ✅ | ✅ | known issue: footer shift on comment arrival (below) |
| `/me/learning` (with progress, empty) | ✅ | ✅ | skeletons, drawn empty states |
| `/answers`, `/answers/demo-q01`, `/answers/ask`, `/me/questions` | ✅ | ✅ | — |
| search dialog, `/search?q=…`, empty search | ✅ | ✅ | duplicate empty message |
| `/donate`, `/donate/tell-us` | ✅ | ✅ | — |
| `/auth/login`, `/signup`, `/verify`, `/reset`, `/error` | ✅ | ✅ | — |
| `/me`, `/me/security`, `/me/privacy` | ✅ | ✅ | — |
| `/no-such-page` (static bilingual 404) | ✅ | ✅ | saffron "404" text (≈2.1:1) replaced by the drawing |

Not screenshotted (need provider or preview tokens): `/auth/callback`, `/cms-preview`, `/embed/video/{token}`; their
existing E2E specs pass.

## Budgets

| Measure | Base | This slice | Where |
|---|---|---|---|
| Home JS (CI, Lighthouse) | 152,824 B (2026-11-30, `ea68271`) | see § CI | CI |
| Home JS (local gzip, `scripts/home-js.mjs`, advisory) | 189,241 B (016 note) | US1 189,874 B → **US2 onward 189,323 B**; with `error.tsx` 190,636 B (dropped) | CI stack on the dev PC |

## Test changes (selectors only)

- `shell.spec.ts`: "covered content" now checks the real requirement (last footer item above the tab bar) instead of
  `main`'s padding, which never protected the footer.
- `courses-catalog.spec.ts`: "No courses" heading lookup made `exact` (the new empty state's heading also contains it).

## Decisions and known issues

- **Fixed after merge (2026-12-03, branch `fix/lesson-comments-shift`): comments arriving pushed the footer.** Measured on
  `/courses/algebra-basics/what-is-a-variable` at 1280×800: one shift of **0.16**, with or without a delayed comments
  request, all from the `<footer>`. The skeleton phase adds no shift (`ui-states.spec.ts` asserts 0 before arrival);
  the comments' length is unknown until they load. Very likely present since slice 006 (not re-measured on `main`).
  Lighthouse's CLS budget covers home and catalog, not lessons. A fix needs the comment count before load (e.g. a
  server-rendered count reserving height): proposed as a follow-up, not part of this restyle.
  **Fix:** the loader, the loading skeleton and the loaded discussion now share one shape
  (`engagement/DiscussionSkeleton.tsx`: a 44 px action slot and a body that reserves the drawn empty state's
  height). The section was 160 px (heading only) → 225 px (skeleton) → 356 px (sign-in link and empty state); it is
  now 357 px throughout. Measured at 1280×800 with the section jumped into view: no comments **0.16 → 0**; 3 comments
  0.0024. Scrolling down normally (wheel steps of 60–250 px, desktop and phone): **0** even with 20 comments, because
  they arrive before the footer is reached. Remaining: jumping straight to a long discussion (20 comments: 0.17–0.39)
  still pushes what is below, since its length is unknown until it loads; a link to one comment scrolls anyway.
  `ui-states.spec.ts` now asserts total shift < 0.01 through the empty discussion's arrival.
- **No `app/[locale]/error.tsx` (R9):** measured +1,313 B home JS (189,323 → 190,636 B, one extra script) because
  the boundary and its messages join every page. Dropped; the router's static 502/503/504 page got the new look
  (error drawing, kit buttons) instead. The not-found pages stay static and bilingual (Next 16 only server-renders a
  404 that reads no request data), now with the signpost drawing and a Courses link.
- **Account menu name (WCAG 2.5.3):** the axe sweep found the avatar button named "Account menu" while showing the
  initials (pre-existing); the name is now sr-only text and the initials are aria-hidden.
- **Shell client components never import the kit** (guard in `ui-kit-guard.test.ts`): the server `Header` computes
  kit classes and passes strings, because importing `ui/button` from `AccountMenu` shipped every variant to every page
  (+633 B measured in US1).
- **Tab bar clearance moved to the footer:** `main`'s bottom padding never protected the footer, whose last links sat
  under the phone tab bar.
- **Search open time (slice 010 SC-005):** one failure (open > 1 s) while two E2E workers ran beside the stack on the
  dev PC; three solo reruns: medians 804 / 809 / 837 ms (010 measured 843 ms). Results 411–496 ms (< 500 ms).
- **Two load-only failures after convergence, not reproducible:** search open 1,078 ms with two workers beside the
  stack (solo: 700–776 ms, three runs × three samples); `progress-complete` "footer and countdown pass axe" once on
  mobile WebKit (then 21/21 with `--repeat-each=3`), most likely axe reading a button mid-transition. CI decides.
- **Home JS after convergence:** 189,339 B local (+16 B vs US2, from the kit button's new toggle classes).
- **No contrast numbers on `/dev/ui`:** the production-style build can't read `tokens.css` at runtime; contrast is
  enforced by `tokens-contrast.test.ts` instead.
- **Focus:** the kit relies on the site-wide `:focus-visible` outline (`globals.css`); `ui-kit.test.tsx` fails if a
  kit component suppresses it.
- **Checkbox and radio** keep the native mark coloured with `accent-color`; the switch is a styled checkbox with
  `role="switch"`. Toggle buttons (Like, Save, Complete) show their pressed state through `aria-pressed`.
- **Player chrome** (`components/video/*` menus and marker list) keeps its always-dark video styling; the buttons
  around the player use the kit's `onVideo` variant.
- **Strings:** pages reuse their own namespaces; only the keys `/dev/ui` reads were kept (convergence T057).
- **Commit note:** part of US4 landed in the US3 commit (`67e4f39`); `351e4cc` completes it.

## CI

PR #65 (`full-ci`), first full run `46924325841` (2026-12-02):

- **Green:** Web (lint, types, unit, i18n, build), API, Contract, and **all 11 Lighthouse legs** (en, hi,
  catalog-en/hi, catalog-search, course-landing, video-lesson, masterclass, answers, question, search): home JS
  ≤ 153,600 B, LCP ≤ 2.0 s with real throttling, CLS ≤ 0.1 asserted by the jobs.
- **Red: 3 axe tests per E2E shard** (`courses-reader` landing/reader, `ytsync-lesson`, `video-player`, and
  `progress-save` on WebKit): `color-contrast` ≈ 3.4:1 on the unpressed Like and Save buttons. Cause: they start
  `disabled` (opacity 50 %) until the session is known, and the kit button **transitioned `opacity`**, so axe read
  them mid-fade once enabled. Fix: `opacity` removed from the kit button's transition list (enabled buttons are at
  full contrast from the first frame; colour and border transitions unchanged). Local CI stack: the four tests
  24/24 with `--repeat-each=3`; the five a11y spec files ×2: 340 passed, 2 load flakes that passed on rerun.
- Second run: see the PR checks (merged only on green).

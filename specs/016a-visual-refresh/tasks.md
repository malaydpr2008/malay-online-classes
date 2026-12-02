---
description: "Task list for slice 016a, site-wide visual refresh"
---

# Tasks: Site-wide Visual Refresh (Slice 016a)

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md),
[contracts/ui-kit.md](contracts/ui-kit.md), [contracts/review.md](contracts/review.md), [quickstart.md](quickstart.md)

**Tests**: requested by the plan (guards, contrast, kit render tests, axe sweep, states E2E). Guard tests are written
first and must fail on today's code where the rule is new.

All paths are relative to `apps/web/` unless they start with `specs/`, `docs/`, `scripts/` or `justfile`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US6 from spec.md

---

## Phase 1: Setup

- [X] T001 Create `src/components/ui/cn.ts` (`cn(...parts: (string | false | null | undefined)[]): string`, joins truthy parts with one space) and the empty folders `src/components/ui/illustrations/` and `src/components/ui/client/` (with a `README.md` stating ADR-0015 rule: Radix-based pieces only, never imported by blocks or the shell)
- [X] T002 [P] Create `e2e/helpers/routes.ts`: the data-driven route list of contracts/review.md § Route list (fields: `path`, `group`, `needs: "none" | "learner" | "newAccount" | "devRoutes"`, optional `prepare` key for "menu open", "search open", "account menu open", "reauth", "network delayed"), exporting `routesFor(group)` and `ALL_ROUTES`
- [X] T003 [P] Create `e2e/tools/ui-shots.ts` (a Playwright script, not a spec) and the `just ui-shots group="preview"` recipe in `justfile`: for each route of the group, 360×800 and 1280×800, `en` and `hi`, `light` and `dark` (set via the `theme` storage key before navigation), animations off, full-page PNG to `.verify/ui-shots/<group>/<route-slug>.<lang>.<theme>.<width>.png`, then write `.verify/ui-shots/<group>/index.html` (a contact sheet grouped by route); refuse to run against the dev server (needs the `e2e-ci` stack URL); confirm `.verify/` is git-ignored

---

## Phase 2: Foundational (blocking)

- [X] T004 Write `tests/unit/ui-tokens-guard.test.ts` (research R4): scan `src/**/*.{ts,tsx,css}` except `src/styles/tokens.css`; fail on `#[0-9a-fA-F]{3,8}\b` colour literals, `rgb(`, `rgba(`, `hsl(`, `oklch(`, Tailwind palette classes (`(bg|text|border|ring|fill|stroke|from|to|via|outline|decoration|shadow)-(slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|black|white)(-\d+)?\b`) and arbitrary colours (`-\[#`, `-\[rgb`); an explicit allow-list with a reason per file; record today's violations in the allow-list with `// 016a: remove in USn` so the list only shrinks
- [X] T005 Write `tests/unit/ui-kit-guard.test.ts` (R5, R10): (a) no file directly in `src/components/ui/` contains `"use client"` or imports `useState|useEffect|useRef|useContext|useReducer|useLayoutEffect|useId`; (b) every exported component of `src/components/ui/*.tsx` and `ui/illustrations/*.tsx` is rendered by `src/app/[locale]/(site)/dev/ui/page.tsx`; (c) raw `<input`, `<select`, `<textarea` only in `src/components/ui/**` plus an allow-list (`type="hidden"`, the video player's range inputs) that starts with today's files tagged `// 016a: remove in USn`; (d) only `src/components/courses/CourseCard.tsx` renders course-card markup (asserted by a `data-ui="course-card"` attribute appearing in no other file)
- [X] T006 Add the kit boundary rule to `eslint.config.mjs` (R5): for `src/blocks/**` and `src/components/shell/**`, `no-restricted-imports` patterns `@/components/ui/client/*` and `**/ui/client/*` with message "ADR-0015: interactive kit pieces are route-local"; keep the existing `katex` path entries in the same rule objects
- [X] T007 Extend `src/styles/tokens.css` (R3, data-model § Design foundation): add `--moc-border-strong`, `--moc-overlay`, `--moc-skeleton`, `--moc-success-soft`, `--moc-warning-soft`, `--moc-danger-soft`, `--moc-info`, `--moc-info-soft`, `--moc-ring` in `:root`, `.dark`, `.block-brand`, `.block-dark`; map them in `@theme inline` (`--color-border-strong`, `--color-overlay`, `--color-skeleton`, `--color-success-soft`, `--color-warning-soft`, `--color-danger-soft`, `--color-info`, `--color-info-soft`, `--color-ring`); add `--radius-full: 9999px`, `--shadow-xs`, `--shadow-card-hover`, heading weight/tracking tokens and `--duration-shimmer` (0ms under reduced motion); "token names never change after US1 approval; only values are tuned"
- [X] T008 Extend `tests/unit/tokens-contrast.test.ts` with every new text/control pair in all four palettes (AA: 4.5:1 text, 3:1 UI and large text): `text`/`muted` on `success-soft|warning-soft|danger-soft|info-soft`, `success|warning|danger|info` on `surface` and on their soft backgrounds, `ring` and `border-strong` on `bg`/`surface` (3:1)
- [X] T009 [P] Update `src/styles/globals.css`: `:lang(hi)` line heights for `text-xs`/`text-sm` kit sizes (labels, badges, buttons ≥ 1.5), the shimmer `@keyframes` using `--duration-shimmer`, and `forced-colors` rules keeping borders and focus rings visible on kit controls

**Checkpoint**: guards T004–T006 run (allow-lists hold today's code); contrast test green with the new tokens.

---

## Phase 3: User Story 1 — the Owner approves one design language (P1) 🎯 MVP

**Goal**: foundation + every kit component + `/dev/ui`, approved by the Owner.
**Independent test**: `/dev/ui` and `/hi/dev/ui` in light and dark at 360 and 1280 px; guards and contrast green; 404 when dev routes are off.

### Tests for US1

- [X] T010 [P] [US1] Write `tests/unit/ui-kit.test.tsx`: render each kit component with `renderToStaticMarkup` (server); assert variant → token classes, no component suppresses the global focus outline (`outline-none` without a replacement), `aria-*` wiring (`Field` sets `aria-describedby`/`aria-invalid`; icon-only `Button` requires `label` → `aria-label`; `Progress` has `role="progressbar"` and `aria-valuenow`; `Switch` has `role="switch"`; `Alert` danger has `role="alert"`), `Skeleton` is `aria-hidden`, illustrations are `aria-hidden` and under 2 KB of markup
- [X] T011 [P] [US1] Write `e2e/ui-preview.spec.ts`: `/dev/ui` and `/hi/dev/ui` render every section heading from `devUi`; dark theme applies; axe (WCAG 2.2 AA tags) has 0 violations in both themes; with dev routes off the page is not found (unit-test the gate if the CI build always enables dev routes, as `/dev/blocks` does)

### Implementation for US1

- [X] T012 [P] [US1] Rewrite `src/components/ui/button.tsx` per contracts/ui-kit.md (variants `primary|accent|outline|ghost|link|danger`, sizes `sm|md|lg|icon`, `loading` with spinner and `aria-busy`, `label` for icon-only); keep the exports `Button`, `buttonClasses`, `ButtonVariant`, `ButtonSize` so the ~10 current importers compile unchanged; no import other than `react` and `./cn`
- [X] T013 [P] [US1] Create `src/components/ui/card.tsx` (`Card` variants `default|interactive|muted`, `CardHeader`, `CardBody`, `CardFooter`, `CardMedia` with a 16:9 ratio box), `badge.tsx`, `alert.tsx`, `separator.tsx`, `avatar.tsx` (initials fallback, never an email)
- [X] T014 [P] [US1] Create `src/components/ui/field.tsx` (`Field`, `Label`, `Help`, `ErrorText`; ids and `aria-describedby`/`aria-invalid` wiring; required/optional marker text passed in as props from `ui` strings), `input.tsx`, `textarea.tsx`, `select.tsx` (sizes `md|lg`, min height 44 px, invalid style from `aria-invalid`), `checkbox.tsx`, `radio.tsx`, `switch.tsx` (`role="switch"`)
- [X] T015 [P] [US1] Create `src/components/ui/tabs.tsx` (server markup matching the shell script's `data-enhance="tabs"` handler in `src/components/shell/enhance-script.ts`; variants `underline|pill`), `table.tsx` (scroll wrapper + caption; `default|compact`), `progress.tsx` (`bar|ring`; ring visually equal to today's progress ring), `skeleton.tsx` (`text|block|circle|card`), `section-heading.tsx` (`h2|h3`, eyebrow, description, action link)
- [X] T016 [P] [US1] Create `src/components/ui/dialog.tsx` (markup for native `<dialog>`: `center|sheet`, `DialogHeader`/`DialogBody`/`DialogFooter`, close button with label prop; no open/close logic) and `popover.tsx` (HTML `popover` attribute markup)
- [X] T017 [P] [US1] Create the 7 line drawings in `src/components/ui/illustrations/` (`LearningArt`, `SearchArt`, `QuestionsArt`, `DiscussionArt`, `BookmarksArt`, `NotFoundArt`, `ErrorArt`): original inline SVG, `stroke="currentColor"` plus one accent token class, `aria-hidden`, ≤ 2 KB each; and `src/components/ui/empty-state.tsx` (illustration + title + sentence + optional action)
- [X] T018 [US1] Add the `ui`, `empty`, `notFound`, `error` and `devUi` namespaces to `messages/en.json` and `messages/hi.json` (keys per contracts/ui-kit.md § Strings); run `just i18n-check`
- [X] T019 [US1] Create `src/app/[locale]/(site)/dev/ui/page.tsx` (gated like `dev/blocks/page.tsx`: `NEXT_PUBLIC_DEV_ROUTES !== "true"` → `notFound()`; `robots: noindex`): sections colours (swatches with their contrast ratio against `bg`/`surface`, all four palettes), type scale (en and hi specimens), spacing, radius, shadows, every component in every variant and state (hover/focus shown with forced-state wrappers), illustrations, a `block-brand` and `block-dark` sample
- [X] T020 [US1] Run `just verify --fast`, fix, then `just ui-shots preview`; publish the gallery for the Owner and record in `specs/016a-visual-refresh/validation.md` (create it from the format of `specs/005-learner-progress/validation.md`) the preview date and the Owner's verdict; tune token values (not names) until approved. **Blocking: US2–US6 start only after approval.**

**Checkpoint**: commit `feat(web): design foundation, component kit and /dev/ui (016a US1)`.

---

## Phase 4: User Story 2 — shell, home, CMS blocks and pages (P1)

**Goal**: header, tab bar, Menu, footer, announcements, all 33 blocks and CMS page templates on the kit.
**Independent test**: `/`, `/hi`, `/dev/blocks`, `/about`, `/legal/privacy` at 360/1280, light/dark; `/ui-review`; budgets.

- [X] T021 [P] [US2] Restyle the shell on the kit: `src/components/shell/Header.tsx`, `NavLinks.tsx`, `AccountMenu.tsx`, `LanguageToggle.tsx`, `ThemeToggle.tsx`, `Wordmark.tsx`, `SkipLink.tsx` (buttons via `buttonClasses`, popover markup from `ui/popover`; keep `prefetch={false}` on auth/account links; client components keep importing only `ui/button` and `ui/cn`)
- [X] T022 [P] [US2] Restyle `src/components/shell/MobileTabBar.tsx`, `MenuSheet.tsx` (on `ui/dialog` `sheet` markup), `Footer.tsx`, and `src/blocks/AnnouncementBar.tsx`; ensure page content and the footer get bottom padding equal to the tab bar height on phones (FR-010, US2 scenario 4)
- [X] T023 [P] [US2] Restyle the layout blocks on the kit (`SectionHeading`, `Card`, `Button`, `Badge`): `src/blocks/BlockFrame.tsx`, `Hero.tsx`, `HeadingIntro.tsx`, `CtaBanner.tsx`, `FeatureGrid.tsx`, `Columns.tsx`, `ImageTextSplit.tsx`, `StatsCounter.tsx`, `Timeline.tsx`, `Divider.tsx`, `LogoStrip.tsx`
- [X] T024 [P] [US2] Restyle the content blocks: `src/blocks/Accordion.tsx` (native `<details>`), `Callout.tsx` (on `Alert`), `Code.tsx`, `Figure.tsx`, `Gallery.tsx`, `MathFormula.tsx`, `Quote.tsx`, `RichTextBlock.tsx` (+ `src/components/cms/RichText.tsx` prose styles), `Table.tsx` (on `ui/table`), `Tabs.tsx` (on `ui/tabs`), `Downloads.tsx`, `VideoEmbed.tsx`
- [X] T025 [P] [US2] Restyle the people, donation and course blocks: `src/blocks/Testimonials.tsx`, `InstructorSpotlight.tsx`, `GoalProgress.tsx` (on `ui/progress`), `SupportersWall.tsx`, `UpiDonation.tsx`, `QaHighlights.tsx`, `ContinueLearning.tsx`, `CourseListing.tsx` (cards wait for `CourseCard` in US3: use the current card until then)
- [X] T026 [P] [US2] Restyle `src/components/cms/CmsPageView.tsx`, `ComingSoon.tsx`, `CmsLink.tsx`, `Picture.tsx` and the CMS page route `src/app/[locale]/(site)/[[...slug]]/page.tsx` wrappers (page header, fallback notice)
- [X] T027 [US2] Remove the US2 entries from the allow-lists in `tests/unit/ui-tokens-guard.test.ts` and `ui-kit-guard.test.ts`; check `tests/unit/blocks-*.test.tsx`, `shell*.test.tsx` and `e2e/cms-*.spec.ts`, `home-band.spec.ts`, `donations-placement.spec.ts` (selectors only, never expectations of behaviour)
- [X] T028 [US2] `just verify --fast`; advisory home bytes with `scripts/home-js.mjs` (must not exceed the base measured on `main`); `/ui-review` on `/`, `/about`, `/legal/privacy`, `/dev/blocks` in en/hi, light/dark, recorded in `validation.md`; `just ui-shots home-shell` and send the gallery to the Owner

**Checkpoint**: commit `feat(web): shell, home and CMS blocks on the kit (016a US2)`.

---

## Phase 5: User Story 3 — learning pages (P2)

**Goal**: one `CourseCard`, catalog, subjects, paths, course, masterclass, lesson chrome and progress on the kit.
**Independent test**: routes of group `learning` in both languages and themes; `/ui-review`.

- [X] T029 [US3] Rebuild `src/components/courses/CourseCard.tsx` on `ui/card` (`CardMedia` 16:9 with the generated cover fallback, title, meta line, like count via the existing `LikeCount` rule, progress via `ui/progress`), mark it `data-ui="course-card"`, and make every course-card render use it: `src/blocks/CourseListing.tsx`, `src/components/courses/ContinueRow.tsx`, `CatalogBrowser.tsx`, `src/components/progress/MyLearning.tsx`, related lists, subject and path pages
- [X] T030 [P] [US3] Restyle `src/components/courses/PathCard.tsx`, `Badges.tsx`, `Curriculum.tsx`, `ResourceList.tsx`, `AboutVideo.tsx`, `FallbackNotice.tsx` (on `Alert`), `CatalogBrowser.tsx` filters (on `ui/select`, `ui/checkbox`, `ui/badge`) and the route pages `src/app/[locale]/(site)/courses/page.tsx`, `courses/[course]/page.tsx`, `subjects/[subject]/page.tsx`, `paths/page.tsx`, `paths/[path]/page.tsx`, `masterclass/[course]/page.tsx`
- [X] T031 [P] [US3] Restyle the lesson page `src/app/[locale]/(site)/courses/[course]/[lesson]/page.tsx` and its route-local client UI `src/components/courses/client/*` (reader controls; labels stay props) keeping the sticky player and the reader text size (FR-018)
- [X] T032 [P] [US3] Restyle the player chrome only (no behaviour change): `src/components/video/VideoStage.tsx`, `VideoPoster.tsx`, `MarkerList.tsx`, `TranscriptPanel.tsx`, `Menu.tsx` (always-dark video tokens), and the frame of `src/app/embed/video/[token]/page.tsx`
- [X] T033 [P] [US3] Restyle progress UI on the kit: `src/components/progress/CompleteButton.tsx`, `CourseProgressLine.tsx`, `NextCountdown.tsx`, `PathCta.tsx`, `ResumeCta.tsx`, `ResumeNotice.tsx`, `SaveButton.tsx`, `SignInNote.tsx`, `MyLearning.tsx`, and the progress rings drawn by the shell script in `src/components/shell/enhance-script.ts` (classes only)
- [X] T034 [US3] Remove US3 allow-list entries; update selectors in `e2e/courses-*.spec.ts`, `masterclass.spec.ts`, `progress-*.spec.ts`, `related.spec.ts` only where markup changed; `just verify --fast`; `/ui-review` for the `learning` routes recorded in `validation.md`; `just ui-shots learning` and send the gallery

**Checkpoint**: commit `feat(web): learning pages on the kit, one course card (016a US3)`.

---

## Phase 6: User Story 4 — Q&A, engagement, search, sharing, donate (P2)

**Goal**: group `engage` on the kit with all rules unchanged.
**Independent test**: routes of group `engage`; like threshold and UTM unchanged; dialog keyboard behaviour unchanged.

- [X] T035 [P] [US4] Restyle Q&A: `src/components/qa/QuestionCard.tsx`, `QuestionFilters.tsx`, `LessonAnswers.tsx`, `src/components/qa/client/*` (the ask form on `ui/field`), routes `answers/page.tsx`, `answers/[question]/page.tsx`, `answers/ask/page.tsx`, `me/questions/page.tsx`
- [X] T036 [P] [US4] Restyle engagement: `src/components/engagement/LikeButton.tsx`, `CommentForm.tsx` (on `ui/field`, `ui/textarea`), `CommentItem.tsx` (on `ui/avatar`, names via the existing `short_name` only), `Discussion.tsx`, `ModeratorMenu.tsx`, `ReportDialog.tsx` (on `ui/dialog` markup); `DiscussionLoader` stays the only static importer rule (`engagement-lazy.test.ts`)
- [X] T037 [P] [US4] Restyle search: `src/components/search/client/SearchDialog.tsx` (on `ui/dialog`, `sheet` on phones, keyboard unchanged), `src/components/search/client/*`, `ResultBody.tsx`, `src/app/[locale]/(site)/search/page.tsx` and the `@modal/(.)search` route; must not import a lucide icon a shell client component uses (`search-guards.test.ts`)
- [X] T038 [P] [US4] Restyle sharing and donations: `src/components/sharing/ShareBar.tsx`, `src/components/sharing/client/*` (UTM untouched), `src/components/donations/SupportCard.tsx`, `SupportLine.tsx`, `src/components/donations/client/*` (the "I donated" form on `ui/field`), routes `donate/page.tsx`, `donate/tell-us/page.tsx`
- [X] T039 [US4] Remove US4 allow-list entries; selectors in `e2e/qa-*.spec.ts`, `engagement-*.spec.ts`, `search-palette.spec.ts`, `catalog-search.spec.ts`, `donate.spec.ts` only where markup changed; `just verify --fast`; `/ui-review` for `engage` routes in `validation.md`; `just ui-shots engage` and send the gallery

**Checkpoint**: commit `feat(web): Q&A, engagement, search and donate on the kit (016a US4)`.

---

## Phase 7: User Story 5 — auth and account (P3)

**Goal**: every form uses `ui/field`, buttons, alerts and panels.
**Independent test**: routes of group `account`; sign-up → verify → sign-in → 2FA → privacy flows pass unchanged.

- [X] T040 [P] [US5] Restyle auth: `src/components/auth/AuthCard.tsx` (on `ui/card`), `fields.tsx` (re-export or wrap `ui/field` + `ui/input`), `forms.tsx`, `social.tsx`, routes `auth/login|signup|verify|reset|callback|error/page.tsx`
- [X] T041 [P] [US5] Restyle account: `src/components/account/AccountShell.tsx`, `ProfileForm.tsx`, `SecurityPanel.tsx`, `TwoFactor.tsx` (QR panel keeps its black-on-white allow-list entry with reason), `PrivacyPanel.tsx`, `Reauth.tsx` (on `ui/alert` + `ui/field`), routes `me/page.tsx`, `me/security/page.tsx`, `me/privacy/page.tsx`
- [X] T042 [US5] Remove US5 allow-list entries (raw form controls must now be zero outside `ui/` except the documented exceptions); selectors in `e2e/auth-*.spec.ts`, `me.spec.ts`, `privacy.spec.ts`, `account-a11y.spec.ts` only where markup changed; `just verify --fast`; `/ui-review` for `account` routes; `just ui-shots account` and send the gallery

**Checkpoint**: commit `feat(web): auth and account forms on the kit (016a US5)`.

---

## Phase 8: User Story 6 — loading, empty, not-found and error states (P3)

**Goal**: skeletons, empty states with drawings, not-found and error pages in the new look.
**Independent test**: group `states`; CLS 0 when skeletons are replaced.

- [X] T043 [P] [US6] Write `e2e/ui-states.spec.ts`: new account `/me/learning` shows the learning empty state with an action; `/search?q=zzzz` shows the search empty state; catalog with no match shows "Clear filters" that clears them; `/no-such-page` and `/hi/no-such-page` show the not-found page in the right language with Home and Courses links; a delayed discussion shows a skeleton and layout shift stays 0 (PerformanceObserver `layout-shift`)
- [X] T044 [P] [US6] Add skeletons sized like the final items to every after-load list: `src/components/engagement/DiscussionLoader.tsx`, `src/components/progress/MyLearning.tsx`, `src/components/search/client/*` results, `src/components/account/AccountShell.tsx` loading state, `src/components/qa/client/*` my-questions list
- [X] T045 [P] [US6] Add `EmptyState` (with the matching drawing and `empty.*` strings) to My Learning, its Saved section in `src/components/progress/MyLearning.tsx` (bookmarks), My questions, discussion (no comments yet), search, catalog filters
- [X] T046 [US6] Restyle `src/components/shell/NotFoundContent.tsx`, `src/app/[locale]/not-found.tsx` and `src/app/not-found.tsx` with `NotFoundArt` and `notFound.*`; then measure R9: add `src/app/[locale]/error.tsx` (client, `ErrorArt`, `useTranslations("error")` with `error` added to `CLIENT_NAMESPACES` in `src/components/shell/LocaleDocument.tsx`; the measurement includes those message bytes) on a scratch commit, compare home JS with `scripts/home-js.mjs`; keep it only if home JS does not grow, otherwise drop it and restyle the static error/maintenance page (`maintenance-page.test.ts` keeps passing); record the measurement and decision in `validation.md`
- [X] T047 [US6] `just verify --fast`; `/ui-review` for `states`; `just ui-shots states` and send the gallery

**Checkpoint**: commit `feat(web): loading, empty and not-found states (016a US6)`.

---

## Phase 9: Polish & cross-cutting

- [X] T048 Write `e2e/ui-a11y.spec.ts` (R8): every route of `ALL_ROUTES` (except `preview`) in en and hi, light and dark, axe WCAG 2.2 AA tags, 0 violations; for hi, assert no kit text element is clipped (`scrollWidth <= clientWidth` on buttons, badges, labels)
- [X] T049 Allow-lists in `tests/unit/ui-tokens-guard.test.ts` and `ui-kit-guard.test.ts` contain only documented permanent exceptions (no `// 016a: remove` left)
- [X] T050 [P] Docs: `docs/05-information-architecture.md` § Visual language (the kit, `/dev/ui`, the native-first rule, empty-state drawings), `docs/06-cms-blocks.md` (blocks use the kit), `CLAUDE.md` § "Visual refresh (slice 016a)" (kit location and rules, `cn()` not `tailwind-merge`, guards, `just ui-shots`), `docs/08-slice-roadmap.md` status
- [X] T051 `just verify` (full, with E2E), `just gen-client` (no diff), `git diff main -- apps/api` empty; complete the `/ui-review` table for every route in `validation.md`
- [ ] T052 Run `/slice-wrapup`: PR with label `full-ci` once; CI Lighthouse home JS ≤ 153,600 B (target ≤ 152,824 B), LCP ≤ 2.0 s, CLS ≤ 0.1 recorded in `validation.md`; Owner's final sign-off (SC-001)

---

## Dependencies & execution order

- Setup (T001–T003) → Foundational (T004–T009) → **US1 (T010–T020, Owner approval)** → US2 → US3 → US4 → US5 → US6 → Polish.
- US2–US6 touch different files and could run in any order after US1, but they share the allow-lists and the
  Owner reviews them one group at a time, so they run in priority order. Exception: T025's course blocks get the new
  `CourseCard` in T029.
- T046's error-page decision needs the home-JS base measured in T028.

## Parallel examples

- Foundational: T004, T005, T006 and T009 in parallel; T007 before T008.
- US1: T010, T011 and T012–T017 in parallel; T018 before T019; T020 last.
- US2: T021–T026 in parallel (different files); T027–T028 after.
- US3: T030–T033 in parallel after T029.

## Implementation strategy

1. MVP = Setup + Foundational + US1: the Owner sees and approves the whole design language on `/dev/ui` before any
   page changes.
2. Then one story per commit, each followed by `just verify --fast`, `/ui-review` for its routes and a screenshot
   gallery for the Owner; continue without waiting unless the Owner objects.
3. Finish with the axe sweep, docs, full `just verify` and `/slice-wrapup` (one PR, `full-ci` once).

## Phase 10: Convergence

- [X] T053 Move the lesson and learning controls onto the kit: `components/progress/CompleteButton.tsx`, `SaveButton.tsx`, `NextCountdown.tsx` on `buttonClasses` (toggle state from `aria-pressed`), and check `components/video/*` and `components/courses/client/*` chrome for hand-rolled controls per FR-012 / T031–T033 (partial)
- [X] T054 Move the remaining hand-styled buttons onto `buttonClasses`: `components/engagement/LikeButton.tsx`, `components/sharing/ShareBar.tsx`, `app/[locale]/(site)/answers/page.tsx` (two CTAs), `components/qa/client/MySuggestions.tsx`, `components/qa/client/SuggestionForm.tsx`; add a pressed-toggle style to the kit button (`aria-pressed`) per FR-013 / SC-005 (partial)
- [X] T055 Replace the "Loading…" text in `components/account/AccountShell.tsx` and add a result-shaped skeleton to the search dialog results in `components/search/client/SearchBox.tsx` per FR-015 / T044 (partial)
- [X] T056 Record the route-by-route `/ui-review` table (en/hi × light/dark, axe) in `specs/016a-visual-refresh/validation.md` per SC-002 / T028 / T051 (partial)
- [X] T057 Remove the unused `ui.*` and `empty.*` message keys (pages reuse their own namespaces; keep only what `/dev/ui` reads) per FR-017 / contracts/ui-kit.md § Strings (unrequested)
- [X] T058 Add one forced-colours check (focus ring and field borders visible) to `e2e/ui-a11y.spec.ts` per spec Edge Cases (partial)

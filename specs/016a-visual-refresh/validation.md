# Validation Record: Site-wide Visual Refresh (Slice 016a)

## Summary: success criteria

| Criterion | Target | Measured | Status |
|---|---|---|---|
| SC-001 Owner approvals | Preview approved before pages; a review per group; final sign-off | see § Owner reviews | ⏳ |
| SC-002 `/ui-review` on every route | 100% of routes, en/hi, light/dark, 360/1280 | see § Route review | ⏳ |
| SC-003 budgets | Home JS ≤ 153,600 B (target ≤ 152,824 B), LCP ≤ 2.0 s, CLS ≤ 0.1 | see § Budgets | ⏳ |
| SC-004 AA contrast | 0 failures | `tokens-contrast.test.ts`: 197 checks, 4 palettes, incl. 22 new kit pairs per palette | ✅ (US1) |
| SC-005 one component per element | no ad-hoc copies | `ui-tokens-guard` + `ui-kit-guard` allow-lists shrink to permanent exceptions | ⏳ |
| SC-006 no behaviour change | all existing tests pass | — | ⏳ |
| SC-007 axe | 0 violations on every route, both themes | `ui-preview.spec.ts` (US1); `ui-a11y.spec.ts` (polish) | ⏳ |

## Owner reviews

| Group | Sent | Owner's verdict | Changes made |
|---|---|---|---|
| preview (US1) | 2026-12-02 (gallery of `/dev/ui`, en/hi × light/dark × 360/1280) | **approved** 2026-12-02 | centred heading alignment and in-card progress ring fixed before sending |
| home-shell (US2) | 2026-12-02 (gallery: home, About, Contact, Privacy, Menu, account menu) | no objection so far | footer cleared the phone tab bar |
| learning (US3) | 2026-12-02 (gallery: catalog, subject, paths, course, masterclass, lessons, My Learning) | no objection so far | designed cover fallback |
| engage (US4) | 2026-12-02 (gallery: Answers, a video answer, ask, My questions, search dialog and results, Donate, I donated) | no objection so far | — |
| account (US5) | 2026-12-02 (gallery: login, signup, verify, reset, error, profile, security, privacy) | no objection so far | — |
| states (US6) | — | — | — |

## Route review (`/ui-review`)

| Route | en light | en dark | hi light | hi dark | axe | Owner |
|---|---|---|---|---|---|---|
| `/dev/ui` | | | | | | |

## Budgets

| Measure | Base (`main`) | This slice | Where |
|---|---|---|---|
| Home JS (CI, Lighthouse) | 152,824 B (2026-11-30, `ea68271`) | — | CI |
| Home JS (local gzip, `scripts/home-js.mjs`, advisory) | 189,241 B (016 note, Linux) | US1 189,874 B → **US2 189,323 B** (shell client components take kit classes as props; the button module left the every-page chunk) | CI stack on the dev PC |

## Decisions and known issues

- **Known issue (not fixed here): comments arriving on a short lesson page push the footer.** Measured on
  `/courses/algebra-basics/what-is-a-variable` at 1280×800: one shift of **0.16**, with or without a delayed comments
  request, all from the `<footer>`. The skeleton phase adds no shift (`ui-states.spec.ts` asserts 0 before arrival);
  the comments' length is unknown until they load. Very likely present since slice 006 (not re-measured on `main`).
  Lighthouse's CLS budget covers home and catalog, not lessons. A fix needs the comment count before load (e.g. a
  server-rendered count reserving height): proposed as a follow-up, not part of this restyle.
- **No `app/[locale]/error.tsx` (R9):** measured +1,313 B home JS (189,323 → 190,636 B, one extra script) because
  the boundary and its messages join every page. Dropped; the router's static 502/503/504 page got the new look
  (error drawing, kit buttons) instead. The not-found pages stay static and bilingual (Next 16 only server-renders a
  404 that reads no request data), now with the signpost drawing and a Courses link; the old saffron "404" text
  (≈2.1:1 on the light background) is gone.
- **Account menu name (WCAG 2.5.3):** the axe sweep found the avatar button named "Account menu" while showing the
  initials; the name is now sr-only text and the initials are aria-hidden.

- **No contrast numbers on `/dev/ui`:** the production-style build can't read `tokens.css` at runtime; contrast is
  enforced by `tokens-contrast.test.ts` instead (T019 adjusted).
- **Focus:** the kit relies on the site-wide `:focus-visible` outline (`globals.css`), so components carry no ring
  classes; `ui-kit.test.tsx` fails if a kit component suppresses it.
- **Shell client components never import the kit** (guard in `ui-kit-guard.test.ts`): the server `Header` computes
  kit classes and passes strings, because importing `ui/button` from `AccountMenu` shipped every variant to every page
  (+633 B measured in US1).
- **Tab bar clearance moved to the footer:** `main`'s bottom padding never protected the footer, whose last links sat
  under the phone tab bar. `shell.spec.ts` now checks the real requirement (last footer item ends above the bar).
- **Search open time (slice 010 SC-005):** one failure (open > 1 s) while two E2E workers ran beside the stack on the
  dev PC; three solo reruns: medians 804 / 809 / 837 ms (010 measured 843 ms). The search box now uses the kit's
  input: no regression. Results 411–496 ms (< 500 ms).
- **Checkbox and radio** keep the native mark coloured with `accent-color` (no image or icon needed); the switch is a
  styled checkbox with `role="switch"`.

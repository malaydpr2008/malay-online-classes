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
| preview (US1) | 2026-12-02 (gallery of `/dev/ui`, en/hi × light/dark × 360/1280) | awaiting | centred heading alignment and in-card progress ring fixed before sending |
| home-shell (US2) | — | — | — |
| learning (US3) | — | — | — |
| engage (US4) | — | — | — |
| account (US5) | — | — | — |
| states (US6) | — | — | — |

## Route review (`/ui-review`)

| Route | en light | en dark | hi light | hi dark | axe | Owner |
|---|---|---|---|---|---|---|
| `/dev/ui` | | | | | | |

## Budgets

| Measure | Base (`main`) | This slice | Where |
|---|---|---|---|
| Home JS (CI, Lighthouse) | 152,824 B (2026-11-30, `ea68271`) | — | CI |
| Home JS (local, `scripts/home-js.mjs`, advisory) | — | — | US2 T028 |

## Decisions and known issues

- **No contrast numbers on `/dev/ui`:** the production-style build can't read `tokens.css` at runtime; contrast is
  enforced by `tokens-contrast.test.ts` instead (T019 adjusted).
- **Focus:** the kit relies on the site-wide `:focus-visible` outline (`globals.css`), so components carry no ring
  classes; `ui-kit.test.tsx` fails if a kit component suppresses it.
- **Checkbox and radio** keep the native mark coloured with `accent-color` (no image or icon needed); the switch is a
  styled checkbox with `role="switch"`.

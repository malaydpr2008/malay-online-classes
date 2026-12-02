# Implementation Plan: Site-wide Visual Refresh (Slice 016a)

**Branch**: `016a-visual-refresh` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/016a-visual-refresh/spec.md`

## Summary

Give every public page one polished look in the existing navy + saffron brand (clarification 1). First, refine the
design foundation in `tokens.css` and build a shadcn/ui-style component kit in `apps/web/src/components/ui/` by hand
on our tokens, with no new runtime dependency ([research R1–R3](research.md)). The Owner approves it on a dev-only
preview page, `/dev/ui`. Then the pages move onto the kit group by group: shell + home + CMS blocks, learning pages,
Q&A/search/donate, auth/account, and loading/empty/error states. The Owner gets a screenshot review after each group
(R7). Guards keep colours inside the tokens and interactive code out of blocks and the shell (R4, R5). An axe sweep
covers every route (R8). The home JS budget stays at or below today's number (R13).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), React 19.3, Next.js 16.4 (App Router)

**Primary Dependencies**: Tailwind CSS v4 (tokens in `src/styles/tokens.css`), next-intl, lucide-react (existing). **No
new runtime dependency** (R1, R2).

**Storage**: N/A (no backend or data change)

**Testing**: Vitest (guards, contrast, kit render tests), Playwright + `@axe-core/playwright` (route sweep, existing
E2E), Lighthouse CI (budgets)

**Target Platform**: public web, phones first (360 px), desktop at 1280 px; light and dark; en and hi

**Project Type**: web application (`apps/web`); the API is untouched

**Performance Goals**: home JS ≤ 153,600 B (CI, today 152,824 B; target ≤ today); home and catalog LCP ≤ 2.0 s with
real throttling; CLS ≤ 0.1

**Constraints**: CMS blocks and the shell hold no client components; no new global provider; CSP unchanged; tokens
only; AA contrast; tap targets ≥ 44 px

**Scale/Scope**: 30 page routes (28 public + `/dev/blocks` + `/dev/ui`), 86 component files, 33 blocks, en + hi

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | No API change; the UI keeps reading the same payloads and re-implements no rule (FR-016) | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; each story is demoable through `/dev/ui` and `just ui-shots <group>` | ✅ |
| III. Test-first | Guards (colour literals, kit boundaries, raw form controls) and kit render tests are written before the pages move; axe route sweep; existing E2E stays green | ✅ |
| IV. Bilingual, structured | Every new string (empty states, not-found, preview labels, accessible labels) is in en + hi (`just i18n-check`); Devanagari line heights cover every kit size | ✅ |
| V. Premium, accessible, fast | This slice *is* principle V: one design system on tokens, AA contrast test extended, axe on every route, budgets held (R13) | ✅ |
| VI. Secure, private | No new data or origins; `/dev/ui` only in dev/CI builds; screenshots use seeded demo accounts only | ✅ |
| VII. Self-hosted | No CDN, font or image service; illustrations are inline SVG | ✅ |
| VIII. Simplicity | Hand-copied components, no `cva`/`tailwind-merge`/Radix (R1, R2); native `<dialog>`/`popover` | ✅ (deviation below) |
| IX. Automate | `just ui-shots <group>` for reviews; guard tests instead of manual checks; `/ui-review` per route | ✅ |

Post-design re-check: no new violations.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| A dev-only preview route `/dev/ui` | the Owner approves the design once before 30 routes change (clarification 2) | screenshots of finished pages come too late to change the foundation cheaply |
| A screenshot tool (`e2e/tools/ui-shots.ts`) | 5 group reviews × routes × 2 widths × 2 languages × 2 themes is too many to capture by hand | manual screenshots would differ between reviews and miss variants |

## Strings (en + hi)

New namespaces in `apps/web/messages/{en,hi}.json` ([contracts/ui-kit.md](contracts/ui-kit.md) § Strings):
- `ui` (shared kit labels: close, loading, "Clear filters", pagination, required/optional) — added to the client
  namespaces in `LocaleDocument.tsx` only if a client island uses it (a server-only `ui` costs nothing).
- `empty` (title + sentence + action per empty state: learning, bookmarks, questions, discussion, search, catalog
  filters).
- `notFound` / `error` (titles, sentence, "Go home", "Browse courses").
- `devUi` (preview section headings; dev only, still both languages per FR-017).

## API endpoints (OpenAPI)

None. `packages/api-client` does not change; `just gen-client` must show no diff.

## Tests that prove each acceptance criterion

| Requirement / story | Proof |
|---|---|
| FR-001, FR-020 (tokens only) | `tests/unit/ui-tokens-guard.test.ts` (R4) |
| FR-002, SC-004 (AA contrast) | `tests/unit/tokens-contrast.test.ts` extended with every new pair in four palettes |
| FR-003 (Devanagari) | `/dev/ui` Hindi type specimen in screenshots; `ui-a11y.spec.ts` checks no `overflow` clipping on kit text in hi (scrollWidth ≤ clientWidth) |
| FR-004, FR-005, FR-007, FR-009 | `tests/unit/ui-kit.test.tsx` (each component renders server-side, variants map to token classes, labels and `aria-*` present); `tests/unit/ui-kit-guard.test.ts` (no `"use client"`/hooks in `ui/`, every kit component on `/dev/ui`); `e2e/ui-preview.spec.ts` (`/dev/ui` renders in en/hi, light/dark; 404 when dev routes are off) |
| FR-006 (interactive boundary) | ESLint rule + `ui-kit-guard` (R5) |
| FR-008, FR-016 (no behaviour change) | all existing unit and E2E specs pass; markup-only selector updates are reviewed per commit |
| FR-010–FR-014 (pages on the kit) | `/ui-review` per route recorded in `validation.md`; raw-control check in `ui-kit-guard` (R10); one `CourseCard` asserted by `tests/unit/ui-kit-guard.test.ts` (no other file renders the course-card markup) |
| FR-015, US6 | `e2e/ui-states.spec.ts`: empty My Learning, empty search, catalog with no match, not-found in en/hi, skeleton visible under a delayed route with CLS measured |
| FR-017 | `just i18n-check` |
| FR-018 | existing theme/no-flash and reader text-size E2E |
| FR-019, SC-003 | Lighthouse CI (`full-ci`), `just lcp-compare`; advisory `scripts/home-js.mjs` per story |
| FR-021 | `git diff main -- apps/api` is empty; the workspace E2E (`admin-workspace.spec.ts`) passes unchanged |
| SC-001, SC-002 | Owner approvals and the route × language × theme review table in `validation.md` |
| SC-007 | `e2e/ui-a11y.spec.ts` (R8) |

## Performance budgets

- No new dependency; kit components are server components; the shell's only kit import is the button, whose module
  stays dependency-free and no larger than today (R1, R13).
- Illustrations, skeletons and empty states are server SVG/HTML: 0 B of JS.
- No `error.tsx` unless CI shows it costs nothing net (R9).
- CSS grows by the kit's utilities only (Tailwind emits used classes); CSS is not in the script budget, but LCP is
  checked per CI run.
- CLS: skeletons have the final item's size; covers keep the 16:9 ratio box.

## Project Structure

### Documentation (this feature)

```text
specs/016a-visual-refresh/
├── plan.md              # this file
├── research.md          # R1–R14
├── data-model.md        # foundation tokens, kit inventory, page groups
├── quickstart.md        # how to run and review each story
├── contracts/
│   ├── ui-kit.md        # component APIs, rules, strings
│   └── review.md        # page groups, route list, screenshot matrix, review record
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
apps/web/
├── src/styles/tokens.css            # extended foundation (R3)
├── src/styles/globals.css           # Devanagari line heights for kit sizes; shimmer keyframes
├── src/components/ui/               # the kit (server): button, card, badge, alert, field, input, select, textarea,
│   │                                #   checkbox, radio, switch, tabs, table, progress, skeleton, empty-state,
│   │                                #   separator, avatar, dialog (native), section-heading, cn.ts
│   ├── illustrations/               # 7 line drawings (R11)
│   └── client/                      # reserved for Radix-based pieces (none planned, R2)
├── src/components/courses/CourseCard.tsx   # the one course card (R10)
├── src/components/{shell,cms,courses,progress,engagement,qa,search,sharing,donations,auth,account,video}/  # restyled
├── src/blocks/*.tsx                 # restyled onto the kit
├── src/app/[locale]/(site)/dev/ui/page.tsx   # design preview (R6)
├── src/app/[locale]/not-found.tsx, src/app/not-found.tsx  # new look
├── messages/{en,hi}.json            # ui, empty, notFound, error, devUi
├── eslint.config.mjs                # kit boundary rule (R5)
├── tests/unit/ui-tokens-guard.test.ts, ui-kit-guard.test.ts, ui-kit.test.tsx, tokens-contrast.test.ts
└── e2e/ui-a11y.spec.ts, ui-preview.spec.ts, ui-states.spec.ts, helpers/routes.ts, tools/ui-shots.ts
justfile                              # ui-shots recipe
infra/caddy (static error page)       # only if R9 falls back
```

**Structure Decision**: web app only (`apps/web`). The kit lives in `components/ui/` per ADR-0015. Domain components
stay where they are and are rewritten onto the kit in place, so the route-local guards from earlier slices keep
working unchanged.

## Story order

1. **US1 Foundation + kit + `/dev/ui`** → Owner approval (blocks the rest).
2. **US2 Shell, home, CMS blocks, CMS pages** → review `home-shell`.
3. **US3 Learning pages + `CourseCard`** → review `learning`.
4. **US4 Q&A, engagement, search, sharing, donate** → review `engage`.
5. **US5 Auth + account forms** → review `account`.
6. **US6 Loading, empty, not-found/error states** → review `states`.
7. Polish: axe sweep green, `/ui-review` table complete, docs (`docs/05` § Visual language, `CLAUDE.md` UI rules),
   `/slice-wrapup`.

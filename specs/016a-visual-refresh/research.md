# Research: Site-wide Visual Refresh (Slice 016a)

Decisions taken while planning. Each: Decision · Rationale · Alternatives considered.

## R1 · How shadcn/ui enters the repo

- **Decision:** copy shadcn/ui component markup and class structure **by hand** into `apps/web/src/components/ui/`,
  rewritten onto our tokens. Variants are plain objects (as in today's `button.tsx`); class joining uses a 5-line local
  `cn()` (joins truthy strings). No `shadcn init`, no `class-variance-authority`, no `tailwind-merge`, no `clsx`.
- **Rationale:** `components/shell/AccountMenu.tsx` (a client component on every page) imports the button, so whatever
  the button imports reaches the home chunk. Home JS is 152,824 B of 153,600 B; `tailwind-merge` alone is ~7 KB gzip.
  `shadcn init` would also rewrite `globals.css` with its own colour variables (ADR-0015 forbids a second palette).
  Conflicting classes are avoided by API design: components expose variants and sizes, and `className` is only for
  layout (margin, width, grid placement).
- **Alternatives:** shadcn CLI + `cva`/`tailwind-merge` (budget, second palette); keep the helpers server-only (works
  for server components, but the same components are used by client islands, so two copies would drift).

## R2 · Interactive components: native first, Radix only when needed

- **Decision:** the kit's interactive pieces use the platform: **Dialog** = native `<dialog>` (already used by the search
  dialog, the report dialog and the phone Menu sheet); **Menu/Popover** = the HTML `popover` attribute plus the existing
  shell enhancements; **Tabs** = server markup + the shell script's `tabs` handler; **Select** = a styled native
  `<select>`; **Tooltip** = none (visible labels and `aria-label` instead). No Radix package at plan time. If a route
  later needs one (for example a combobox), it goes in `components/ui/client/`, is imported only by route-local client
  code (guard R5), and its byte cost on that route is recorded in `validation.md`.
- **Rationale:** blocks and the shell can't hold client components; the native elements already pass keyboard and
  screen-reader checks in E2E; zero added bytes. ADR-0015 allows Radix; it doesn't require it (constitution VIII).
- **Alternatives:** Radix Dialog/DropdownMenu everywhere (≈10–20 KB per route, not allowed in the shell or blocks).

## R3 · Foundation changes (polish within the brand, clarification 1)

- **Decision:** extend `src/styles/tokens.css`, never replace it:
  - Colours: add `border-strong`, `ring` (alias of focus), `success-soft`, `danger-soft`, `warning-soft`, `info`/`info-soft`
    for alerts and badges, `overlay` (dialog backdrop), `skeleton`; refine existing shades only where the preview shows a
    need. Each new pair joins `tokens-contrast.test.ts` (light, dark, block-brand, block-dark).
  - Type: keep Inter + Noto Sans Devanagari and the fluid scale; add heading letter-spacing and weights as tokens; keep
    the `:lang(hi)` line heights in `globals.css` (1.75 body) and extend them to the kit's small sizes (labels, badges).
  - Shape: card = `radius-lg` (16 px), controls = `radius-md` (12 px), badges = full; shadows add `shadow-xs` and a card
    hover step.
  - Spacing: Tailwind's 4 px scale used in 8 px steps (2, 4, 6, 8, 10, 12, 16…); odd steps only for hairline
    adjustments inside controls. Checked in `/ui-review`.
  - Final values are tuned with the Owner on the preview page (US1); tasks change values, not the token names.
- **Rationale:** constitution V ("use the design tokens"); clarification 1 (keep brand, polish).

## R4 · Colour guard

- **Decision:** a unit test `tests/unit/ui-tokens-guard.test.ts` scans `src/**/*.{ts,tsx,css}` and fails on colour
  literals (`#hex`, `rgb(`, `hsl(`, `oklch(`) and Tailwind palette or arbitrary colour classes (`bg-red-500`,
  `text-[#…]`) outside `styles/tokens.css` and an explicit allow-list (the video player's always-dark chrome uses tokens
  too; the QR renderer, if it needs black/white, is listed with a reason).
- **Rationale:** FR-001/FR-020 need an automatic check; `/ui-review` is manual.

## R5 · Kit boundary guards

- **Decision:** (a) ESLint `no-restricted-imports` for `src/blocks/**` and `src/components/shell/**`: no
  `@/components/ui/client/*`. (b) `tests/unit/ui-kit-guard.test.ts`: files directly in `components/ui/` have no
  `"use client"` and import no React hooks; every component in `components/ui/` appears on the preview page.
- **Rationale:** ADR-0015 rules; same pattern as `search-guards.test.ts` and `sharing-guards.test.ts`.

## R6 · Design preview page

- **Decision:** `/dev/ui` in `app/[locale]/(site)/dev/ui/page.tsx`, gated exactly like `/dev/blocks`
  (`NEXT_PUBLIC_DEV_ROUTES === "true"`, otherwise `notFound()`). Server-rendered; language and theme switch through the
  existing header toggles. Sections: colours (with contrast ratios), type scale (en + hi), spacing, radius, shadows,
  every component in every variant and state (hover/focus shown with forced-state classes), illustrations.
- **Rationale:** FR-009; the gate keeps it out of production builds and out of the sitemap.

## R7 · Owner reviews per page group (clarification 2)

- **Decision:** `just ui-shots <group>` runs a Playwright script (`e2e/tools/ui-shots.ts`, not a test) against the
  CI-like production build, capturing each route of the group at 360 × 800 and 1280 × 800, en and hi, light and dark,
  full page, into `.verify/ui-shots/<group>/`. The agent publishes a private gallery of them for the Owner, plus
  `just share-tunnel` when the Owner wants to click around. Groups: `preview`, `home-shell`, `learning`,
  `engage` (Q&A, search, donate), `account` (auth + account), `states`.
- **Rationale:** the Owner reviews remotely and visually; a fixed matrix makes reviews comparable.

## R8 · Accessibility across every route

- **Decision:** a new `e2e/ui-a11y.spec.ts` visits every public route (data-driven list in `e2e/helpers/routes.ts`) in
  en and hi, light and dark, and runs axe (WCAG 2.2 AA tags) with zero violations allowed; it reuses the existing
  `@axe-core/playwright` setup. Signed-in routes use the existing account helper.
- **Rationale:** SC-007; today axe runs on a few pages only.

## R9 · Error page

- **Decision:** measure first. An `app/[locale]/error.tsx` must be a client component and wraps every route under the
  locale layout; if the CI home JS grows by more than 0 B net of the slice's savings, don't add it: restyle the static
  error/maintenance page Caddy serves (`maintenance-page.test.ts`) and the not-found pages instead, and record the
  decision in `validation.md`.
- **Rationale:** FR-015 vs FR-019; the budget wins (constitution V).

## R10 · One course card, one form system

- **Decision:** `components/courses/CourseCard.tsx` (server) built on `ui/card` is the only course card (catalog, home
  rows, subject, path, My Learning, related). Forms use `ui/field` (label, control, help, error with
  `aria-describedby` / `aria-invalid`) everywhere; `tests/unit/ui-kit-guard.test.ts` also flags raw
  `<input`/`<select`/`<textarea` outside `components/ui/` (allow-listed: hidden inputs, the video player's range).
- **Rationale:** SC-005; today card and field class strings are repeated across 17+ files.

## R11 · Empty-state drawings (clarification 3)

- **Decision:** 7 line drawings as React server components in `components/ui/illustrations/` (inline SVG,
  `stroke="currentColor"` plus token classes for the accent, `aria-hidden`, ≤ 2 KB each): learning (open book),
  search (magnifier over cards), questions (speech bubbles), discussion (two bubbles), bookmarks, not-found (signpost),
  error (unplugged cable). Original drawings made for this slice.
- **Rationale:** they follow the theme, cost no requests, and server SVG adds no JS.

## R12 · Skeletons

- **Decision:** `ui/skeleton.tsx` (server): a `bg-skeleton` block with a CSS shimmer that stops under
  `prefers-reduced-motion`; each loading list renders a skeleton of the final item size (fixed heights from the
  component), so CLS stays at 0.
- **Rationale:** FR-015, CLS budget.

## R13 · Budget method

- **Decision:** after each story, `just verify --fast` locally (advisory home bytes via `scripts/home-js.mjs`); the PR
  gets `full-ci` once, when the slice is ready, and CI's Lighthouse decides. Target: home JS ≤ today (152,824 B on CI);
  the button rewrite must not grow the `AccountMenu` chunk.
- **Rationale:** CLAUDE.md (Windows chunking is advisory; CI decides).

## R14 · Delivery

- **Decision:** one branch and one PR for the slice, a commit per story; Owner reviews per group happen on the branch
  (screenshots, tunnel). Production isn't live yet, so no feature flag.
- **Rationale:** project workflow; a half-restyled `main` would only matter after launch.

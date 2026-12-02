# ADR-0015 · shadcn/ui on our design tokens for the public site (not Mantine)
- **Status:** Accepted · 2026-12-02 (Owner; slice 016 T028).

## Context
On 2026-11-15 the Owner chose Mantine for the public redesign, subject to a measurement (slice 016, US5). On 2026-11-30
the Owner reopened the choice; on 2026-12-02 they stated the goal: **"a good looking website look for every page"**,
with no specific components required.

Constraints that any library must meet:
- Public pages are server HTML (ISR). CMS blocks hold **no client components** (Next bundles every client component of
  the CMS route into the home entry chunk), and interactivity there comes from the shell script.
- The home JS budget is 153,600 B (CI, Lighthouse `resource-summary`); the home uses 152,824 B. LCP ≤ 2.0 s, CLS ≤ 0.1.
- Colours come from `src/styles/tokens.css` (Tailwind v4), with AA contrast enforced by `tokens-contrast.test.ts`.

## Measurements (Mantine)
`just mantine-measure` on the CI stack (WSL `moc-ci`), 2026-11-30, commit `ea68271`, `@mantine/core` 9.8.2, 5 runs each,
real throttling (`lighthouserc.lcp.json`). Variants per research R8 of slice 016.

| Variant | Scope | Home script (B) | LCP median `/` · `/hi` (ms) | CLS max |
|---|---|---|---|---|
| base | none | 152,824 | 794 · 838 | 0.003 |
| A | provider + styles on every page | **168,584** (+15,760, **over budget**) | 1036 · 1089 | 0.003 |
| B | base styles on every page, provider in route layouts | 152,830 | 1025 · 1094 (+~240) | 0.003 |
| C | provider + styles only in `/me`, `/auth`, `/answers/ask`, `/donate/tell-us` | 152,830 | 793 · 789 | 0.006 |

The local advisory run also showed `/me` +22.6 KB for all three variants. Reproduce with `just mantine-measure` (CI stack
only; throwaway worktree; results in `.verify/mantine-measure.tsv`).

## Options
- **A, Mantine everywhere:** the only variant that gives Mantine's look on every page, and it breaks the home budget by
  about 15.8 KB. Rejected.
- **B:** within budget in bytes, but its global stylesheet costs about 240 ms of LCP on the home page, and Mantine
  components still can't render inside CMS blocks (they need the provider and client code). Rejected.
- **C:** free on the home page, but it styles only four interactive route groups. The pages most visitors see (home,
  catalog, course, lesson, Q&A, CMS pages) keep the current look, and the site would have two styling systems. Doesn't
  meet the goal.
- **shadcn/ui (chosen):** components are copied into our source and styled with Tailwind classes on our tokens. Static
  components (button, card, badge, input, table, tabs markup…) are plain markup and render on the server, including in
  CMS blocks, at zero JS cost. Interactive ones (dialog, dropdown menu, popover, select) use Radix primitives and ship
  JS only on the route that uses them.

## Decision
Adopt **shadcn/ui on the existing Tailwind v4 tokens** for every public page, together with a site-wide visual
refresh (a new slice before 017). Mantine is not used. The staff workspace stays the branded Wagtail admin.

Rules for the adoption:
- Components live in `apps/web/src/components/ui/` (shadcn's layout), are owned and edited by us, and use only our
  tokens (`bg-surface`, `text-muted`, `bg-accent`…). shadcn's default CSS variables are mapped onto `tokens.css`, never
  added as a second palette; the AA contrast test covers every pair they use.
- Static components must stay server-renderable (no `"use client"`, no hooks) so CMS blocks and the shell can use them.
- Components that need Radix are client islands, imported only by route-local client code (the same ESLint and
  guard-test pattern as `components/search/client/*`), never by `blocks/` or `components/shell/`. Where native HTML
  does the job (`<details>`, `popover`, `<dialog>`), blocks keep using it.
- Helpers (`clsx`, `tailwind-merge`, `class-variance-authority`) may run on the server freely; any that reach a client
  chunk on the home page must fit the existing budget. The home budget stays 153,600 B; no new global provider.
- CSP is unchanged (no new origins; no runtime CSS-in-JS).

## Consequences
- The visual-refresh slice (roadmap 016a) sets the foundation (type scale, spacing, radius, shadows, refined tokens and
  dark mode), builds the shared `ui/` components, applies them to every public page, and passes `/ui-review` per page in
  en and hi with CI budgets held. Slice 017 builds `/institute` on it.
- `no-mantine.test.ts` stays as a guard that the rejected library doesn't come back by accident.
- The Mantine experiment (`scripts/experiments/mantine/`, `just mantine-measure`) stays as the record of this
  measurement; the refresh slice measures its own changes with the normal CI budgets.

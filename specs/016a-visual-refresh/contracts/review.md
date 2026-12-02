# Contract: page groups, screenshots and the review record (Slice 016a)

## Route list (`apps/web/e2e/helpers/routes.ts`)

One data-driven list shared by `ui-a11y.spec.ts` and `e2e/tools/ui-shots.ts`. Every route is visited at `/{path}`
and `/hi/{path}`. Fixtures come from the CI-stack seeds (`just seed`, `seed-courses`, `seed-videos`,
`seed-engagement`, `seed-qa`, `seed-donations`).

| Group | Routes | Needs |
|---|---|---|
| `preview` | `/dev/ui`, `/dev/blocks` | dev routes on |
| `home-shell` | `/`, `/about`, `/contact`, `/legal/privacy`, `/goals` (if seeded), phone Menu open, account menu open | — |
| `learning` | `/courses`, `/courses?subject=mathematics`, `/subjects/mathematics`, `/paths`, `/paths/first-steps`, `/courses/algebra-basics`, `/masterclass/thinking-with-shapes`, `/courses/algebra-basics/what-is-a-variable` (reader), `/courses/shapes-on-video/shapes-video` (video), `/me/learning` | signed-in learner with progress for `/me/learning` |
| `engage` | `/answers`, `/answers/demo-q01`, `/answers/ask`, `/me/questions`, search dialog open with a query, `/search?q=algebra`, `/donate`, `/donate/tell-us` | signed-in learner for ask/questions |
| `account` | `/auth/login`, `/auth/signup`, `/auth/verify`, `/auth/reset`, `/auth/error`, `/me`, `/me/security`, `/me/privacy`, re-auth form | signed-in learner |
| `states` | empty `/me/learning` (new account), `/search?q=zzzz`, `/courses?subject=…` with no match, `/no-such-page`, error page, skeletons (network delayed) | new account |

`/auth/callback`, `/cms-preview` and `/embed/video/{token}` are covered by their existing E2E and checked in
`/ui-review`, not screenshotted (they need provider or preview tokens).

## Screenshot matrix (`just ui-shots <group>`)

- Target: the CI-like production build (`just e2e-ci` stack), never the dev server.
- Each route × {360 × 800, 1280 × 800} × {en, hi} × {light, dark}, full page, animations off.
- Output: `.verify/ui-shots/<group>/<route-slug>.<lang>.<theme>.<width>.png` and an `index.html` contact sheet.
- `.verify/` is git-ignored; screenshots are never committed (seeded demo data only, no personal data).

## Owner review (clarification 2)

1. `preview`: the Owner approves before US2 starts (blocking).
2. Each later group: the agent sends the gallery link (plus `just share-tunnel` on request) when the story's commit is
   in, then continues. Objections become tasks fixed before wrap-up; foundation-level comments change tokens, not pages.
3. The final sign-off happens at `/slice-wrapup`.

## Review record (`validation.md`)

| Route | en light | en dark | hi light | hi dark | axe | Owner |
|---|---|---|---|---|---|---|
| `/` | ✅ | ✅ | ✅ | ✅ | 0 | seen 2026-12-… |

A failing `/ui-review` item is recorded with `file:line` and fixed before the route is marked ✅.

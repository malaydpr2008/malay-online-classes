# Quickstart: Site-wide Visual Refresh (Slice 016a)

## Prerequisites

- `just dev-up` (after switching to the branch: `just dev-restart`), dev seeds loaded (`just seed` and the slice seeds
  listed in [contracts/review.md](contracts/review.md)).
- For screenshots, axe and budgets: the CI-like stack (`just e2e-ci` builds it).

## Story by story

| Story | Run | Expect |
|---|---|---|
| US1 foundation + kit | open `http://127.0.0.1:3000/dev/ui` and `/hi/dev/ui`; toggle theme. `just verify --fast`. `just ui-shots preview` | every component in every state; guards and contrast test green; **Owner approves** |
| US2 shell + home + blocks | `/`, `/hi`, `/dev/blocks`, `/about` at 360 and 1280 px. `just ui-shots home-shell` | one card, button and heading style across blocks; tab bar never covers content |
| US3 learning | catalog, subject, paths, course, masterclass, lesson (reader and video), `/me/learning`. `just ui-shots learning` | one `CourseCard` everywhere; player stays sticky; reader text size works |
| US4 engage | `/answers`, `/answers/demo-q01`, search dialog (`/` key), `/search?q=algebra`, `/donate`, `/donate/tell-us`. `just ui-shots engage` | like count hidden below threshold; dialog full screen on phone; field errors announced |
| US5 account | sign up, sign in, reset, 2FA setup, privacy. `just ui-shots account` | identical fields and alerts on every form; re-auth flow unchanged |
| US6 states | new account `/me/learning`, `/search?q=zzzz`, `/no-such-page`, `/hi/no-such-page`; throttle network. `just ui-shots states` | drawings follow the theme; skeletons, no layout shift |

## Gates before the PR

```bash
just verify            # lint, types, unit (guards, contrast, kit), i18n, build, E2E incl. ui-a11y and ui-states
just gen-client        # no diff (no API change)
just lcp-compare       # advisory locally; CI decides
```

Then label the PR `full-ci` once; Lighthouse on CI must show home JS ≤ 153,600 B (target ≤ 152,824 B), LCP ≤ 2.0 s,
CLS ≤ 0.1. Record the `/ui-review` table and the Owner's approvals in `validation.md`.

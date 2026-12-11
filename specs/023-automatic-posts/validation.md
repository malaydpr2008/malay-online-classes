# Validation Record: Automatic Telegram posts (Slice 023)

Built as slices 019 to 022 were: the code is written on the first PC, every check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| SC-001, SC-004 two presses, from the menu | `e2e/workspace-telegram-automatic.spec.ts`; the owner | ✅ CI; owner ⏳ |
| SC-002 once per new page, never for old ones | `test_auto.py`, `test_auto_lessons.py` | ✅ |
| SC-003 within 2 minutes | beat of 60 s; the owner | ⏳ |
| SC-005 earlier tests and budgets | CI | ✅ |

## CI
- Quick loop (API: telegram, workspace, accounts, profiles; E2E: every `workspace-telegram` spec): two mistakes in the
  new tests and one too strict E2E check, no fault in the pages. Screenshots of the new page, the list and the draft
  were looked at. CI's worker has no media volume, so the card shows a placeholder there instead of the cover.
- Full run 48704827037 of PR #42 (API, web, contract, 3 E2E shards, 16 Lighthouse legs): every job passed.

- Main run 48712757057: `Lighthouse · article` failed once (scores 0.71, 0.88, 1.0; median below 0.9). The runner was at
  half speed in the first measurement (benchmark index 1480 against 2709), the slice changes no page code and the leg
  had passed in the PR. Only that leg was repeated; it passed.

## Deploy
`v2026.12.11-2`, seen at 05:28:55 UTC on 2026-12-11. 1,280 requests from outside (`/`, `/blog`, `/donate`, `/hi/blog`,
`/hi/donate`, every 2 s): all 200, slowest 9.7 s while the containers were replaced.

## Owner

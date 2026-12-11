# Validation Record: Telegram workspace II (Slice 022)

Built as slices 019 to 021 were: the code is written on the first PC, every check runs on GitHub's CI (no local build,
test or Docker run there).

## Success criteria

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 5,000 members in under 5 minutes | `test_member_speed.py` (500 in 30 s at 100 ms an answer) | ✅ 24.2 s on a CI runner, so about 4 minutes for 5,000 |
| SC-002 nobody twice, nobody after `/stop` | `test_member_delivery.py` | ✅ |
| SC-003 the numbers equal the answers | `test_answers.py` | ✅ |
| SC-004 each reminder once, on time | `test_reminders.py` | ✅ |
| SC-005 from the menu, by buttons | `e2e/workspace-telegram-events.spec.ts`, `e2e/workspace-telegram-messages.spec.ts`; the owner | ✅ E2E and the owner |
| SC-006 earlier tests and budgets | CI | ✅ |

## CI

Found by CI and by looking at the E2E screenshots, and fixed before the merge:
- A start time that had passed gave an error page: the length check built the announcement without a time.
- Saving an announced event unchanged corrected it in every chat: the editor sends the same text back a little different.
  Now the words themselves are compared.
- A member's name inside a sentence was a link told apart by its colour only (axe `link-in-text-block`).
- The preview stacked the three answers; Telegram shows them side by side.
- After "Delete it everywhere" the page said "0 people got it".

## Deploy

PR #41, `v2026.12.11`, live 2026-12-10 22:14:49 UTC. Watched from outside, every 2 s: `/`, `/blog`, `/donate`, `/hi/blog`,
`/hi/donate`, 1,575 requests, **all 200**: no maintenance page (PR #40) and no 404 (T003). While the containers were
replaced pages waited: up to 4.3 s at 22:13:41 and up to 10.0 s at 22:14:49.

## Owner

2026-12-11, on the live site with the real Telegram (`v2026.12.11`), by the steps of quickstart.md: the owner reports "all
working".

# Validation Record: Telegram workspace II (Slice 022)

Built as slices 019 to 021 were: the code is written on the first PC, every check runs on GitHub's CI (no local build,
test or Docker run there).

## Success criteria

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 5,000 members in under 5 minutes | `test_member_speed.py` (500 in 30 s at 100 ms an answer) | ⏳ |
| SC-002 nobody twice, nobody after `/stop` | `test_member_delivery.py` | ⏳ |
| SC-003 the numbers equal the answers | `test_answers.py`, `test_numbers.py` | ⏳ |
| SC-004 each reminder once, on time | `test_reminders.py` | ⏳ |
| SC-005 from the menu, by buttons | `e2e/workspace-telegram-events.spec.ts`, `e2e/workspace-telegram-messages.spec.ts`; the owner | ⏳ |
| SC-006 earlier tests and budgets | CI | ⏳ |

## CI

## Deploy

What to look for from outside: no maintenance page (PR #40) and no 404 on `/blog` and `/donate` (T003).

## Owner

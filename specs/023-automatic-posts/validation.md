# Validation Record: Automatic Telegram posts (Slice 023)

Built as slices 019 to 022 were: the code is written on the first PC, every check runs on GitHub's CI.

| Criterion | Measured by | Status |
|---|---|---|
| SC-001, SC-004 two presses, from the menu | `e2e/workspace-telegram-automatic.spec.ts`; the owner | ⏳ |
| SC-002 once per new page, never for old ones | `test_auto.py`, `test_auto_lessons.py` | ⏳ |
| SC-003 within 2 minutes | beat of 60 s; the owner | ⏳ |
| SC-005 earlier tests and budgets | CI | ⏳ |

## CI

## Deploy

## Owner

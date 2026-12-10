# Validation Record: Telegram workspace I (Slice 021)

Built as slices 019 and 020 were: the code is written on the first PC, every check runs on GitHub's CI (no local build,
test or Docker run there).

## Success criteria

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 a post to 10 chats | `test_delivery.py`, `e2e/workspace-telegram-posts.spec.ts`; then the owner's real groups | ⏳ |
| SC-002 nothing is sent twice | `test_delivery.py` (second press, another worker, no answer, stopped worker) | ⏳ |
| SC-003 who gets in | `test_joining.py`; E2E as a member and as a stranger | ⏳ |
| SC-004 what Telegram refuses is said in plain words | `test_limits.py`, `test_post_form.py` | ⏳ |
| SC-005 group messages leave no trace | `test_group_noise.py`: 0 queries, 0 rows, 0 log lines | ⏳ |

## CI

## Budgets

Nothing is added to a public page; "Your groups" is on the account route `/me/telegram` only.

## Real groups (quickstart)

Owed: the owner's try on the live site.

## Owner

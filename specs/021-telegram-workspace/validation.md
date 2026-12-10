# Validation Record: Telegram workspace I (Slice 021)

Built as slices 019 and 020 were: the code is written on the first PC, every check runs on GitHub's CI (no local build,
test or Docker run there).

## Success criteria

| Criterion | Measured by | Status |
|---|---|---|
| SC-001 a post to 10 chats | `test_delivery.py`, `e2e/workspace-telegram-posts.spec.ts`; then the owner's real groups | ✅ in CI for 10 chats; on the live site with the owner's 3 |
| SC-002 nothing is sent twice | `test_delivery.py` (second press, another worker, no answer, stopped worker) | ✅ |
| SC-003 who gets in | `test_joining.py`; E2E as a member and as a stranger | ✅ |
| SC-004 what Telegram refuses is said in plain words | `test_limits.py`, `test_post_form.py` | ✅ |
| SC-005 group messages leave no trace | `test_group_noise.py`: 0 queries, 0 rows, 0 log lines | ✅ |

## CI

**Merged on run 48523817818 (`126a680`, PR #37, merge `17b1956`), every job green:** API 2,670 tests · Web · Contract ·
E2E 786 passed over the three shards (one flaky, `courses-catalog.spec.ts`, passed on retry; nothing of this slice) ·
Lighthouse 16 of 16.

What the runs before it found:
- A post that was already sent opened the full form when corrected, because Wagtail's viewset passes its own form class.
  Only text and buttons are there now.
- A sent post could be deleted from the list while still in the chats: Wagtail's delete view asks about the model, not
  the row. It is refused now.
- "The old link no longer works" was said even when Telegram had refused to end it. The refusal is shown now.
- Accessibility: links inside sentences without an underline, and choices too close together, on the chat page.

Fixed along the way, not of this slice: the API closed idle connections after 2 s while the web server reuses them for 4
(`fetch failed … other side closed`, an error page now and then; run 48484384759). Gunicorn keeps them 125 s, and the
web asks a read once more on a new connection (`retryClosed`).

## Budgets

Nothing is added to a public page; "Your groups" is on the account route `/me/telegram` only.

## Real groups (quickstart)

Done by the owner on the live site (`v2026.12.10-4`), 2026-12-10, with two groups and a channel:

| Step | Result |
|---|---|
| Send to me only | ✅ arrived |
| Send now to 3 chats | ✅ all three "Sent" within 2 s |
| Correct a word | ✅ changed |
| Delete it everywhere | ✅ gone from the chats |
| Schedule | ✅ sent by itself |
| Join link, "The bot approves" | ✅ |

The posts sent were text only: a photo and link buttons were not tried on real chats (CI covers them).

What the try found, none of it caught by the tests:
- The form has one button, "Save", and didn't say that sending comes after it (PR #38).
- The staff list didn't open a post: its first column was no link (PR #39).
- "Delete it everywhere" looked like plain text, because Wagtail hides the arrow of a fold (PR #39).
- A draft had no button in the list, and the list's own Delete refused sent posts with "You don't have permission". The
  list has a "Next step" button per post and no tick boxes now (PR #39).

## Owner

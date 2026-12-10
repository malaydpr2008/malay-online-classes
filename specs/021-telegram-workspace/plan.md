# Implementation Plan: Telegram workspace I (Slice 021)

**Branch**: `021-telegram-workspace` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

The `telegram` app learns about chats (from Telegram's own notices), decides join requests from the member's account and
profile, and sends posts: composed with Wagtail's editor, checked and previewed on a page of their own, delivered chat by
chat by the default worker with one row per chat as the proof. `/me/telegram` and the bot show a member their groups.
Decisions: [research.md](research.md). Rows: [data-model.md](data-model.md).

## Technical Context

**Stack**: as slice 020. **No new package, service or secret.**

**Storage**: PostgreSQL, app `telegram` (`0003`: Chat, Topic, Membership, JoinRequest, Post, PostPhoto, PostButton,
Delivery; `0004`: the permission for Admin). Photos and documents stay in the Wagtail library.

**Scale**: tens of chats, a few posts a day, thousands of members. Group messages reach the webhook (the bot is an admin):
hundreds an hour must cost no query.

**Testing**: pytest, Vitest, Playwright with the fake Telegram, on GitHub CI only (owner, 2026-12-09).

## Constitution Check

| Principle | How this slice meets it |
|---|---|
| I. API-first | Rules in `chats`, `joining`, `posts`; the member's groups through `GET me/telegram/groups/` and the generated client |
| II. Vertical slice | Each story is DB → rules → screen → tests |
| III. Test-first | Rights, audience, join decisions, conversion to Telegram's formatting and delivery have pytest first; US1–US3 have E2E |
| IV. Bilingual | New bot texts and `me.telegram.groups.*` in en/hi; staff screens English as before |
| V. Fast, accessible | Only `/me/telegram` changes on the web; axe there; staff pages are server HTML |
| VI. Private | Strangers and group messages leave nothing; memberships only of connected members; export v7; new staff permission; audit without texts |
| VII. Ops | Same worker and beat; two more beat entries; the deploy already re-registers the webhook with the new update kinds |
| VIII. Simple | One link per chat; one task per post; the library instead of an upload store; no bot framework |
| IX. Automate | `telegram_fake` plays groups; `seed_telegram` makes chats and posts for dev |

## Screens (all under `telegram.run_telegram`)

- **Chats**: list (name, kind, people, for whom, joining, problems) · chat page (rights, audience, joining and link,
  topics, members, requests) · Add a chat.
- **Posts**: list with status filter and search · write · the post's page (preview, send to me, send, schedule, results,
  edit, pin, delete everywhere).
- **Join requests**: waiting ones from every chat.

## Tests that prove each acceptance criterion

| Spec | Test |
|---|---|
| US1; FR-013–019; SC-001, 002, 004 | `test_markup.py`, `test_post_form.py`, `test_delivery.py` (10 chats, claim by two workers, refusal, 429, no answer, restart, schedule, retry failed), `test_post_changes.py` (edit, pin, delete); `e2e/workspace-telegram-posts.spec.ts` |
| US2; FR-003–008 | `test_chats.py` (staff adds, stranger adds, rights lost, removed, supergroup move, topics), `test_chat_pages.py` |
| US3; FR-009–012; SC-003 | `test_joining.py` (audience table, stranger leaves no row, waiting, approve, gone), `test_groups_api.py`; Vitest for the card; E2E |
| US4; FR-020, 021 | `test_members.py`, `test_export_v7.py` |
| FR-023; SC-005 | `test_group_noise.py`: 0 queries, 0 rows, 0 log lines |
| FR-001, 002, 022 | `test_workspace_access.py`, the menu and attention tests |

## Delivery order
1. **US2** (chats), because everything else needs them. 2. **US1** (posts). 3. **US3** (joining). 4. **US4** (members).
5. Docs, `full-ci`, the owner's try with real groups.

## Risks
- **The editor's HTML isn't Telegram's**: one converter with its own tests; the preview shows its output, not the editor's.
- **A lost answer could double a post**: unknown results are never repeated by themselves (research R6).
- **An Admin who hasn't connected their own Telegram adds the bot and it leaves**: "Add a chat" says to connect first and
  isn't offered before that.

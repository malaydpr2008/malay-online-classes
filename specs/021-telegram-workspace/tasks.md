# Tasks: Telegram workspace I (Slice 021)

**Input**: spec, plan, research R1–R11, data-model, contracts/, quickstart. **Tests** first. Commit per story:
`feat: … (021 USx)`. Tested by CI only. **Never edit** the existing auth specs.

## Phase 1: Foundation
- [X] T001 `validation.md` (CI, Budgets, Real groups, Owner)
- [X] T002 `models.py` split as needed, migration `0003`; `0004` permission `run_telegram` for Admin; auditlog entries
- [X] T003 [P] `client.py`: file uploads, `reason`, `Outage.maybe_sent`; `test_client.py` additions (reason never in the message)
- [X] T004 [P] `fake.py`: results for the new methods, message ids, per-chat failures with a description; `telegram_fake added|join|group`
- [X] T005 [P] `limits.py`, `reasons.py` and their tests

## Phase 2: US2 · Chats (P1)
- [X] T006 `test_chats.py`, `test_group_noise.py`
- [X] T007 `chats.py` (accept, leave, rights, refresh, supergroup move, topics); `updates.py` routes the new kinds; `telegram_setup` update kinds; beat `telegram.check_chats` daily
- [X] T008 `test_chat_pages.py`; Chats list and page, audience form, topics, leave; menu group **Telegram**

## Phase 3: US1 · Posts (P1) 🎯
- [X] T009 [P] `test_markup.py`; `markup.py`
- [X] T010 `test_post_form.py`; the `Post` snippet: form, limits, targets, list; opens the post's page after saving
- [X] T011 `test_delivery.py`; `delivery.py`, tasks `telegram.deliver`, `telegram.due` (beat, each minute)
- [X] T012 `test_post_changes.py`; edit, pin, unpin, delete everywhere
- [X] T013 The post's page: preview, send to me, send, schedule, results, retry; attention kind and quick action
- [X] T014 `e2e/workspace-telegram-posts.spec.ts`

## Phase 4: US3 · Joining (P1)
- [X] T015 `test_joining.py`; `joining.py`, links, texts en/hi, `/groups`
- [X] T016 Join requests page, attention kind
- [X] T017 `test_groups_api.py`; `GET me/telegram/groups/`; client from CI
- [X] T018 `TelegramGroups.tsx`, strings, Vitest; E2E joins as a member and as a stranger

## Phase 5: US4 · Members (P2)
- [X] T019 `test_members.py`; `members.py`, mute/remove/allow back on the chat page
- [X] T020 Export v7, disconnect and deletion

## Phase 6: Wrap-up
- [X] T021 `seed_telegram`; docs: CLAUDE.md, `docs/10`, `docs/03`, `docs/04`, `docs/09-ops.md`, roadmap
- [ ] T022 `full-ci` green, validation.md, merge, live check
- [ ] T023 The owner's try with real groups (quickstart)

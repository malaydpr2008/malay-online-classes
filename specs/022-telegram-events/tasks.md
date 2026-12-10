# Tasks: Telegram workspace II (Slice 022)

**Input**: spec, plan, research R1–R10, data-model, contracts/, quickstart. **Tests** first. Commit per story:
`feat: … (022 USx)`. Tested by CI only. **Never edit** the existing auth specs.

## Phase 1: Foundation
- [x] T001 `validation.md` (CI, Speed, Deploy, Owner)
- [x] T002 `models.py`, migration `0005`, auditlog entries
- [x] T003 The web server holds pages back until the first refresh after a start (research R10); unit test; watched from outside during the deploy
- [x] T004 [P] `limits.py`: the members' window; its test
- [x] T005 [P] Shared staff helpers: next-step column, buttons back to the list, the save button's words; Posts use them; `test_workspace_access.py`: every row and page leads on
- [x] T006 [P] `fake.py`, `telegram_fake tap`, an adjustable answer time; `seed_telegram`

## Phase 2: US2 · Messages to members (P1)
- [x] T007 `test_audience.py`; `audience.py` (query, numbers, words)
- [x] T008 `test_member_delivery.py`, `test_member_speed.py`; `member_delivery.py`, task `telegram.message_members`, picking up, stop
- [x] T009 Correct and delete for members
- [x] T010 `test_message_pages.py`; the form (`?to=members`, audience, Hindi text), list, the page (numbers, weekly warning, progress, stop), menu
- [x] T011 `e2e/workspace-telegram-messages.spec.ts`, from the menu

## Phase 3: US1 · Events (P1) 🎯
- [x] T012 `test_event_text.py`; `event_text.py`, texts en/hi
- [x] T013 `test_event_pages.py`; the `Event` snippet, its list and page, announce, schedule
- [x] T014 `test_answers.py`; `answers.py`, `callback_query` in `updates.py` and `telegram_setup`, linking on connect
- [x] T015 `test_answers.py`; task `telegram.refresh_numbers`
- [x] T016 `test_reminders.py`; reminders to the chats and to people
- [x] T017 Change, notice, cancel, delete
- [x] T018 `e2e/workspace-telegram-events.spec.ts`, from the menu

## Phase 4: US3 · Saved texts (P2)
- [x] T019 `test_message_pages.py`; `SavedText`, starting from one, saving a post's text

## Phase 5: Wrap-up
- [x] T020 `test_privacy.py`, `test_answers.py`; export, disconnect, deletion, purge
- [x] T021 Attention, quick action, dashboard query ceiling
- [x] T022 Docs: CLAUDE.md, `docs/10` (§5, §6, §7, decisions O8), `docs/03`, `docs/04`, `docs/05`, `docs/09-ops.md`, roadmap
- [x] T023 Look at the E2E screenshots; `full-ci` green; validation.md; merge; watch the deploy from outside
- [ ] T024 The owner's try (quickstart)

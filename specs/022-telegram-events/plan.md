# Implementation Plan: Telegram workspace II (Slice 022)

**Branch**: `022-telegram-events` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary

Slice 021 can send a post to chats. This slice adds a second kind of receiver (members, one by one), a thing that makes
posts by itself (an event with its announcement, reminders and notices) and texts to start from. The content, form,
preview, schedule, limits and results of a post are reused, so the new code is the event, the answers to it, the audience
and the sending in batches. Decisions: [research.md](research.md). Rows: [data-model.md](data-model.md).

## Technical Context

**Stack**: as slice 021. **No new package, service, secret or JavaScript.**

**Storage**: PostgreSQL, app `telegram`, migration `0005`.

**Scale**: up to 5,000 connected members; a few events a week; hundreds of taps in a minute.

**Testing**: pytest and Playwright with the fake Telegram, on GitHub CI only (owner, 2026-12-09).

## Constitution Check

| Principle | How this slice meets it |
|---|---|
| I. API-first | Rules in `events`, `answers`, `audience`, `member_delivery`; no new public endpoint; the web app isn't touched except for T003 |
| II. Vertical slice | Each story is DB → rules → screen → tests |
| III. Test-first | Answers, reminders, audience and batches have pytest first; US1–US3 have E2E from the menu |
| IV. Bilingual | Event words and bot answers in en/hi; a Hindi version for members; staff screens English as before |
| V. Fast, accessible | Staff pages are server HTML, axe in E2E; public pages unchanged |
| VI. Private | Visitors only as a keyed code, 30 days; members' rows 90 days; export v8; only who wants messages gets them |
| VII. Ops | Same worker and beat; batches of 10 s keep emails moving; the deploy registers the new update kind |
| VIII. Simple | Members are another receiver of a post, not a second system; an event makes posts; no live counter script |
| IX. Automate | `telegram_fake tap`; `seed_telegram` makes one of each |

## Tests that prove each acceptance criterion

| Spec | Test |
|---|---|
| US1; FR-004–013; SC-003, 004 | `test_event_text.py`, `test_event_form.py`, `test_answers.py` (change, double tap, visitor, connects later, started, cancelled, 200 taps), `test_numbers.py` (throttle, last state arrives), `test_reminders.py` (each once, late server, announced late, moved, cancelled), `test_event_page.py`; `e2e/workspace-telegram-events.spec.ts` |
| US2; FR-014–019; SC-001, 002 | `test_audience.py` (the query agrees with `matches`), `test_member_delivery.py` (two workers, `/stop` midway, blocked, 429, no answer, stop, language, shared `file_id`), `test_member_speed.py` (500 in 30 s at 100 ms an answer), `test_message_pages.py`; `e2e/workspace-telegram-messages.spec.ts` |
| US3; FR-020 | `test_saved_texts.py`; part of both E2E specs |
| FR-001, 002, 022; SC-005 | `test_workspace_access.py` additions: every list row links to its page, every page back to its list |
| FR-021 | `test_export_v8.py`, `test_purge.py` |

## Delivery order
1. **Foundation**: what both stories share (T001–T006). 2. **US2** (members), since reminders to people need it.
3. **US1** (events). 4. **US3** (saved texts). 5. Docs, `full-ci`, deploy, the owner's try.

## Risks
- **A message to many can't be called back quickly**: own page, the number of people on the button, "Send to me only"
  first, **Stop sending**, delete everywhere within 48 hours.
- **Taps and posts share a group's 20 a minute**: the numbers are updated together and wait for a post's turn.
- **People turn messages off**: the weekly warning; personal reminders only for those who answered.
- **Screens that don't explain themselves** (slice 021's lesson): FR-002 is tested from the menu, and the screenshots of
  the E2E run are looked at before merging.

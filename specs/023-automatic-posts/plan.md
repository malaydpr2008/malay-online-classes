# Implementation Plan: Automatic Telegram posts (Slice 023)

**Branch**: `023-automatic-posts` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary

A task looks once a minute for pages that became public and weren't noticed yet, and makes a `Post` for each from the
page: text in both languages, the share card as its picture, a button. From there everything is slice 021's: preview,
send, schedule, results. New code: `auto.py` (what is new, what the post says), one staff page, and posts that can be in
two languages for chats. Decisions: [research.md](research.md). Rows: [data-model.md](data-model.md).

## Technical Context

**Stack**: as slice 022. **No new package, service, secret or JavaScript.** **Storage**: app `telegram`, migration `0006`.
**Testing**: pytest and Playwright with the fake Telegram, on GitHub CI only (owner, 2026-12-09).

## Constitution Check

| Principle | How this slice meets it |
|---|---|
| I. API-first | Rules in `auto.py`; no endpoint; the web app isn't touched |
| II. Vertical slice | Each story is DB → rules → screen → tests |
| III. Test-first | What is new, once only, languages and days have pytest; the way from the menu has E2E |
| IV. Bilingual | Each chat's language; staff screens English as before |
| V. Fast, accessible | Publishing does no extra work; the staff page is server HTML with axe in E2E |
| VI. Private | No personal data |
| VII. Ops | One more minute beat on the existing worker |
| VIII. Simple | An automatic post is a post; no signals, no queue of its own |
| IX. Automate | That is the slice |

## Tests that prove each acceptance criterion

| Spec | Test |
|---|---|
| US1; FR-003–006, 008, 009; SC-002, 003 | `test_auto.py` |
| US2; FR-007 | `test_auto_lessons.py` |
| US3; FR-001, 002, 005, 010 | `test_auto_pages.py`, `test_workspace_access.py` |
| SC-001, 004 | `e2e/workspace-telegram-automatic.spec.ts` |

## Risks
- **A flood after a mistake** (a rule turned on, a big import): nothing older than the rule, at most 7 days back, lessons
  once a day per course, and drafts by default.
- **A wrong text reaches the chats**: drafts by default; the post follows corrections until it is sent; "Correct" after.

# Implementation Plan: Easier to use (Slice 026a)

**Branch**: `026a-easier-to-use` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

## Summary
Fewer taps to Vidya Setu, all parts of an institute visible on a phone, a first page with the day's work as big buttons,
16 px buttons, shorter and plainer words in both languages. Then the owner's own list (delivery D).

## Technical Context
Next.js 16 web only, plus one read-only field in the API (`first_steps`: which of invite, course, send, details, page are
done) on the institute answer. No new package, service, variable or secret. **Testing**: GitHub CI only.

## Changes
| Where | Change |
|---|---|
| `shell/AccountMenu.tsx`, `shell/MenuSheet.tsx` | A "Vidya Setu" link when signed in (MenuSheet learns the session the same way, no new fetch) |
| `setu/SetuHome.tsx` | One institute, no child cards → `router.replace` into it |
| `setu/InstituteShell.tsx`, `account/AccountShell.tsx` | Tabs wrap (`flex-wrap`), no sideways scroll |
| `setu/Overview.tsx` | "Today's work" buttons by role; first steps from `first_steps`, "Hide these" kept in the browser; no "Coming soon" |
| `apps/api/setu` | `first_steps` on the institute serializer; test; schema and client |
| `ui/button.tsx`, tab classes | `md` size → `text-base`; tabs `text-base` |
| `messages/en.json`, `hi.json` | Shorter intros, everyday words; unit test of intro lengths |
| E2E | 360 px "no sideways scroll" on every Vidya Setu and My account part; taps to attendance; axe as before |

## Risks
- 16 px buttons may wrap where space is tight (tables, the attendance bar): check the E2E screenshots at 360 px.
- Straight in can surprise a person who later gets a second institute: then they see the list, as before.

## Constitution Check
Accessible (bigger letters, nothing hidden sideways), bilingual (both languages changed together, Hindi read aloud),
simple (CSS and a few links; one field in the API), API-first (the API still decides who may do what; buttons only follow
the roles it gives).

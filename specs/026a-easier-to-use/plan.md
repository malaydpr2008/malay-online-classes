# Implementation Plan: Easier to use (Slice 026a)

**Branch**: `026a-easier-to-use` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

## Summary
Fewer taps to Vidya Setu, all parts of an institute visible on a phone, a first page with the day's work as big buttons,
16 px buttons, shorter and plainer words in both languages. Then the owner's own list (delivery D).

## Technical Context
Next.js 16 web only; no API change (spec clarifications). No new package, service, variable or secret. **Testing**: GitHub CI only.

## Changes
| Where | Change |
|---|---|
| `shell/AccountMenu.tsx`, `shell/MenuSheet.tsx` | A "Vidya Setu" link when signed in (MenuSheet learns the session the same way, no new fetch) |
| `setu/SetuHome.tsx` | One open institute, no child cards, no `?list` → `router.replace` into it |
| `setu/InstituteShell.tsx`, `account/AccountShell.tsx` | Tabs wrap (`flex-wrap`), no sideways scroll |
| `setu/Overview.tsx` | "Today's work" buttons by role; first steps for a head until "Hide these" (localStorage); no "Coming soon" |
| `ui/button.tsx`, `ui/popover.tsx`, tab classes | `md` buttons, menu items and tabs → `text-base` |
| `messages/en.json`, `hi.json` | Shorter intros, everyday words; unit test of intro lengths |
| E2E | 360 px "no sideways scroll" on every Vidya Setu and My account part; taps to attendance; axe as before |

## Risks
- 16 px buttons may wrap where space is tight (tables, the attendance bar): check the E2E screenshots at 360 px.
- Straight in can surprise a person who later gets a second institute: then they see the list, as before.

## Constitution Check
Accessible (bigger letters, nothing hidden sideways), bilingual (both languages changed together, Hindi read aloud),
simple (CSS and a few links; no API change), API-first (the API still decides who may do what; buttons only follow
the roles it gives).

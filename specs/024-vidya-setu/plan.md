# Implementation Plan: Vidya Setu opens (Slice 024)

**Branch**: `024-vidya-setu` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary
A new Django app `setu` with the institutes, their people, invitations and records; an API under `/api/v1/setu/`; client
pages under `/setu/…`; the owner's two pages in `/cms-admin/`. It uses `accounts`, `telegram` and `workspace` through
public functions. Decisions: [research.md](research.md). Rows: [data-model.md](data-model.md).

## Technical Context
**Stack**: as slice 023. **No new package, service, volume or secret.** **Storage**: app `setu`, migration `0001`.
**Testing**: pytest and Playwright with the fake Telegram, on GitHub CI only (owner, 2026-12-09).

## Constitution Check
| Principle | How this slice meets it |
|---|---|
| I. API-first | Rules in `setu.services`, `setu.step`; the web reads `gate` and `roles` and decides nothing |
| II. Vertical slice | Each story is DB → rules → screen → tests |
| III. Test-first | Rules, last head, code, tenancy have pytest; the ways through the pages have E2E |
| IV. Bilingual | Pages, alerts and emails in both languages; staff screens English as before |
| V. Fast, accessible | Own chunks behind a guard test; axe in E2E |
| VI. Private | 404 for outsiders, code for heads, paper for the owner only, deletion dates, export |
| VII. Ops | One daily beat on the existing worker; nothing new on the server |
| VIII. Simple | Paper in the database, step in the session, roles in an array; no row level security yet (R1) |
| IX. Automate | The other-institute test reads the address list, so new addresses are tested by themselves |

## Structure
`apps/api/setu/`: `models`, `services` (apply, decide, people, invites), `step` (code), `gate` (who may do what),
`papers`, `notify`, `api`, `urls`, `workspace_views`, `wagtail_hooks`, `privacy`, `tasks`, `templates/setu`, `tests`.
`apps/web/src/`: `lib/setu.ts`, `components/setu/*`, `app/[locale]/(site)/vidya-setu`, `app/[locale]/(site)/setu/…`.

## Tests that prove each acceptance criterion
| Spec | Test |
|---|---|
| US1; FR-001–007 | `test_applying.py`, `test_workspace.py`, `e2e/setu.spec.ts` |
| US2; FR-008–012 | `test_people.py`, `test_invites.py`, `e2e/setu.spec.ts` |
| US3; FR-013 | `test_step.py`, `e2e/setu.spec.ts` |
| US4; FR-016 | `test_workspace.py` |
| FR-014, 015; SC-003 | `test_apart.py` (every address of `setu/urls.py`), `test_source.py` |
| FR-017 | `test_privacy.py` |
| FR-018–020; SC-005 | `e2e/setu.spec.ts`, `tests/unit/setu-guards.test.ts` |
| SC-004 | the existing specs, unchanged |

## Risks
- **A new address forgets the check**: `test_apart.py` fails for an address whose view isn't an `InstituteView`.
- **A head is locked out** (phone lost): another head, or the owner's link for a new head.
- **A link goes to the wrong person**: one use, 7 days, the heads are told who accepted, Remove.

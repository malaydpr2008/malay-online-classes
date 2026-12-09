# Implementation Plan: Member profiles (Slice 019)

**Branch**: `019-member-profiles` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/019-member-profiles/spec.md`

## Summary

Collect the phone without touching sign-up, and let members tell us more, all optional. A hidden **welcome card**
in the site shell (server HTML, revealed by the shell script when the session says `ask_phone`) leads to a one-field
page `/me/welcome`; **Later** is final. `/me` keeps everything and gains "Member since" and **More about you** (owner-
editable questions, bio). Answers live in a new app `profiles` (questions, choices, answers; choices stored by key).
Reports → Learners gains phone and profile filters, the profile on the Learner page and a CSV; Admins edit the
questions in Settings. Export and deletion cover the new data. Decisions: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2, DRF, Wagtail 8.1); TypeScript strict (Next.js 16).

**Primary Dependencies**: existing only: DRF + drf-spectacular, Wagtail `ModelViewSet` + modelcluster (inline
choices), django-auditlog, `django.contrib.postgres` (`ArrayField`, GIN). Web: next-intl, the component kit. No new
package (research R3).

**Storage**: PostgreSQL. `accounts` migration (3 fields on `User`); new app `profiles` (3 tables) with a data
migration for the starting questions and the Admin permissions (research R8).

**Testing**: pytest (phone normaliser; session `ask_phone`; prompts; profile GET/PUT validation and fallback;
privacy over every endpoint; export v5; deletion; Learners filters, CSV, audit, permissions; questions admin and
log; guard registration). Vitest (shell script: card reveal rules, Later POST path in the schema; `/me/welcome`
form). Playwright `e2e/profile.spec.ts` (US1, US2, SC-002 in en/hi) and `e2e/workspace-profiles.spec.ts` (US3, US4);
existing auth specs untouched.

**Target Platform**: the home server (production VM) and the dev VM.

**Project Type**: web application (`apps/api`, `apps/web`, `packages/api-client` regenerated).

**Performance Goals**: no change to public budgets (home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1); the card is
fixed-position server HTML with ~40 lines of shell script. Learners report < 1 s at 10,000 accounts with three answer
filters (SC-005). `/me/profile` GET in one query for questions+choices and one for answers.

**Constraints**: D6 (nothing forced), D7 (sign-up untouched), FR-019 (no data to other accounts), staff screens
English, member screens en/hi.

**Scale/Scope**: ~10 questions, thousands of members (10,000 in the load check).

## Constitution Check

| Principle | How this slice meets it |
|---|---|
| I. API-first | Every rule in the API (`ask_phone`, normalising, validation, filters); web uses the generated client; the shell's one new POST uses the allowed plain `fetch`, its path tested against the schema |
| II. Vertical slice | Spec → plan → tasks; DB → API → UI → tests per story |
| III. Test-first | Domain rules (phone, answers, privacy, filters) have pytest first; every story has E2E |
| IV. Bilingual | All member strings en/hi (`me`, `welcome` namespaces); questions en/hi with fallback |
| V. Fast, accessible | Card is shell HTML (no JS chunk, no CLS); `/me` additions route-local; axe on `/me`, `/me/welcome` |
| VI. Private | Phone/answers only to the member and `workspace.view_learners`; audited look-ups, exports, question edits; export + deletion; consent unchanged (no new purpose: the answers are part of the account, the Privacy Policy text gains the list) |
| VII. Ops | No new service or env var |
| VIII. Simple | No new package; one-choice `shown_if`; two-field wording instead of wagtail-localize |
| IX. Automate | `just seed-profiles` (dev/CI), the load check reuses `just workspace-load` |

Post-design re-check: no violations; nothing in Complexity Tracking.

## en/hi strings

- `me` (client, account pages): More about you, Member since, the reminder, bio, save states, errors.
- `welcome` (**server-only**, like `staff`): card title, Add, Later, the `/me/welcome` page text, phone hint
  ("10 digits, or + and your country code").
- Question wording is data (migration, en/hi). The legal Privacy Policy page (CMS) gets a sentence on profile
  details: an owner content edit, listed in validation.md, not code.

## API endpoints

[contracts/me-profile.md](contracts/me-profile.md): `GET me/session/` (+`ask_phone`), `GET/PATCH me/` (+`bio`,
prompts), `POST me/prompts/`, `GET/PUT me/profile/`. Workspace screens: [contracts/workspace.md](contracts/workspace.md).

## Tests that prove each acceptance criterion

| Spec | Test |
|---|---|
| US1 1–6, 8; FR-003–008 | `accounts/tests/test_session.py` (`ask_phone` truth table), `test_phones.py`, `test_prompts.py`; Vitest `enhance-script` (reveal, hidden on `/auth/*` and `/me/welcome`, Later POST); E2E card → Add → saved → back; Later; old account without phone |
| US1 7; FR-001; SC-003 | Existing `e2e/auth*.spec.ts` and `accounts/tests/test_auth*.py` unmodified (wrap-up: `git diff main -- <those files>` empty) |
| US2; FR-009–014 | `profiles/tests/test_api.py` (kinds, shown_if, clear, limits, fallback, archived), Vitest form; E2E answer/save/reload in en and hi |
| FR-002; SC-002 | E2E: visitor and empty-profile member open home, course, lesson, article, Answer, donate: content visible, no redirect |
| US3; FR-015–017 | `workspace/tests/test_learners_profiles.py` (each filter, combinations, hidden answers, CSV rows/columns, audit, Reviewer refused); E2E filter + CSV |
| US4; FR-018 | `profiles/tests/test_admin.py` (Admin only, log entries, archive keeps answers, rename keeps answers); E2E add a question → on `/me` |
| US5; FR-019–022; SC-004 | `profiles/tests/test_privacy.py` (every `/api/v1/` URL as another member: no phone/email/bio/answers), export v5, deletion cascade |
| FR-024 | `NOT_CONTENT` entries; schema contract job |
| SC-005 | `just workspace-load --volume` timing in validation.md |
| SC-006 | CI Lighthouse (`full-ci` label) |

## Performance budgets

The card adds hidden HTML (~600 B) and a small shell handler: HTML bytes, not JS. No client provider, no new client
namespace in `LocaleDocument`. `/me` and `/me/welcome` are account routes (client components already route-local).
CLS: the card is `position: fixed`, shown after load. Measured by CI Lighthouse with the `full-ci` label.

## Project Structure

### Documentation (this feature)
```
specs/019-member-profiles/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md · validation.md
├── checklists/requirements.md
└── contracts/me-profile.md · contracts/workspace.md
```

### Source Code (repository root)
```
apps/api/accounts/      phones.py (new), models.py (+3 fields), serializers.py, views.py (session, prompts),
                        urls.py, privacy.py (v5, calls profiles.privacy), migrations/00xx
apps/api/profiles/      new app: models, services (save_answers), selectors (questions_for, answers_of, matching),
                        api (views, serializers), privacy, admin_views (ModelViewSet), wagtail_hooks, apps
                        (auditlog), migrations/0001, 0002_starting_questions, management/commands/seed_profiles,
                        tests/
apps/api/workspace/     learners.py (filters, CSV rows), views.py (LearnersView, LearnerView), templates, menu.py
apps/api/core/tests/    test_no_lost_content.py (NOT_CONTENT)
apps/web/src/components/shell/   PhoneCard.tsx (new), SiteShell.tsx, enhance-script.ts (phone handler)
apps/web/src/app/[locale]/(site)/me/welcome/page.tsx (new)
apps/web/src/components/account/  PhoneWelcome.tsx (new), ProfileDetails.tsx (new), ProfileForm.tsx (+ Member since,
                                  reminder), lib/me.ts (profile, prompts)
apps/web/messages/en.json, hi.json   me.*, welcome.*
apps/web/e2e/profile.spec.ts, workspace-profiles.spec.ts (new)
packages/api-client/      regenerated
justfile                  seed-profiles
```

## Delivery order (stories)

1. **US5 foundation + US1** (P1): `User` fields, phone normaliser, session `ask_phone`, prompts, card + shell,
   `/me/welcome`, privacy tests, export v5. Demo: sign up → card → phone saved.
2. **US2** (P2): `profiles` app, starting questions, `GET/PUT me/profile/`, More about you on `/me`.
3. **US3** (P2): Learners filters, Learner page, CSV, audit, load check.
4. **US4** (P3): Settings → Profile questions.
5. Wrap-up: docs (`docs/10`, CLAUDE.md section), validation.md, `full-ci`.

## Risks

- **Hydration of the card** (React error 418 if the script edits server markup): follow StaffLinks exactly (no
  `<template>`, `suppressHydrationWarning` on what the script touches).
- **Mobile overlap**: the card sits above the tab bar and must not cover the Edit pill or the WhatsApp button:
  full width on phones above the tab bar; the Edit pill moves up while the card shows (one CSS rule).
- **Old accounts see the card at once after deploy** (owner's choice): expected; Later is one tap.
- **Phone input variety**: covered by a table test of real Indian formats; anything unknown is refused with help
  text, never silently changed.

## Complexity Tracking

None.

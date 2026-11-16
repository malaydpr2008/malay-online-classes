# Implementation Plan: Admin Workspace & Dashboard (Slice 015)

**Branch**: `015-admin-workspace` | **Date**: 2026-11-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/015-admin-workspace/spec.md`

## Summary

The Wagtail admin becomes the one staff workspace. A new Django app `workspace` adds: the site's branding; a dashboard
with "Needs your attention", KPIs and a "Getting started" checklist; a menu grouped by job; a course analytics report
with a per-lesson funnel and download; and read-only Learners and Audit pages. Every number is derived at request time
from existing tables through the existing public rules and cached for five minutes. No public page, API, script or
style changes, and no new dependency or service.

## Technical Context

**Language/Version**: Python 3.13 (API only). No TypeScript except one Playwright spec.

**Primary Dependencies**: Django 5.2, Wagtail 8.1 (admin hooks, `ReportView`, `SubmenuMenuItem`, `UserProfile`),
django-auditlog, django-allauth (sign-in methods, TOTP). **No new dependencies.**

**Storage**: PostgreSQL: no new table with rows. One permission-only model (`workspace.Access`), two new `AuthEvent`
kinds, preferences in Wagtail's `UserProfile.dismissibles` (research R3), and indexes on `LessonProgress` only if T006
measures a need. Django cache (Redis DB 3) for five-minute results.

**Testing**: pytest (rules, permissions, numbers against independent counts, query counts), one Playwright spec with
axe; `just verify`.

**Target Platform**: the existing API container (`/cms-admin/`), production behind Caddy and Cloudflare.

**Project Type**: web application (monorepo); this slice touches `apps/api` and one E2E spec.

**Performance Goals**: dashboard server time < 1 s with the demo seed, < 2 s with 10,000 Learners and 500,000 progress
rows (SC-002); a bounded number of queries per dashboard load (asserted in tests).

**Constraints**: nothing widens a permission; no Learner name or email outside Super Admin/Admin; public pages
untouched (home JS ≤ 150 KB, CLS ≤ 0.1, LCP ≤ 2.0 s unchanged); staff screens in English.

**Scale/Scope**: 5 roles, 6 menu groups, 5 attention kinds, 4 KPIs, 7 checklist steps, 2 report pages + 2 lookup pages.

## Constitution Check

| Principle | Status | How |
|---|---|---|
| I. API-first, one backend | Pass | The staff workspace is the backend's own admin (as in slices 002–010). No rule moves to a UI: numbers come from `learning`, `courses.public`, `engagement.selectors`, `qa`, `donations`, `videos`, `ytsync`. Public API unchanged (`just gen-client` gives no diff) |
| II. Vertical slices via Spec Kit | Pass | Spec → plan → tasks; five independently testable stories |
| III. Test-first where it matters | Pass | Numbers, period boundaries, scoping and permissions are tested against independent counts before the views |
| IV. Bilingual, structured content | Pass | No public string. Staff screens are English, as every earlier admin screen (spec, Assumptions). Course titles show in English (the source language) |
| V. Premium, accessible, fast | Pass | Branding in both themes with AA contrast (tested), 360 px, keyboard, axe; time targets measured |
| VI. Secure and private by default | Pass | Permission per screen, Instructor scoping in queries, no personal data in analytics or downloads, look-ups and downloads audit-logged, 2FA policy untouched |
| VII. Self-hosted, reproducible ops | Pass | No new service or variable; additive migrations; gate parity unchanged |
| VIII. Simplicity, boring technology | Pass | No dependency, no summary tables, no client framework: server-rendered templates and one stylesheet |
| IX. Automate repetition | Pass | One menu table and one attention registry that later slices (institute) extend; a volume seed and `just workspace-load` for the time check |

No violation, so Complexity Tracking is empty.

## Project Structure

### Documentation

```text
specs/015-admin-workspace/
├── spec.md
├── plan.md
├── research.md          # R1–R10
├── data-model.md        # permissions, preferences, derived shapes, audit kinds
├── contracts/
│   └── workspace.md     # admin URLs, permission per URL, menu table, role matrix
├── quickstart.md        # how to see and check each story
├── checklists/requirements.md
├── tasks.md
└── validation.md        # written during the slice
```

### Source Code

```text
apps/api/workspace/                    # new app, listed before wagtail.admin
├── apps.py
├── models.py                          # Access (permission-only)
├── migrations/0001_access.py, 0002_grant_roles.py
├── periods.py                         # 7/30/90-day ranges in Asia/Kolkata, previous period
├── metrics.py                         # KPIs, course report, lesson funnel (research R6)
├── attention.py                       # registry of attention kinds; counts(request), memoised
├── checklist.py                       # steps derived from data (R8)
├── preferences.py                     # period + checklist state (R3)
├── scope.py                           # which courses a viewer may see (Instructor rule)
├── learners.py                        # listing queryset, detail facts
├── audit.py                           # merged audit rows, kinds, keyset paging
├── menu.py                            # GROUPS table + construct_main_menu
├── panels.py                          # AttentionPanel, KpiPanel, ChecklistPanel
├── views.py                           # CourseAnalyticsView, CourseFunnelView, LearnersView, LearnerView, AuditView
├── wagtail_hooks.py                   # panels, menu, urls, global css
├── templates/wagtailadmin/{base,admin_base,skeleton,404}.html   # branding blocks only
├── templates/workspace/…              # panels and pages
├── static/workspace/{workspace.css,logo.png,favicon.png}
├── management/commands/seed_workspace.py                         # dev/CI only (refuse_in_production): staff per role,
│                                                                 # patterned progress; --volume for SC-002
└── tests/                             # test_periods, test_metrics, test_scope, test_attention, test_checklist,
                                       # test_menu, test_permissions, test_dashboard, test_reports, test_learners,
                                       # test_audit, test_branding, test_public_unchanged
apps/api/accounts/models.py            # AuthEvent.Kind: LEARNER_VIEWED, REPORT_EXPORTED (+ migration)
apps/api/{engagement,qa,donations,videos,ytsync}/wagtail_hooks.py   # each registers its attention kind; no rule moves
apps/api/sharing/wagtail_hooks.py      # Shares stays in Reports (unchanged position rule: the table in menu.py)
apps/api/config/settings/base.py       # INSTALLED_APPS
apps/web/e2e/admin-workspace.spec.ts   # dashboard, menu per role, report, 360 px, axe (both themes)
scripts/workspace-load.py + justfile   # `just workspace-load`: dashboard and report timings on the volume seed
docs/                                  # 04 (Reports access), 05 (workspace IA), 08 (status, 011–013 deferred), CLAUDE.md
```

**Structure Decision**: one new app owns everything about the workspace's shape (panels, menu, reports). The apps
that own the waiting work keep owning its rules: each registers an attention kind (`label`, `count(user)`, `url`,
`allowed(user)`) built on its own selectors and permission policy, so the dashboard can never disagree with a queue.

## Performance budgets

- **Public site:** no file under `apps/web/src` changes, and no public API response changes. SC-008 is shown by the
  CI Lighthouse job's numbers before and after (recorded in `validation.md`) and by `test_public_unchanged` (OpenAPI
  schema identical; no new URL outside `/cms-admin/`).
- **Dashboard:** at most 12 queries for the three panels with a warm cache and at most 25 cold (asserted with
  `django_assert_max_num_queries`); every number cached for 5 minutes per (metric, period, scope).
- **Reports:** course list is two grouped queries regardless of the number of courses; paging at 50 rows.
- **Measured** with `just workspace-load` on `seed_workspace --volume` (10,000 Learners, 500,000 progress rows): cold and
  warm times for the dashboard, course report, one funnel, Learners search. Indexes are added only if needed (R6).

## en/hi strings

None. No public string is added, so `apps/web/messages/*.json` are untouched and `just i18n-check` is unaffected. Staff
screens are English (spec, Assumptions); course and lesson titles shown in reports are the English source titles.

## API endpoints

None. The OpenAPI schema and `packages/api-client` do not change (`just gen-client` must produce no diff; checked in
`test_public_unchanged` and at wrap-up). The new admin URLs are listed in [contracts/workspace.md](contracts/workspace.md).

## Tests that prove each acceptance criterion

| Criterion | Proof |
|---|---|
| US1.1–1.3, FR-001–003 | `test_attention.py`: seeded waiting items per kind → counts and filtered URLs per role (Admin, Reviewer, Instructor own courses, Editor); empty state |
| US1.4–1.6, FR-004–006, SC-003 | `test_metrics.py`: hand-built Learners and progress; each KPI equals an independent Python count; previous-period change; Visitor data absent by construction; non-public lessons ignored; `test_periods.py`: Asia/Kolkata day edges (00:30 IST) |
| US1.5 | `test_dashboard.py`: `?period=7` changes numbers and is remembered on the next request |
| US1.7, SC-007 | `test_permissions.py`: every new URL × five roles (+ anonymous, + staff without 2FA) against the role matrix; responses for Editor/Reviewer/Instructor contain no Learner email or name |
| US2.1, FR-011 | `test_branding.py`: logo, favicon, title in the rendered dashboard and 404; logo file equals the web logo; colour pairs ≥ 4.5:1 in both themes |
| US2.2–2.5, FR-012–015, SC-004 | `test_menu.py`: menu tree per role equals the table; every visible item's URL answers 200; `test_every_item_is_grouped`; queue counts in labels |
| US2.6, FR-016, SC-009 | E2E `admin-workspace.spec.ts`: 360 px no sideways scroll; keyboard to the first attention link; axe serious = 0 in light and dark |
| US3, FR-008–010, SC-006 | `test_checklist.py`: on a `setup_site`-only database all steps open; each step ticks after its data change (7 of 7); hidden when complete; dismiss and restore; not shown to other roles |
| US4.1–4.3, 4.5–4.6, FR-017–019 | `test_metrics.py`: the 10 / 6 / 3 course → 10 started, 3 completed, 30 %, drop-off lesson 2; period and all-time; hidden/unpublished/left-playlist lessons excluded; fewer than 5 → no rate |
| US4.4, FR-020, FR-022 | `test_scope.py` + `test_reports.py`: Instructor sees own course only, other course 404/403, no names in HTML or download |
| US4.7, FR-021 | `test_reports.py`: CSV rows equal the screen's numbers; header has no personal column; an audit entry is written |
| US5.1–5.2, FR-023–024 | `test_learners.py`: search by partial name/email; columns; detail shows account facts and no progress; no form or POST route |
| US5.3–5.4, FR-025–026 | `test_audit.py`: look-up and download recorded; merged list newest first; filters; comment text never present |
| US5.5–5.6, FR-027 | `test_permissions.py`; deleted account not listed |
| FR-028–029, SC-008 | `test_public_unchanged.py`; `accounts/tests/test_admin_2fa.py` and `cms/tests/test_admin_policy.py` still pass unchanged; CI Lighthouse values recorded |
| SC-001, SC-005 | E2E: after sign-in the dashboard shows attention counts and new Learners without navigation; each queue is one click |
| SC-002 | `just workspace-load` on the volume seed, recorded in `validation.md` |

## Complexity Tracking

No constitution violations.

## Production impact (home-cloud coordination)

No Contract change and no request to the server agent: no new service, variable, volume, port, CSP origin or public
route. Migrations are additive and the previous release runs on the migrated database, so the server's automatic return
to the previous version keeps working. After the merge passes the server's gate the workspace changes go live by
themselves; the owner then sees the "Getting started" checklist on the real site. One Log line is appended to
`docs/07-coordination.md` (by PR in home-cloud) after the merge.

## CI cost

API tests grow by one app (seconds). One new E2E spec, in `desktop-chromium` plus a single phone-width test. No new
Lighthouse URL. The `full-ci` label is added once, at wrap-up.

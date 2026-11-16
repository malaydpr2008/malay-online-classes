# Tasks: Admin Workspace & Dashboard (Slice 015)

**Input**: `specs/015-admin-workspace/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Rule tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Create the `workspace` app (`apps/api/workspace/`: `apps.py`, `models.py`, `tests/`, `templates/`, `static/workspace/`) and list it in `INSTALLED_APPS` **before** `wagtail.admin` in `apps/api/config/settings/base.py`
- [X] T002 [P] Add `Access` (permission-only, four permissions) in `apps/api/workspace/models.py` with migration `0001_access.py`, and `0002_grant_roles.py` granting them as `data-model.md` (reversible); test in `apps/api/workspace/tests/test_permissions.py::test_grants`
- [X] T003 [P] Add `AuthEvent.Kind.LEARNER_VIEWED` and `REPORT_EXPORTED` in `apps/api/accounts/models.py` (+ migration) and cover them in `apps/api/accounts/tests/` (append-only rule still holds)
- [X] T004 Read each queue's existing permission policy (`engagement`, `qa`, `donations`, `videos`, `ytsync` `wagtail_hooks.py`) and whether Instructor has `wagtailadmin.access_admin`; correct the role matrix in `contracts/workspace.md` and the table in `spec.md` FR-013 where the code differs (the code wins: no permission is widened or narrowed); record the result in `validation.md` § Permissions found

## Phase 2: Foundational (blocks all stories)

- [X] T005 Spike, recorded in `validation.md` § Spike: (a) the colour custom properties of Wagtail 8.1 and AA contrast for navy/amber in both themes; (b) `UserProfile.dismissibles` holds our two keys through the built-in endpoint (else add `StaffPreference`, research R3); (c) "Pages" keeps its explorer inside a submenu (else the R4 fallback, and amend the spec's wording)
- [X] T006 Add `seed_workspace` (`apps/api/workspace/management/commands/seed_workspace.py`, `refuse_in_production`): one staff user per role with TOTP (prints email and secret), Learners with the 10 / 6 / 3 pattern on one course, one waiting item of each attention kind; `--volume` adds 10,000 Learners and 500,000 progress rows; `just seed-workspace`; measure the uncached KPI and report queries on the volume and decide the two `LessonProgress` indexes (research R6), recorded in `validation.md`
- [X] T007 [P] Write `apps/api/workspace/tests/test_periods.py` and implement `apps/api/workspace/periods.py` (7/30/90 and all time, Asia/Kolkata day edges, previous period)
- [X] T008 [P] Write `apps/api/workspace/tests/test_scope.py` and implement `apps/api/workspace/scope.py`: the public courses a viewer may see (all for `view_course_analytics` + Admin/Super Admin; own for an Instructor; none otherwise)
- [X] T009 [P] Implement `apps/api/workspace/preferences.py` (period, checklist state) per the T005 result, with tests
- [X] T010 Write `apps/api/workspace/tests/test_attention.py` (registry, memoised per request) and implement `apps/api/workspace/attention.py` (`register`, `items(request)`, `counts(request)`)

**Checkpoint**: `just verify --fast`.

## Phase 3: User Story 2 - Branding and a menu by job (P1)

- [X] T011 [P] [US2] Branding templates `apps/api/workspace/templates/wagtailadmin/{base,admin_base,skeleton,404}.html`, `static/workspace/{logo.png,favicon.png,workspace.css}`, `insert_global_admin_css` in `apps/api/workspace/wagtail_hooks.py`; `tests/test_branding.py` (logo, favicon, title rendered; logo equals `apps/web/public/logo.png`; contrast ≥ 4.5:1 in both themes)
- [X] T012 [US2] Write `apps/api/workspace/tests/test_menu.py` (tree per role equals `contracts/workspace.md`; every visible item answers 200; `test_every_item_is_grouped`; counts in labels) and implement `apps/api/workspace/menu.py` (`GROUPS`, `construct_main_menu`); add the "Users and roles" link to `/admin/` under Settings
- [X] T013 [US2] Move the per-queue menu counts to `workspace.attention.counts(request)` in `apps/api/engagement/wagtail_hooks.py`, `apps/api/qa/wagtail_hooks.py` and `apps/api/donations/wagtail_hooks.py` (same numbers, one read per request); existing admin tests stay green
- [X] T014 (done with T030, from screenshots) [US2] `/ui-review` of `/cms-admin/` menu and chrome in light and dark at 360 px and desktop; fix what it finds

**Checkpoint**: `just verify --fast`; commit `feat: workspace branding and grouped menu (015 US2)`.

## Phase 4: User Story 1 - Dashboard: attention and KPIs (P1) 🎯 Acceptance

- [X] T015 [P] [US1] Register the five attention kinds in their own apps (`engagement`, `qa`, `donations`, `videos`, `ytsync` `wagtail_hooks.py`), each built on its own selector and policy, with a filtered queue URL; extend `tests/test_attention.py` per role (Admin, Reviewer, Instructor own courses, Editor) and the empty state
- [X] T016 [P] [US1] Write `apps/api/workspace/tests/test_metrics.py` (KPI part: each number equals an independent count; change, "new", zero; non-public lessons ignored) and implement the KPIs in `apps/api/workspace/metrics.py` with the five-minute cache
- [X] T017 [US1] Implement `apps/api/workspace/panels.py` (`AttentionPanel`, `KpiPanel`) and `construct_homepage_panels` in `apps/api/workspace/wagtail_hooks.py` (keeps Wagtail's review and recent-edits panels; removes site summary, upgrade notice, what's new); templates in `apps/api/workspace/templates/workspace/panels/`; `tests/test_dashboard.py` (period switch remembered, as-of time, "signed-in Learners only" note, query ceilings 12 warm / 25 cold)
- [X] T018 [US1] Extend `tests/test_permissions.py`: dashboard content × five roles + anonymous + staff without 2FA; no KPI or Learner number for Editor, Reviewer, Instructor

**Checkpoint**: `just verify --fast`; commit `feat: workspace dashboard with attention and KPIs (015 US1)`.

## Phase 5: User Story 3 - Getting started (P2)

- [X] T019 [P] [US3] Write `apps/api/workspace/tests/test_checklist.py` (a `setup_site`-only database: 7 open; each step ticks after its data change; optional steps; hidden when complete; "all set" once) and implement `apps/api/workspace/checklist.py`
- [X] T020 [US3] `ChecklistPanel` in `apps/api/workspace/panels.py` + template, dismiss and restore through the preference store; shown only with `view_kpis`; tests in `tests/test_dashboard.py`

**Checkpoint**: `just verify --fast`; commit `feat: getting started checklist (015 US3)`.

## Phase 6: User Story 4 - Course analytics (P2)

- [X] T021 [P] [US4] Extend `tests/test_metrics.py` (10 / 6 / 3 → 10 started, 3 completed, 30 %, drop-off lesson 2; period and all time; excluded lessons; fewer than 5 → no rate; language versions counted once) and implement `course_report()` and `lesson_funnel()` in `apps/api/workspace/metrics.py`
- [X] T022 [US4] `CourseAnalyticsView` (listing, ordering, period, CSV/XLSX export) and `CourseFunnelView` in `apps/api/workspace/views.py`, URLs and Reports menu item in `apps/api/workspace/wagtail_hooks.py`, templates; `tests/test_reports.py` (numbers on screen = download; no personal column; Instructor scope; other course refused; `report_exported` written)
- [X] T023 [US4] Link each top course on the KPI panel to its funnel; empty states (no Learners yet, Instructor without a course)

**Checkpoint**: `just verify --fast`; commit `feat: course analytics report (015 US4)`.

## Phase 7: User Story 5 - Learners and audit (P3)

- [X] T024 [P] [US5] Write `apps/api/workspace/tests/test_learners.py` and implement `apps/api/workspace/learners.py` + `LearnersView`, `LearnerView` (search, filters, read-only account facts and **no per-person progress**, "Edit in system admin" link, `learner_viewed` written, no POST route)
- [X] T025 [P] [US5] Write `apps/api/workspace/tests/test_audit.py` and implement `apps/api/workspace/audit.py` + `AuditView` (merged `AuthEvent` + auditlog rows, newest first, keyset paging, filters; no comment text)
- [X] T026 [US5] Reports menu items and URLs for both; extend `tests/test_permissions.py` (every new URL × roles; SC-007 scan: no Learner email or name in any response for Editor, Reviewer, Instructor)

**Checkpoint**: `just verify --fast`; commit `feat: learners and audit in the workspace (015 US5)`.

## Phase 8: Polish & cross-cutting

- [X] T027 [P] `apps/api/workspace/tests/test_public_unchanged.py`: the OpenAPI schema is identical to `packages/api-client/schema.yml`, no URL outside `/cms-admin/` was added, `just gen-client` gives no diff
- [X] T028 [P] E2E `apps/web/e2e/admin-workspace.spec.ts` on the CI stack (`seed_workspace` added to `compose.ci.yml`'s API command): Admin signs in with TOTP → attention counts and KPIs without navigation (SC-001); each queue one click (SC-005); menu per role for Admin and Reviewer; course report and funnel; 360 px without sideways scroll; axe serious = 0 in light and dark
- [X] T029 [P] `scripts/workspace-load.py` + `just workspace-load`: cold and warm times for the dashboard, course report, one funnel and a Learners search on `seed_workspace --volume`; record in `validation.md` (SC-002)
- [X] T030 `/ui-review` of the dashboard, both reports and the Learner page; fix what it finds
- [X] T031 [P] Docs: `docs/04-roles-permissions.md` (Reports and Audit access, the four permissions), `docs/05-information-architecture.md` (workspace menu and dashboard), `docs/08-slice-roadmap.md` (015 scope and status; 011–013 deferred; Umami moved to "Later"), `CLAUDE.md` § Workspace (attention registry, menu table, metrics rules)
- [ ] T032 `just verify` (with E2E); `/slice-wrapup` (converge, validation, PR with `full-ci`, merge on green, one Log line in home-cloud `docs/07-coordination.md`)

## Dependencies

- Phase 1 → Phase 2 → stories. T004 before T012 and T015 (the matrix they test). T005 before T009, T011, T012.
- US2 (menu) before US1's panels is a convenience, not a need: US1 can ship without the grouped menu.
- US3 and US4 need the dashboard hook from T017. US5 needs only Phase 2.
- T013 needs T010. T023 needs T017 and T022. T028 needs every story.

## Parallel opportunities

- T002, T003 in Phase 1; T007, T008, T009 in Phase 2.
- T015 and T016; T019 with T021; T024 with T025; T027, T028, T029, T031 in Phase 8.

## Implementation strategy

1. Phases 1–2, then **US2 + US1** together are the acceptance ("the admin sees the KPIs on login") and already give
   the owner a professional first screen on the live site.
2. US3 next, because production is empty today.
3. US4 and US5 are independent and can ship in either order.
4. One commit per story, `just verify --fast` after each, `just verify` before the PR.

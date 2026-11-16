# Validation: Admin Workspace & Dashboard (Slice 015)

Measured on the first PC (Windows 11, Docker Desktop) on 2026-11-15/16. This PC's results are for development only
(home-cloud D17); the server's deploy gate decides what goes live.

## Permissions found (T004)

Read from the code before building, so the slice shows existing rights and widens none:

| Queue / screen | Permission | Roles that hold it |
|---|---|---|
| Comments to review | `engagement.moderate_comment` | Super Admin, Admin, Reviewer |
| Suggested questions | `qa.review_suggestion` | Super Admin, Admin, Content Editor, Reviewer |
| Donation reports | `donations.review_donationintent` | Super Admin, Admin |
| Videos (change) | `videos.change_videoasset` | Super Admin, Admin, Content Editor (Reviewer: view only) |
| YouTube sync | `ytsync.*_playlistlink` | Super Admin, Admin, Content Editor, Reviewer |
| Shares report | `sharing.view_shareevent` | Super Admin, Admin |
| The staff admin itself | `wagtailadmin.access_admin` | Super Admin, Admin, Content Editor, Reviewer. **Not Instructor** |

Two findings changed the approved spec (both recorded in `spec.md` § Clarifications):

1. **Instructors have no staff-admin access**, on purpose: `cms/tests/test_permissions.py` and
   `courses/tests/test_permissions.py` assert it. The slice does not grant it. Course analytics is built and tested
   for an Instructor's own courses (`workspace.scope`), so opening it later needs two permissions on the Instructor
   role and no code. **Owner's decision.**
2. **A Learner's progress is private** (slice 005 FR-027: staff see totals only). The Learner page shows account facts
   and no per-person progress, bookmarks or likes; "last active" is the last sign-in.

## Spike (T005)

| Question | Result |
|---|---|
| Colours | Wagtail 8.1 derives its shades from `--w-color-primary-{hue,saturation,lightness}` (side menu, labels) and `--w-color-secondary-*` (buttons, links). Navy `#0b1b3f` as primary and `#1d3a8a` as secondary give white-on-colour ≥ 4.5:1. Amber `#f59e0b` fails as text or button colour on white (about 2:1), so it is used only as a mark with navy text. In dark mode the navy secondary is too dim for links and outline buttons: those tokens are set to `#a5b8f0` (found by axe in E2E, fixed) |
| Preferences | `UserProfile.dismissibles` is a JSON dict; Wagtail's endpoint merges into it, so our keys `workspace-period` and `workspace-checklist` survive. Anyone signed in can write any key there, so values are validated on read. No new table |
| "Pages" inside a group | Not done: the page explorer is its own sidebar component. "Pages" stays at the top level under Dashboard (research R4 fallback) |

## Tests

| Check | Result |
|---|---|
| `workspace/tests/` (periods, metrics, pages per role, checklist, public unchanged) | pass (exit 0), including the affected older tests `cms/tests/test_permissions.py`, `courses/tests/test_permissions.py`, on a fresh test database |
| `just verify --fast` before the Instructor decision | 1540 passed, 2 failed: exactly the two "Instructor has no CMS access" tests, which led to finding 1 above |
| E2E `admin-workspace.spec.ts` on the CI-like stack (desktop Chromium) | 5 of 5 passed: KPIs and waiting work on login, one click to a queue, period remembered, menu groups, course report, funnel, CSV download, Reviewer's limits, Learner look-up recorded in Audit, axe serious = 0 in light and dark on four pages, no sideways scroll at 360 px, keyboard open |
| Full `just verify` and GitHub CI | see § CI below |

Independent counts (SC-003): `test_metrics.py` builds data by hand and compares every KPI and report number with a
separate count; the 10 / 6 / 3 course gives 10 started, 3 completed, 30 %, drop-off at lesson 2.

## Speed (SC-002)

`just seed-workspace --volume` then `just workspace-load`, on the CI-like stack (2 gunicorn workers, PostgreSQL 17 in
Docker on this PC). The demo seed has 14 public lessons, which caps the volume at 140,000 records (one per Learner and
lesson); with 60 extra lessons from `seed_search_volume` it reached 431,842. **500,000 was not reached**, so the
figures below are for 432,000.

| Data | Period | Dashboard KPIs cold | warm | Course report cold | warm |
|---|---|---|---|---|---|
| 10,063 accounts, 140,044 records, 5 courses | 7 / 30 / 90 days | 83 / 163 / 378 ms | 0.2 ms | 1.1 s | 0.3 ms |
| 10,063 accounts, 431,886 records, 25 courses | 7 / 30 / 90 days | 184 / 471 / 1,094 ms | 0.3 ms | 4.0–4.2 s | 0.4 ms |

- **Dashboard:** the numbers take at most 1.1 s cold at 432,000 records and are then served from the cache for five
  minutes. This is the computation only; the whole page was not timed over HTTP at this volume. No index was added
  (research R6: only if measured as needed).
- **Course report: known limit.** About 4 s cold at 432,000 records, because it reads every progress record into
  Python to follow each Learner through the course. It is cached for five minutes and production has no Learners
  today. When a site passes roughly 100,000 progress records (about 1 s), move the grouping into one SQL query
  (per-lesson counts and "opened this, not the next" by a self-join). Not done now (constitution VIII).

## UI review

Screenshots of the dashboard (light, dark, 360 px), the menu, the course report and a funnel were read on the
CI-like stack. Fixed from them: report pages showed "Home" as their header (breadcrumbs added); the getting-started
list pushed everything else below the fold (now two columns, hints only on open steps); "Courses" and "Pages" shared
an icon; dark-mode outline buttons were too dim.

## Public site unchanged (SC-008)

No file under `apps/web/src` changed; the OpenAPI schema has no workspace entry (`test_public_unchanged.py`). The
CI Lighthouse numbers for this PR are in § CI.

## Not done / owed

- The Facebook Sharing Debugger and Google Rich Results checks on the real domain (home-cloud R20) need a signed-in
  browser: the owner's.
- Instructor access to course analytics: owner's decision (see above).
- The whole-page dashboard time at 500,000 records over HTTP.

## CI

| Run | Result |
|---|---|
| `just verify` (first PC, 2026-11-16), step `ci` (lint, types, API tests, web unit tests, i18n) | PASS (1905 s) |
| `just verify`, step `e2e` (whole suite on the CI-like stack, 2 workers) | 431 passed, 1 failed: `engagement-moderation.spec.ts:39` looked for "Comments to review (N)" at the top of the menu. The item is now inside the Community group; the test opens the group first |
| After that fix: `engagement-moderation` + `admin-workspace` (desktop Chromium) | 8 of 8 passed. The whole suite was not run a second time locally; GitHub CI with `full-ci` runs it |
| GitHub CI on the PR (`full-ci`: E2E and Lighthouse) | see the PR; merge only on green |

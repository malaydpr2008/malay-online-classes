# Research: Admin Workspace & Dashboard (Slice 015)

Decisions for the plan. "Checked" means read in the installed code on 2026-11-15 (Wagtail 8.1.0 in `apps/api/.venv`);
"Spike" means it is proven by task T005 before anything is built on it.

## R1 · Which admin becomes the workspace

**Decision:** the Wagtail admin (`/cms-admin/`). The Django admin (`/admin/`) stays as it is, for users and roles only.

**Why:** pages, courses, videos, YouTube sync, both moderation queues, donations and the Shares report already live in
Wagtail, with the staff 2FA policy (`cms.admin_policy`). It has the extension points we need (R2–R5).

**Rejected:** a custom Next.js admin (several slices, re-implements permissions in the UI, risks the JS budget);
re-theming `/admin/` with a theme package (a new dependency for a surface one person uses rarely: constitution VIII).

## R2 · Branding

**Decision:** a `workspace` app listed before `wagtail.admin` overrides `wagtailadmin/base.html` (block
`branding_logo`), `wagtailadmin/admin_base.html` (block `branding_favicon`) and `wagtailadmin/skeleton.html` (block
`branding_title`), each by `{% extends %}` of the original. Colours are set with Wagtail's CSS custom properties in one
stylesheet added by the `insert_global_admin_css` hook, for the light and dark themes. The logo is the site's
`apps/web/public/logo.png`, copied into `workspace/static/workspace/` (a unit test compares the two files' hashes so
they can't drift).

**Checked:** the three blocks exist in 8.1.0 (`base.html:5`, `admin_base.html:12`, `skeleton.html:8`). The 404 and login
templates have their own `branding_logo`; the login page is never shown (sign-in is the website's), the 404 is covered.

**Spike (T005):** the exact custom-property names for the primary/secondary colours in 8.1 and that the site's navy and
amber give AA contrast for the sidebar, buttons and links in both themes (measured with the same contrast function as
`tokens-contrast.test.ts`, ported to a small Python test).

## R3 · Dashboard panels and per-staff preferences

**Decision:** `construct_homepage_panels` replaces Wagtail's default list with: Attention, KPIs (Super Admin/Admin),
Getting started (Super Admin/Admin), then Wagtail's own "awaiting your review", "your submissions" and "recent edits"
panels (FR-007). The site summary, upgrade notice and "what's new" panels are removed (the upgrade notice calls out to
wagtail.org; versions are the server Contract's business).

Per-staff preferences (period, checklist dismissed) are stored in Wagtail's existing `UserProfile.dismissibles` JSON
under the keys `workspace-period` and `workspace-checklist`. No new table.

**Checked:** the hook is called with `(request, panels)` (`admin/views/home.py:342`); `UserProfile.dismissibles` exists
and the built-in dismissible endpoint updates it (`admin/views/dismissibles.py`).

**Spike (T005):** that the dismiss button's built-in controller writes our key, and that a server-side write of a string
value (`"7"`, `"30"`, `"90"`) survives the endpoint's updates. **Fallback:** a `StaffPreference` model in `workspace`
(one row per user, two fields).

## R4 · The menu

**Decision:** one `construct_main_menu` hook in `workspace/menu.py` rebuilds the top level from a single table
`GROUPS = [(group, icon, [item names…])]`. Existing items keep their own `is_shown` rules (so no permission moves);
the hook only moves them under a `SubmenuMenuItem` per group and drops a group whose submenu is empty for the user.
Any top-level item not named in the table stays visible at the end **and** fails a unit test
(`test_every_item_is_grouped`), so a later slice can't add an ungrouped item by accident.

Queue counts in labels stay as today (`QueueMenuItem.render_component`); the counts are read once per request through
`workspace.attention.counts(request)` (memoised on the request), shared by the menu and the dashboard.

**Checked:** `Menu`, `SubmenuMenuItem`, `construct_main_menu` and `register_reports_menu_item` exist in 8.1.0; the
sidebar supports a submenu inside the top level. Reports and Settings are already submenus and are reused.

**Spike (T005):** nesting the page explorer item ("Pages") inside the Content submenu keeps its slide-out explorer
working. **Fallback:** "Pages" stays at the top level directly under Dashboard and the Content group holds images,
documents, navigation and footer (FR-012's order still holds; the spec's wording "Content (pages, …)" is then met by
position, and the spec is amended in the same commit).

## R5 · Permissions for the new screens

**Decision:** four custom permissions on a permission-only model `workspace.Access` (no rows; `default_permissions=()`):
`view_kpis`, `view_course_analytics`, `view_learners`, `view_audit`. A data migration grants all four to **Admin**
(Super Admin is a superuser), and `view_course_analytics` to **Instructor**. For Instructors every analytics query is
scoped to `CourseInstructor` rows whose `instructor.user` is the viewer (the rule `engagement.selectors.instructors_of`
already uses). Views check the permission with Wagtail's `PermissionCheckedMixin` pattern (as `sharing.reports` does).

**Why:** matches `docs/04-roles-permissions.md` (Reports: Super Admin R, Admin R, Instructor R own; Audit: Super Admin,
Admin). Nothing existing is widened (FR-014).

**To verify in T004:** whether the Instructor group has `wagtailadmin.access_admin` today (`cms/migrations/0002` grants
it to `CMS_ROLES`). If not, Instructors can't open the workspace at all; the migration then grants it, which the roles
document already implies ("RU own" courses, comments on own courses), and the spec's table stands.

## R6 · Where the numbers come from

**Decision:** all in `workspace/metrics.py`, read-only, built on existing rules:

- **Public lessons per course:** `courses.public.public_courses()` and `public_lessons()` (never a second definition).
  One map `lesson id → course id` and ordered lesson ids per course, cached for 5 minutes under the cache tag used by
  course totals.
- **KPIs:** new Learners = accounts created in the period (non-staff); active Learners = distinct users with a
  `LessonProgress.last_touched_at` in the period on a public lesson; completions = `completed_at` in the period on a
  public lesson; top courses = distinct active users grouped by course. Each also for the preceding period.
- **Course report:** two grouped queries over `LessonProgress` restricted to public lesson ids: per lesson
  (`started = count(*)`, `completed = count(completed_at)`), and per (course, user) (`lessons_done`), from which started
  and completed per course follow. Drop-off = the lesson (not the last) with the largest
  `completed(lesson) − started(next lesson)`, ties to the earlier lesson; shown only when started ≥ 5.
- **Periods:** day boundaries in `Asia/Kolkata` (`zoneinfo`), converted to UTC ranges for the queries.
- **Language versions:** progress rows point at the English source page (slice 005), so a course is counted once.

**Speed (SC-002):** results are cached per (metric, period, scope) for 5 minutes in the Django cache (Redis DB 3). T006
measures the uncached queries on `seed_workspace --volume` (10,000 Learners, 500,000 progress rows) and adds indexes on
`LessonProgress(last_touched_at)` and `(completed_at)` only if the measurement needs them (additive migration).

**Rejected:** a nightly summary table (more moving parts; not needed until the measurement says so); counting Visitors
(the site has no data about them: ADR-0010).

## R7 · Learners and audit

**Decision:** `Learners` is a Wagtail `ReportView`-style listing over `accounts.User` (search on name and email,
filters: role, sign-in method, joined) plus a read-only detail view of account facts (no per-person progress: slice 005 FR-027).
It never shows deleted accounts (they no longer exist as rows). Opening the detail calls
`accounts.audit.record(kind=LEARNER_VIEWED)`; every download calls `record(kind=REPORT_EXPORTED)` (two new `AuthEvent`
kinds; `AuthEvent` stays append-only).

`Audit` is one listing that merges two existing sources, newest first, with keyset paging by time: `AuthEvent` (staff
sign-ins, failed 2FA, role changes, 2FA resets, the two new kinds) and `auditlog.LogEntry` for `Comment`,
`QuestionSuggestion`, `DonationIntent` and `User` (the models already registered). The "kind" filter chooses the
source(s). Entries show the audit label only: `Comment.__str__` has no text (research 006 R15), so no comment text or
learner message can leak through this page.

**Rejected:** linking out to `/admin/auditlog/` (two admins for a daily question is what this slice removes).

## R8 · Getting started

**Decision:** `workspace/checklist.py` holds a list of steps, each `(key, label, optional, done(), url())`, all derived:

| Step | Done when |
|---|---|
| Donation details | Site settings has a UPI ID (`donations` settings) |
| First subject | a `Subject` exists |
| First course | `public_courses()` has one with `lesson_count ≥ 1` |
| First video | a `VideoAsset` is ready (self-hosted `READY`, or a YouTube one) |
| YouTube playlist (optional) | a `PlaylistLink` exists |
| Home page edited | the home page has a revision after the one `setup_site` / `seed_cms` created |
| Second staff member with 2FA (optional) | two active staff users have TOTP |

Shown while a required step is open; a one-time "all set" line is tracked with the same preference store (R3).

## R9 · Tests and CI cost

**Decision:** domain rules are pytest tests against small hand-built data (independent counts, SC-003). One Playwright
spec (`admin-workspace.spec.ts`) signs in a seeded Admin with TOTP (existing helpers) and checks the dashboard, menu,
report, 360 px width and axe in both themes; it runs in the `desktop-chromium` project only plus one mobile check.
No Lighthouse change (public pages untouched); the home budgets are re-read from CI and recorded (SC-008).

## R10 · Production impact

No new service, variable, volume, CSP origin or public route. Migrations are additive (permissions, two `AuthEvent`
kind choices, possibly two indexes): the previous release runs on the migrated database, so the server's automatic
return to the previous version keeps working. New static files are collected by the existing build. Nothing to request
from the server agent; one Log line after merge.

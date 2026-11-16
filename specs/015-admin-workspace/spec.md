# Feature Specification: Admin Workspace & Dashboard (Slice 015)

**Feature Branch**: `015-admin-workspace`

**Created**: 2026-11-15

**Status**: Approved (owner, 2026-11-15)

**Input**: User description: "Slice 015 · Admin workspace & dashboard. Owner-approved scope (2026-11-15): make the staff
admin (`/cms-admin/`) the one professional staff workspace for a site that is live at malayonlineclasses.in with no
course yet: (1) branding; (2) a dashboard on login with 'needs your attention', KPIs and a 'getting started' checklist;
(3) a menu grouped by job, per role; (4) a course analytics report (started, completed, drop-off lesson) from our own
progress data; (5) read-only Learners and audit views. Out: Umami / anonymous page views (later slice), institute panels
(slices 011–013 are deferred), re-theming `/admin/`, any change to the public website. Constraints: see constitution
I–IX." (see `docs/08-slice-roadmap.md` § 015, `docs/04-roles-permissions.md`)

## Clarifications

### Session 2026-11-15

- Q: Is the institute (slices 011–013) needed first? → A: No (owner): deferred; its dashboard panels come with it.
- Q: Does this slice include Umami? → A: No (owner approved): later slice.
- Approved by the owner 2026-11-15, including these defaults: "views" means signed-in Learners who started (no anonymous
  counts yet); staff screens are in English; rates and the drop-off lesson are hidden below 5 Learners.
- Found while building (2026-11-15): slice 005 FR-027 keeps a Learner's progress private (staff see totals only), so
  the Learner page shows account facts and no per-person progress. The owner can widen this later, with a privacy
  policy change.
- Found while building (2026-11-16): two earlier tests state that an Instructor has no staff-admin access. The
  slice does not grant it; the own-courses report is ready for when the owner decides to.
- Q: The owner adopts the Mantine UI library: does it apply to this slice? → A: No (owner): Mantine is for the public
  website's coming redesign only; the workspace stays the Wagtail admin.

## Actors and terms

- **Staff member:** a user with a staff role who passed the staff 2FA policy. Roles used here: **Super Admin**,
  **Admin**, **Content Editor**, **Reviewer**, **Instructor** (`docs/04-roles-permissions.md`). The institute roles
  (Front Desk, Accountant, Teacher) get nothing new in this slice.
- **Workspace:** the staff admin at `/cms-admin/`, where content, videos, moderation and donations are already managed.
- **System admin:** the second admin at `/admin/`, where users and roles are edited. It stays as it is.
- **Learner:** a signed-in user of the public site. A **Visitor** (not signed in) keeps progress on their own device, so
  the site holds no data about it and never counts it.
- **Queue:** an existing list of things waiting for a staff decision (comments to review, suggested questions, donation
  reports).
- **Period:** the last 7, 30 or 90 days, counted in whole days in Indian time (Asia/Kolkata), ending yesterday plus today
  so far.
- **Started / completed (a course):** a Learner started a course when they have progress on at least one of its public
  lessons, and completed it when every public lesson of it is complete (the existing progress rules).
- **Drop-off lesson:** the lesson of a course after which the largest number of Learners who reached it did not go on to
  the next lesson.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - On login, staff see what needs them and how the site is doing (Priority: P1)

A staff member opens the workspace. The first screen shows, for their role, what is waiting for a decision and (for
Super Admin and Admin) the site's key numbers for a chosen period. This is the roadmap's acceptance: "the admin sees the
KPIs on login".

**Why this priority**: Today the first screen says nothing about the site. Waiting comments, failed videos and sync
problems are found only by opening each list. This is the core of a professional admin.

**Independent Test**: With the seeded demo data, sign in as an Admin: the attention block shows the right counts and each
links to its queue; the KPIs match numbers computed independently from the same data. Sign in as a Reviewer: only the
items a Reviewer may act on appear, and no KPIs.

**Acceptance Scenarios**:

1. **Given** 3 comments waiting for review, 2 suggested questions waiting, 1 donation report waiting, 1 video whose
   processing failed and 1 playlist with a sync problem, **When** an Admin opens the workspace, **Then** "Needs your
   attention" shows those five items with those counts, and each opens its existing list already filtered to the
   waiting items.
2. **Given** nothing is waiting, **When** a staff member opens the workspace, **Then** the block says that everything is
   handled, with no empty counters.
3. **Given** a Reviewer (no donation rights, videos read-only), **When** they open the workspace, **Then** they see only
   comments, suggested questions and sync problems; **and** a Content Editor sees suggested questions, failed videos and
   sync problems; **and** an Instructor sees no waiting work (they moderate their courses' comments on the website, as
   today).
4. **Given** an Admin, **When** they open the workspace, **Then** they see for the last 30 days: new Learners, active
   Learners, lesson completions and the five most active courses, each number with its change against the previous
   period of the same length.
5. **Given** the Admin switches the period to 7 or 90 days, **When** the screen updates, **Then** every number and the
   course list follow the new period, and the choice is remembered for their next visit.
6. **Given** a Visitor who is not signed in completes lessons, **When** an Admin views the KPIs, **Then** nothing
   changes: only signed-in Learners are counted, and the screen says so.
7. **Given** a Content Editor or Reviewer, **When** they open the workspace, **Then** no KPI, Learner count or report is
   shown or reachable by address.

---

### User Story 2 - The workspace looks like our product and is organised by job (Priority: P1)

The workspace carries the site's name, logo, colours and browser-tab icon in light and dark mode. The menu is grouped
by the job to be done: **Content**, **Courses**, **Community**, **Donations**, **Reports**, **Settings**. Each role sees
only the groups and items it may use.

**Why this priority**: The owner asked for a professional admin UI and UX. Branding and a clear menu change every
screen, and the dashboard and reports need a place in the menu.

**Independent Test**: Sign in as each of the five roles and compare the menu with the role table in this spec; open
every item and get a working page (never a "permission denied" from a visible item); check light and dark mode.

**Acceptance Scenarios**:

1. **Given** any staff member, **When** they open the workspace, **Then** the site's logo and name show in the side
   menu, the browser tab shows the site's icon and "Malay Online Classes", and the accent colour is the site's, in both
   light and dark mode with readable (AA) contrast.
2. **Given** an Admin, **When** they look at the menu, **Then** it shows, in this order: Dashboard; Content (pages,
   images, documents, navigation and footer); Courses (courses, course setup, videos, YouTube sync); Community (comments
   to review, suggested questions); Donations; Reports (course analytics, shares, Learners, audit); Settings.
3. **Given** a Reviewer, **When** they look at the menu, **Then** they see Dashboard, Content, Courses (review work) and
   Community, and no Donations, Reports or Settings; **and** an Instructor sees Dashboard and Reports → Course analytics
   only.
4. **Given** any role, **When** they open any item their menu shows, **Then** the page opens; **and** an item they
   may not use is absent from the menu and refused when its address is typed.
5. **Given** a queue has waiting items, **When** the menu is shown, **Then** the item shows its count as today.
6. **Given** a phone-width screen, **When** a staff member opens the dashboard and the menu, **Then** both are usable
   without sideways scrolling.

---

### User Story 3 - An empty site tells the owner what to do first (Priority: P2)

Production starts with no course. A Super Admin or Admin sees a "Getting started" checklist on the dashboard: each step
says what to do, links to the place where it is done, and ticks itself when the site's real data shows it is done.

**Why this priority**: The live site is empty today, so a dashboard of zeros helps nobody. It is smaller than story 1
and depends on the dashboard existing.

**Independent Test**: On a site created by the production set-up only (no demo data), the checklist shows every step as
open; doing each step in the workspace ticks it without any manual marking; with the demo data all content steps are
ticked.

**Acceptance Scenarios**:

1. **Given** a fresh production site, **When** an Admin opens the dashboard, **Then** the checklist shows these steps,
   all open, each with a link: donation details set (UPI ID); first subject created; first course published with at
   least one published lesson; first video ready; a YouTube playlist linked (marked optional); the home page edited
   since set-up; a second staff member with two-factor sign-in (marked optional).
2. **Given** the Admin publishes the first course with a lesson, **When** they return to the dashboard, **Then** that
   step is ticked and the progress ("3 of 7") moved, with no action from them.
3. **Given** every required step is done, **When** the dashboard opens, **Then** the checklist is replaced by one line
   of confirmation, and after that visit it no longer appears.
4. **Given** an Admin dismisses the checklist, **When** they return, **Then** it stays hidden for them and can be
   brought back from the dashboard.
5. **Given** a Content Editor, Reviewer or Instructor, **When** they open the dashboard, **Then** no checklist shows.

---

### User Story 4 - Staff see how each course performs and where learners stop (Priority: P2)

Reports → Course analytics lists every course with how many Learners started it, how many completed it, the completion
rate and the drop-off lesson. Opening a course shows the lesson-by-lesson funnel. An Instructor sees only their own
courses. The list can be downloaded.

**Why this priority**: It tells the owner which course or lesson to improve. It is only useful once Learners exist, so
it follows the dashboard.

**Independent Test**: Build a course with a known pattern of progress (for example 10 started, 6 passed lesson 2, 3
finished); the report shows exactly those numbers and names lesson 2 as the drop-off; an Instructor of another course
cannot see it.

**Acceptance Scenarios**:

1. **Given** a public course where 10 Learners started, 6 completed lesson 2 and 3 completed every lesson, **When** an
   Admin opens Course analytics, **Then** the course's row shows 10 started, 3 completed, 30 % and the drop-off lesson.
2. **Given** that course, **When** the Admin opens it, **Then** each public lesson shows in course order with the number
   of Learners who started it and who completed it, and the drop-off lesson is marked.
3. **Given** a period is chosen, **When** the report shows, **Then** "started" counts Learners who started in that
   period, and "all time" is also available.
4. **Given** an Instructor assigned to one course, **When** they open Reports, **Then** they see that course only, with
   numbers and no Learner names or emails; other courses are refused by address.
5. **Given** a lesson that is unpublished, hidden or left its playlist, **When** the report shows, **Then** it is not
   counted, exactly as on the public site.
6. **Given** a course with fewer than 5 Learners who started, **When** the report shows, **Then** counts are shown but
   no rate or drop-off lesson (too few to mean anything), with a short note.
7. **Given** an Admin chooses "Download", **When** the file arrives, **Then** it is a spreadsheet-readable file with one
   row per course and the same numbers as the screen, and it contains no personal data.

---

### User Story 5 - Admins can look up learners and the audit trail without leaving the workspace (Priority: P3)

Reports → Learners lists every account with search; Reports → Audit shows staff sign-ins, role changes and moderation
or review decisions. Both are read-only and only for Super Admin and Admin. Editing a user or their roles stays in the
system admin, one click away.

**Why this priority**: Everyday questions ("did this person sign up?", "who approved this?") should not need the second
admin. It is lower because the information already exists there.

**Independent Test**: As an Admin, find a seeded Learner by part of their email, open them, and see their sign-in
methods and account facts, and no progress; check that the look-up itself appears in the audit list; as a Reviewer both pages are
refused.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they open Learners and search by part of a name or email, **Then** matching accounts
   show with name, email, joined date, last active date, sign-in methods (email, Google, Facebook) and roles.
2. **Given** the Admin opens one Learner, **When** the page shows, **Then** it lists their account facts (joined, last
   active, sign-in methods, roles, language), counts of comments and suggested questions, and a link "Edit in system
   admin"; nothing on the page can be changed, and it shows **no lesson or course progress**: a Learner's progress
   stays private to them and staff see it only as totals (slice 005, FR-027).
3. **Given** the Admin opens a Learner's page, **When** an Admin later opens Audit, **Then** that look-up is listed
   (who, whom, when).
4. **Given** an Admin, **When** they open Audit, **Then** they see newest first: staff sign-ins and failed two-factor
   attempts, role grants and removals, two-factor resets, comment and question decisions, donation report decisions,
   with filters for kind, staff member and date.
5. **Given** a Content Editor, Reviewer or Instructor, **When** they type the address of Learners or Audit, **Then**
   they are refused, and neither item is in their menu.
6. **Given** a Learner asked for their account to be deleted and it was, **When** an Admin searches, **Then** that
   person is not found.

---

### Edge Cases

- **No Learners yet (production today):** KPIs show 0 with no change figure ("no earlier data"), top courses shows an
  explanatory line, reports show an empty state that says what will appear and when. Never an error or a divide by zero.
- **Previous period was zero:** the change shows "new", not an infinite percentage.
- **Counts change while the screen is open:** numbers are as of the moment the page was loaded and show that time; no
  live updating is promised.
- **Very large volume:** with 10,000 Learners and 500,000 progress records the dashboard still meets its time target
  (SC-002); the reports page through results.
- **A staff member with several roles:** they see the union of what each role may see.
- **An Instructor with no assigned course:** Reports shows an empty state that says so.
- **A course renamed, moved or translated:** the report counts it once (language versions are one course) under its
  current English title.
- **A staff member is also a Learner:** their own progress counts as a Learner's, as on the public site.
- **A queue item is decided by someone else meanwhile:** the count is right on the next load; opening the queue never
  fails.
- **Day boundaries:** a completion at 00:30 Indian time belongs to that Indian day, whatever the server's clock zone.
- **The system admin is opened from a link by an Admin whose two-factor session is valid:** it opens without a second
  sign-in (same policy).

## Requirements *(mandatory)*

### Functional Requirements

**Dashboard**

- **FR-001**: The workspace's first screen MUST show a "Needs your attention" block with one entry per kind of waiting
  work: comments waiting for review, suggested questions waiting, donation reports waiting, videos whose processing
  failed, YouTube sync problems. Each entry shows a count and opens the existing list filtered to those items.
- **FR-002**: An entry MUST appear only for staff who may act on it, and its count MUST cover only what they may act on
  (each queue's existing permission decides).
- **FR-003**: When nothing is waiting for a staff member, the block MUST say so in one line.
- **FR-004**: For Super Admin and Admin the first screen MUST show, for the chosen Period: new Learners (accounts
  created), active Learners (Learners with lesson activity), lesson completions, and the five courses with the most
  active Learners. Each number MUST show its change against the preceding Period of equal length.
- **FR-005**: The Period MUST be selectable (7, 30, 90 days; default 30) and remembered per staff member.
- **FR-006**: All dashboard and report numbers MUST come from the site's own records of signed-in Learners and MUST
  follow the public rules (only public courses and lessons count). The screen MUST state that Visitors who are not
  signed in are not counted.
- **FR-007**: The existing first-screen information that staff rely on (their recent edits, content waiting for their
  review) MUST remain available on the dashboard.

**Getting started**

- **FR-008**: Super Admin and Admin MUST see a "Getting started" checklist while any required step is open. Steps:
  donation details set; first subject; first course published with a published lesson; first video ready; YouTube
  playlist linked (optional); home page edited since set-up; second staff member with two-factor sign-in (optional).
- **FR-009**: Each step MUST be derived from the site's data at load time (never ticked by hand) and MUST link to the
  place where it is done.
- **FR-010**: The checklist MUST disappear once all required steps are done, MAY be dismissed per staff member, and MUST
  be restorable from the dashboard.

**Branding and menu**

- **FR-011**: The workspace MUST show the site's logo, name, accent colour and browser-tab icon, in light and dark mode,
  with AA contrast for text and controls.
- **FR-012**: The menu MUST be grouped as Dashboard, Content, Courses, Community, Donations, Reports, Settings, in that
  order, containing every existing workspace function exactly once.
- **FR-013**: Each role MUST see only the groups and items it may use:

  | Group | Super Admin | Admin | Content Editor | Reviewer | Instructor |
  |---|---|---|---|---|---|
  | Dashboard | yes | yes | yes | yes | yes |
  | Content | yes | yes | yes | yes | no |
  | Courses | yes | yes | yes | yes (review; videos read-only) | no |
  | Community: comments to review | yes | yes | no | yes | no (on the website, as today) |
  | Community: suggested questions | yes | yes | yes | yes | no |
  | Donations | yes | yes | no | no | no |
  | Reports: course analytics | yes | yes | no | no | own courses |
  | Reports: shares | yes | yes | no | no | no |
  | Reports: Learners, Audit | yes | yes | no | no | no |
  | Settings | yes | yes | no | no | no |

- **FR-014**: Every item a role's menu shows MUST open for that role; everything else MUST be refused when addressed
  directly. This slice MUST NOT widen any existing permission. The rows of this table follow the permissions found
  in the code on 2026-11-15 (`validation.md` § Permissions found). **Instructors:** earlier slices decided, and test,
  that an Instructor cannot open the staff admin. This slice keeps that. Course analytics is built and tested to show
  an Instructor only their own courses, so the Instructor column below describes what they see **once the owner
  grants them access** (two permissions, no code change); until then they see nothing.
- **FR-015**: Menu items for queues MUST show the number of waiting items.
- **FR-016**: The dashboard, menu and new pages MUST be usable at phone width (360 px) and by keyboard, with no serious
  accessibility violations.

**Course analytics**

- **FR-017**: A course analytics report MUST list every public course with: Learners who started, Learners who
  completed, completion rate, and the drop-off lesson; sortable by each number; for a chosen Period or all time.
- **FR-018**: A course's detail MUST show its public lessons in course order with Learners who started and who completed
  each, and mark the drop-off lesson.
- **FR-019**: Rates and the drop-off lesson MUST NOT be shown for a course with fewer than 5 Learners who started.
- **FR-020**: An Instructor MUST see only courses they are assigned to; Super Admin and Admin see all.
- **FR-021**: The report MUST be downloadable as a file with the same numbers and no personal data.
- **FR-022**: Course analytics MUST show numbers only: no Learner names, emails or per-person rows.

**Learners and audit**

- **FR-023**: Super Admin and Admin MUST be able to list and search accounts (by name or email) and see: name, email,
  joined, last active, sign-in methods, roles.
- **FR-024**: A Learner's page MUST show their account facts and counts of their comments and suggested questions,
  read-only, with a link to edit them in the system admin. It MUST NOT show any individual's lesson or course
  progress, bookmarks or likes (slice 005 FR-027: progress is private to the Learner; staff see totals only).
- **FR-025**: Opening a Learner's page and downloading any report MUST be recorded in the audit trail (who, what, when).
- **FR-026**: Super Admin and Admin MUST be able to read the audit trail in the workspace (staff sign-ins, failed
  two-factor attempts, role changes, two-factor resets, moderation and review decisions, donation report decisions,
  Learner look-ups, downloads), newest first, filterable by kind, staff member and date. It MUST be read-only.
- **FR-027**: Users and roles MUST still be changed only in the system admin, under its existing rules.

**General**

- **FR-028**: Nothing in this slice may change the public website: no new public page, public data, script or style.
- **FR-029**: Staff sign-in, the two-factor policy and session rules MUST stay exactly as they are.
- **FR-030**: Every new screen MUST have a clear empty state.
- **FR-031**: The roadmap MUST show slices 011–013 as deferred and slice 015 without a dependency on them; the roles
  document MUST describe the new Reports access.

### Key Entities

- **Attention item**: a kind of waiting work, its count for the viewing staff member, and where to handle it. Derived,
  not stored.
- **KPI**: a number for a Period and its change against the previous Period. Derived from accounts and lesson progress.
- **Checklist step**: a named set-up step, whether it is done (derived), whether it is optional, and where to do it.
- **Staff preference**: per staff member: the chosen Period and whether the checklist is dismissed.
- **Course report row**: a course with started, completed, rate and drop-off lesson. Derived.
- **Audit entry**: who did what to what, and when. Existing records, plus two new kinds: Learner look-up and report
  download.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within 5 seconds of opening the workspace, an Admin can say how many items wait for a decision and how
  many Learners joined in the last 30 days, without opening another screen.
- **SC-002**: The dashboard appears in under 1 second with the demo data, and in under 2 seconds with 10,000 Learners
  and 500,000 progress records.
- **SC-003**: Every number on the dashboard and in the course report equals an independent count of the same data in
  automated tests (100 % of the checked cases).
- **SC-004**: For each of the five roles, 100 % of visible menu items open, and 100 % of items outside the role's row in
  FR-013 are refused by address.
- **SC-005**: From the dashboard, any waiting item's list is one click away, and any workspace function is at most two
  clicks away.
- **SC-006**: On a site with no demo data, the checklist's state matches the site's data after each set-up step, with
  no manual marking (7 of 7 steps checked in automated tests).
- **SC-007**: No Learner name or email is shown to a Content Editor, Reviewer or Instructor anywhere in the new screens
  (checked for every new page and download).
- **SC-008**: The public home page's script size, layout shift and loading time are unchanged from before the slice
  (same CI budgets, same measured values within noise).
- **SC-009**: The new screens have no serious accessibility violations in light and dark mode and are usable at 360 px
  width.

## Assumptions

- **Staff screens are in English.** The public site is bilingual; the workspace has not been translated in any earlier
  slice and its users read English. Hindi staff screens are not part of this slice.
- **"Views" means Learners who started.** The roadmap's brief said "views". Without an analytics tool the site knows
  only about signed-in Learners, so the report counts Learners who started a course or lesson. Anonymous page views
  arrive with the later analytics slice (Umami).
- **Active Learner** = a signed-in Learner with any lesson activity (progress saved or lesson completed) in the Period.
- **Top courses** are ranked by active Learners in the Period; ties by completions.
- **Numbers are computed when the page loads**, possibly reused for a few minutes; they are not live.
- **The demo data** (seeds) is enough to test the dashboard and reports; a seed option adds volume for SC-002.
- **Small numbers:** the threshold of 5 for rates is a judgement about usefulness, not a privacy rule: staff who see the
  report may already see more detailed data, and Instructors never see names.
- **The system admin's look** is not changed. If the owner later uses it weekly, a re-theme is a small separate task.
- **No new role and no permission change:** the slice shows existing rights more clearly; it does not grant new ones,
  except the Reports access already in the roles document (Super Admin, Admin, Instructor for own courses).
- **Email notifications or scheduled summaries** ("weekly report by email") are not part of this slice.

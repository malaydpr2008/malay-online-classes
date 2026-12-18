# 04 · Roles & Permissions

Roles are Django **Groups** seeded by a migration (`accounts.0003_seed_roles`; names in
`accounts/roles.py`). Wagtail page permissions are set per subtree. A user can hold several roles.
Staff roles **require 2FA**.

Seeded group names: `Super Admin`, `Admin`, `Content Editor`, `Reviewer` (the Reviewer / Moderator
role), `Instructor`, `Front Desk`, `Accountant`, `Teacher`, `Student`. "Learner" is not a group: it is
any signed-in user.

## Roles
| Role | Purpose |
|---|---|
| **Super Admin** | Owner. Everything, including role assignment and site settings |
| **Admin** | Everything except managing Super Admins and destructive system settings |
| **Content Editor** | Create and edit courses, lessons, pages, Q&A, media. Submits for review (or publishes, if the workflow is off) |
| **Reviewer / Moderator** | Approve or publish content, moderate comments and questions |
| **Instructor** | Edit only the courses they are assigned to. Answer comments on them |
| **Writer** (slice 018) | Write and edit own blog articles, submit them for review. Nothing outside the blog |
| **Front Desk** | Enquiries, follow-ups, admissions, student profiles, batch assignment |
| **Accountant** | Fee plans, payments, receipts, dues and collection reports |
| **Teacher** | Attendance, exams and results for their own batches. Announcements to them |
| **Student** | Student portal (own attendance, fees, results, materials) |
| **Learner** | Any signed-in user: progress, comments, likes, suggestions |

## Permission matrix
`C`=create `R`=read `U`=update `D`=delete/archive `P`=publish `—`=none `own`=scoped to own records

| Resource | SuperAdmin | Admin | Editor | Reviewer | Instructor | FrontDesk | Accountant | Teacher | Student | Learner |
|---|---|---|---|---|---|---|---|---|---|---|
| CMS pages | CRUDP | CRUDP | CRU | RUP | — | — | — | — | — | — |
| Courses/lessons | CRUDP | CRUDP | CRU | RUP | RU own | — | — | — | — | — |
| Media library | CRUD | CRUD | CRU | R | CRU own | — | — | — | — | — |
| Blog articles (slice 018) | CRUDP | CRUDP | CRU | RUP | — | — | — | — | — | comment, like |
| Q&A questions | CRUDP | CRUDP | CRU | RUP | — | — | — | — | — | suggest |
| Comments moderation | CRUD | CRUD | — | RUD | RU own courses | — | — | — | — | own C/U/D |
| Site settings | RU | RU | — | — | — | — | — | — | — | — |
| Donation reports (slice 009) | RUD | RUD | — | — | — | — | — | — | — | submit |
| Users & roles | CRUD | CRU (not SA) | — | — | — | — | — | — | — | own profile |
| Enquiries | CRUD | CRUD | — | — | — | CRU | R | — | — | submit |
| Students/admissions | CRUD | CRUD | — | — | — | CRU | R | R own batches | R self | — |
| Batches/programs | CRUD | CRUD | — | — | — | R | R | R own | R own | R public |
| Fee plans | CRUD | CRUD | — | — | — | R | CRU | — | R own | R public |
| Payments/receipts | CRUD* | CRU* | — | — | — | R | CRU* | — | R own | — |
| Attendance/results | CRUD | CRUD | — | — | — | R | — | CRU own | R own | — |
| Reports | R | R | — | — | R own courses | R admissions | R fees | R own batches | — | — |
| Audit log | R | R | — | — | — | — | — | — | — | — |

Writer (not a column above): blog articles CRU **own**, submit for review; authors' own profile R. No other resource.
Seeded by migration (`accounts.roles.WRITER`); page permissions on the two blogs are set by `blog.content`
(Writer `add`, Content Editor `add`+`change`, Reviewer `change`+`publish`). Articles go through the root workflow
"Review before publishing"; Writers, like every staff member, need TOTP to enter `/cms-admin/`.

\* Payments are **never hard-deleted**. A correction is a reversal entry with a reason (see `07-institute.md`).

## Implementation notes
- The backend enforces every rule with DRF permission classes and queryset scoping. The UI only
  hides what the API already forbids.
- Object-level scoping ("own courses", "own batches") is done in querysets via assignments.
  No `django-guardian` unless it is needed.
- Role changes and logins of staff are audit-logged. A staff session expires after 12 h idle.
- Initially only Super Admin and Admin are used. The other roles are ready for delegation.
- The website's **Admin workspace** and **Edit this page** links (slice 018b) show only to people with Wagtail's
  `access_admin` permission (session field `can_admin`), and "Edit this page" only where Wagtail lets that person
  edit the page. They are only a shortcut: the 2FA policy and Wagtail's page permissions still decide what opens.

## Role rules (slice 001, `accounts/roles.py`)
- `is_superuser` ⇔ the user holds **Super Admin**; `is_staff` ⇔ any role except Student. Both flags are
  derived from the groups on every change and are never edited by hand.
- Only a Super Admin can grant or remove **Super Admin**; Admins manage every other role. The admin form
  rejects anything else.
- The last active Super Admin can't lose the role.
- Staff can't delete their own account (HTTP 409). An Admin removes their roles first.
- Every role change is recorded as an `AuthEvent` (`role_granted` / `role_revoked`) and in auditlog.
- Bootstrap or scripting: `python manage.py grant_role <email> "<Role>" [--revoke]`.

## Workspace access (slice 015, `workspace/models.py`)
The staff workspace (`/cms-admin/`) shows each role only what it may use. Five permissions guard the new screens:

| Permission | Screen | Roles |
|---|---|---|
| `workspace.view_kpis` | Dashboard KPIs and the "Getting started" checklist | Super Admin, Admin |
| `workspace.view_course_analytics` | Reports → Course analytics | Super Admin, Admin (Instructor: see below) |
| `workspace.view_learners` | Reports → Learners (read-only), Settings → Users and roles (link to `/admin/`) | Super Admin, Admin |
| `workspace.view_audit` | Reports → Audit (read-only) | Super Admin, Admin |
| `workspace.update_hindi` (slice 018c) | "Hindi to update" (attention card, Reports item, "Up to date") | Super Admin, Admin, Content Editor |

- "Needs your attention" follows each queue's own permission: comments `engagement.moderate_comment`, suggested
  questions `qa.review_suggestion`, donation reports `donations.review_donationintent`, failed videos
  `videos.change_videoasset`, sync problems the YouTube sync page's view permission.
- Instructors still cannot open the workspace (decided and tested in slices 002 and 003). Course analytics is ready
  for them: with `wagtailadmin.access_admin` and `workspace.view_course_analytics` granted to the Instructor role they
  would see only the dashboard and the analytics of the courses that list them (`CourseInstructor` →
  `Instructor.user`), as numbers without names. Granting it is the owner's decision. They moderate their courses'
  comments on the website, as before.
- A Learner's lesson progress, bookmarks and likes stay private to them (slice 005 FR-027): staff see totals only, and
  the Learner page shows account facts and no progress. Opening a Learner's page and downloading a report are
  recorded as `AuthEvent` (`learner_viewed`, `report_exported`).

## Member data (built, slice 019) and Telegram (link built, slice 020; chats and posts, 021; events and messages to members, 022; automatic posts, 023; `docs/10-profile-and-telegram.md` §7–§8)
- A member's email, phone, bio and profile answers are seen by the member and staff only, never by other members
  (`profiles/tests/test_privacy.py` walks every API GET). Opening a member's page and every CSV export are
  `AuthEvent`s, as for Learners.
- Profile data in Reports → Learners keeps `workspace.view_learners`. Settings → Profile questions needs
  view/add/change `profilequestion` (Super Admin, Admin; migration `profiles/0002`); nobody can delete a question.
- Settings → Telegram needs `telegram.manage_telegram` (Super Admin, Admin; migration `telegram/0002`). Connecting
  Telegram is offered to staff only until an Admin opens it there (`telegram.access`); a connected member can always
  see, stop and disconnect theirs. Staff see connected / updates / blocked and "phone verified", never the Telegram id.
- Telegram → Posts, Messages to members, Events, Saved texts, Automatic posts, Chats and Join requests need
  `telegram.run_telegram` (Super Admin, Admin; migration
  `telegram/0004`), and a bot token on the server. The same permission decides who may bring the bot into a group. Who
  else gets them is open (O9), e.g. a "Community manager" role later.

## Shreeji Tutorials institute service, formerly Vidya Setu (built, slices 024 to 026; `docs/11-vidya-setu.md`, ADR-0020)
Roles inside an institute are not our staff roles: they give nothing on `/cms-admin/`, and a staff role gives nothing in an
institute.

| | Head | Front desk | Page manager | Teacher |
|---|---|---|---|---|
| Overview, people (names and roles), details | ✅ | ✅ | ✅ | ✅ |
| Emails of people, change details | ✅ | | | |
| Invite, change roles, remove | ✅ | | | |
| What happened | ✅ | | | |
| Courses, batches, registrations, students, papers, slips | ✅ | ✅ | | own batches: names, numbers, photos |
| Questions of the form, delete a student, history, list for Excel | ✅ | | | |
| Public page (then the owner's check) | ✅ | | ✅ | |
| Receipts, letters, identity cards (slice 026) | ✅ | ✅ | | |
| Cancel a paper, who signs and which papers, receipts for Excel | ✅ | | | |
| Attendance: Today, mark a day, month sheet PDF | ✅ | ✅ | | own batches; today and yesterday |
| Attendance for Excel | ✅ | | | |

- A member sees what they registered, and the students connected to their account: course, batch, times, room; since
  slice 026 also each month's attendance and the student's papers that aren't cancelled.
- Anybody, signed in or not, may check a paper at `/check/{code}`: issuer, kind, number, date, valid or not; never a
  person (30 checks an hour from one address).
- A head needs a connected Telegram and, once a week on each device, a code from the bot (or our own 2FA in this session).
- Staff menu **Shreeji Tutorials** (formerly Vidya Setu: approve, decline, pause, rename, check a public page, a link for a new head, who may apply, the brand's own centre) needs `setu.run_setu`.
  No role has it: only a Super Admin. They see states and totals, never who works in an institute.
- Who may apply: our staff, until the Super Admin opens it to every member.

## Shared sign-in (built, slice 026g; `specs/026g-shared-sign-in/`)
- **Which sites may ask:** only sites registered by the server's operator with `manage.py oidc_site add` (exact
  https return addresses, a secret). There is no admin page for it; staff roles grant nothing here.
- **What a site receives:** the member's id (`sub`), email (only when verified), name, photo address and language.
  Never roles, phone, profile answers, progress or any staff flag.
- **Who gets through:** any active member. A blocked or deleted account gets no code; a site never learns why.
  Staff with 2FA still pass it on the main site first.
- Signing out on a site asks whether to leave Malay Online Classes too.

## Admin 2FA policy ([ADR-0006](adr/0006-admin-2fa-policy.md))
`/admin/` (and, from slice 002, the Wagtail admin) opens only when **all** of these hold:

| Check | If it fails |
|---|---|
| Signed in | → `/auth/login?next=…` (the web sign-in; the admin has no login form of its own) |
| Active staff | 403 |
| TOTP set up | → `/me/security?setup=2fa&next=…` |
| A 2FA code was used in **this** session | → `/auth/login?reauth=mfa&next=…` (code only) |

- Staff can't switch off their own TOTP. An Admin can reset it ("Reset two-factor authentication" action,
  audited, the user is emailed).
- Staff sessions expire after 12 h without activity; learners stay signed in for 30 days.

## CMS admin (slice 002, `specs/002-cms-core-home/contracts/permissions.md`)
- `/cms-admin/` applies the same staff policy on every URL, then needs Wagtail's `access_admin`
  (Super Admin, Admin, Content Editor, Reviewer). User and group editing is disabled there (404):
  roles are managed in `/admin/` only.
- Pages: Admin add/change/publish/delete/lock; Content Editor add/change (submits for review);
  Reviewer change/publish/lock. The workflow "Review before publishing" (task "Review": Reviewer +
  Admin) applies to the whole tree.
- Navigation, footer, announcements and site settings: Admin only. Testimonials: Editors too.
  Translations (wagtail-localize): Editors and Admins.
- Saved blocks #39 (slice 018a, `cms.0021`): reviewed like pages ("Review before publishing").
  Admin add/change/delete/publish/lock; Content Editor add/change (submits for review); Reviewer
  change/publish/lock; Writer view (chooses them in articles). Pages show only the live version.

## Courses (slice 003, `specs/003-course-catalog/contracts/permissions.md`)
- Course, chapter and lesson pages use the CMS page permissions above (Editors submit for review).
- Subjects, tags, instructors: Admin all; Content Editor add/change; Reviewer change. Learning paths: as
  those, plus publish for Reviewer and Admin. Redirects: Admin only.
- Instructor-role users have no course editing yet ("RU own" is deferred to a later slice).

## Video library (slice 004, `specs/004-video-pipeline/contracts/permissions.md`)
- Admin: view, add, change, delete; Content Editor: view, add (upload, YouTube), change (retry, provider
  switch, poster); Reviewer: view. Instructor-role "CRU own" access is deferred.
- Uploads need a signed ticket from `POST /api/v1/videos/upload-tickets/` (staff 2FA policy); tusd's pre-create
  hook rejects anything else. Videos in use cannot be deleted.

## YouTube sync (slice 007a, `specs/007a-youtube-playlist-sync/contracts/site-api.md`)
- Super Admin, Admin, Content Editor, Reviewer: view, link, "Sync now", unlink, "Keep on the website", "Bring back"
  (model permissions on `PlaylistLink`, granted by migration). Instructor, Learner, Visitor: nothing.
- Publishing synced lessons follows the page permissions and review workflow; the sync itself never publishes new
  content. The API key is never shown, only "set / missing / rejected".

## Q&A (slice 007, `specs/007-video-qa/contracts/permissions.md`)
- Question pages inherit the root page permissions: Admin creates and publishes, Content Editor creates and edits
  (publishing goes to review when the workflow is on), Reviewer edits and publishes.
- Permission `qa.review_suggestion`: Super Admin, Admin, Content Editor, Reviewer. They use "Suggested questions" in
  `/cms-admin/`. Every decision goes through the decision page and is audit-logged without the learner's text.
- Learners see and change only their own suggestions (another id answers 404). Comments on Questions are moderated
  like all comments; Questions have no instructor.

## Comments (slice 006, `specs/006-engagement/contracts/permissions.md`)
- Permission `engagement.moderate_comment`: Super Admin, Admin, Reviewer. They use the queue at `/cms-admin/` ("Comments
  to review") and the on-site controls. Content Editors don't moderate.
- A user linked through `Instructor.user` to a course's instructor gets a badge, and the on-site controls (pin, instructor
  answer, hide) on that course only, under the staff 2FA policy. They have no CMS access and can't release held comments.
- The threshold, pre-moderation and the profanity list are in site settings: Admin only.
- Decisions are audit-logged without comment text, so erasing a comment truly erases it.

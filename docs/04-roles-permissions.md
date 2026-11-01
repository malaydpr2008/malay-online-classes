# 04 · Roles & Permissions

Roles are Django **Groups** seeded by a migration (`accounts.0002_seed_roles`). Wagtail page
permissions are set per subtree. A user can hold several roles. Staff roles **require 2FA**.

## Roles
| Role | Purpose |
|---|---|
| **Super Admin** | Owner. Everything, including role assignment and site settings |
| **Admin** | Everything except managing Super Admins and destructive system settings |
| **Content Editor** | Create and edit courses, lessons, pages, Q&A, media. Submits for review (or publishes, if the workflow is off) |
| **Reviewer / Moderator** | Approve or publish content, moderate comments and questions |
| **Instructor** | Edit only the courses they are assigned to. Answer comments on them |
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
| Q&A questions | CRUDP | CRUDP | CRU | RUP | — | — | — | — | — | suggest |
| Comments moderation | CRUD | CRUD | — | RUD | RU own courses | — | — | — | — | own C/U/D |
| Site settings | RU | RU | — | — | — | — | — | — | — | — |
| Users & roles | CRUD | CRU (not SA) | — | — | — | — | — | — | — | own profile |
| Enquiries | CRUD | CRUD | — | — | — | CRU | R | — | — | submit |
| Students/admissions | CRUD | CRUD | — | — | — | CRU | R | R own batches | R self | — |
| Batches/programs | CRUD | CRUD | — | — | — | R | R | R own | R own | R public |
| Fee plans | CRUD | CRUD | — | — | — | R | CRU | — | R own | R public |
| Payments/receipts | CRUD* | CRU* | — | — | — | R | CRU* | — | R own | — |
| Attendance/results | CRUD | CRUD | — | — | — | R | — | CRU own | R own | — |
| Reports | R | R | — | — | R own courses | R admissions | R fees | R own batches | — | — |
| Audit log | R | R | — | — | — | — | — | — | — | — |

\* Payments are **never hard-deleted**. A correction is a reversal entry with a reason (see `07-institute.md`).

## Implementation notes
- The backend enforces every rule with DRF permission classes and queryset scoping. The UI only
  hides what the API already forbids.
- Object-level scoping ("own courses", "own batches") is done in querysets via assignments.
  No `django-guardian` unless it is needed.
- Role changes and logins of staff are audit-logged. A staff session expires after 12 h idle.
- Initially only Super Admin and Admin are used. The other roles are ready for delegation.

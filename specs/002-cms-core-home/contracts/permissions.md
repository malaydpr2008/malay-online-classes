# Contract: CMS permissions and admin policy

## Admin policy (`/cms-admin/` — every path, incl. login/logout/password, choosers, previews, API endpoints of the admin)
| Check (in order) | Failing → |
|---|---|
| signed in | 302 `/auth/login?next=<path>` |
| active staff | 403 |
| TOTP enrolled | 302 `/me/security?setup=2fa&next=<path>` |
| 2FA used this session | 302 `/auth/login?reauth=mfa&next=<path>` |
| `wagtailadmin.access_admin` | 403 |
| path is `/cms-admin/users/…` or `/cms-admin/groups/…` | 404 (role management stays in `/admin/`) |

## Role → Wagtail permissions (data migration `cms.0002`)
| Role | Admin access | Pages (root) | Images/documents (root collection) | Testimonial | Nav / Footer / Announcement / SiteSettings |
|---|---|---|---|---|---|
| Super Admin | ✓ (superuser) | all | all | all | all |
| Admin | ✓ | add, change, publish, bulk_delete, lock, unlock | add, change, choose, delete | add, change, delete | add, change, delete (settings: change) |
| Content Editor | ✓ | add, change | add, change, choose | add, change | — |
| Reviewer | ✓ | change, publish, lock, unlock | choose | change | — |
| Others (Instructor, Front Desk, Accountant, Teacher, Student, Learner) | — | — | — | — | — |

Instructor CMS access (own courses) arrives with slice 003.

## Moderation
Wagtail's default workflow "Moderators approval" stays assigned to the root page; its group approval task's groups are set to **Reviewer** and **Admin**. Content Editors save drafts and "Submit for moderation"; Reviewers/Admins approve (publish) or request changes. Users with publish permission can still publish directly.

Wagtail's default groups `Editors` and `Moderators` are deleted when they have no members (they would otherwise count as staff roles).

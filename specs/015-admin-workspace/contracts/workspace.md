# Contract: workspace URLs, permissions and menu (Slice 015)

All URLs are under `/cms-admin/` and inherit the staff 2FA policy (`cms.admin_policy`). There is no public URL and no
change to `/api/v1/*`.

## URLs

| URL | Name | Method | Permission | Notes |
|---|---|---|---|---|
| `/cms-admin/` | `wagtailadmin_home` | GET | workspace access | `?period=7|30|90` sets and remembers the period |
| `/cms-admin/reports/courses/` | `workspace:course_analytics` | GET | `view_course_analytics` | `?period=7|30|90|all`, `?ordering=`, `?export=csv|xlsx`; Instructor: own courses only |
| `/cms-admin/reports/courses/<course_id>/` | `workspace:course_funnel` | GET | `view_course_analytics` | 404 for a course outside the viewer's scope or not public |
| `/cms-admin/reports/learners/` | `workspace:learners` | GET | `view_learners` | `?q=`, filters role, method, joined; 50 per page; no export |
| `/cms-admin/reports/learners/<user_id>/` | `workspace:learner` | GET | `view_learners` | read-only; writes `learner_viewed` |
| `/cms-admin/reports/audit/` | `workspace:audit` | GET | `view_audit` | `?kind=`, `?actor=`, `?from=`, `?to=`, `?before=` (keyset) |

No URL accepts POST, PUT or DELETE. A missing permission answers 403 (Wagtail's standard "no permission" redirect to the
dashboard with a message for signed-in staff).

## Role matrix (what must open; everything else is refused)

| | Super Admin | Admin | Content Editor | Reviewer | Instructor |
|---|---|---|---|---|---|
| Dashboard: attention | all kinds | all kinds | suggested questions, failed videos, sync problems | comments, suggested questions, sync problems | none |
| Dashboard: KPIs, checklist | yes | yes | no | no | no |
| Course analytics | all | all | no | no | own courses |
| Shares report | yes | yes | no | no | no |
| Learners, Audit | yes | yes | no | no | no |

The attention row is each queue's existing permission, read from the code on 2026-11-15: comments
`engagement.moderate_comment` (Super Admin, Admin, Reviewer); suggested questions `qa.review_suggestion` (+ Content
Editor); donation reports `donations.review_donationintent` (Super Admin, Admin); failed videos
`videos.change_videoasset` (Admin, Content Editor); sync problems `ytsync.change_playlistlink` (Admin, Content Editor,
Reviewer). Instructors have no workspace access (slices 002 and 003 test this) and this slice does not grant it.
The Instructor column applies once the owner grants `wagtailadmin.access_admin` and
`workspace.view_course_analytics` to the Instructor role; `workspace.scope` already limits them to their own courses.

## Menu (one table in `workspace/menu.py`)

| Order | Group | Items (existing unless marked new) |
|---|---|---|
| 1 | Dashboard | home |
| 2 | Content | Pages, Images, Documents, Navigation, Footer |
| 3 | Courses | Courses (the courses section of the page tree), Course setup (Subjects, Tags, Instructors, Learning paths), Videos, YouTube sync |
| 4 | Community | Comments to review (count), Suggested questions (count) |
| 5 | Donations | Donations (count of waiting reports) |
| 6 | Reports | Course analytics (new), Shares, Learners (new), Audit (new), Wagtail's own reports the role may see |
| 7 | Settings | Site settings, and Wagtail's settings items the role may see; "Users and roles" links to `/admin/` (new link, Super Admin and Admin) |

A group with no visible item is not shown. An item not named in the table stays at the end and fails
`test_every_item_is_grouped`.

## Attention registry (for later slices)

```python
workspace.attention.register(
    key="comments",
    label="Comments to review",
    icon="comment",
    order=10,
    count=lambda user: ...,     # only what this user may act on
    allowed=lambda user: ...,   # the queue's own permission policy
    url=lambda: ...,            # the queue, filtered to waiting items
)
```

The institute slices add their kinds (enquiries, dues) with the same call.

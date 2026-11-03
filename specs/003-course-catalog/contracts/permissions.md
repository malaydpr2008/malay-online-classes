# Contract: Permissions, redirects and documents (slice 003)

Builds on `specs/002-cms-core-home/contracts/permissions.md` (staff 2FA policy on every `/cms-admin/` URL,
root page permissions, "Review before publishing" workflow). Data migration `courses.0002_permissions`.

## Pages (Course, Chapter, Lesson, CoursesIndex)
Inherited from the root `GroupPagePermission`s of 002 — no new grants:
| Role | Rights |
|---|---|
| Super Admin | all (superuser) |
| Admin | add, change, publish, bulk_delete, lock, unlock |
| Content Editor | add, change (publish goes through review) |
| Reviewer | change, publish, lock, unlock |
| Instructor, Front Desk, Accountant, Teacher, Student, learners | no CMS access (clarification 2) |

## Snippets
| Model | Admin | Content Editor | Reviewer |
|---|---|---|---|
| Subject, Tag, Instructor | add, change, delete | add, change | change |
| LearningPath | add, change, delete, publish | add, change | change, publish |
| Redirect (`wagtailredirects`) | add, change, delete | — | — |

## Documents
Existing root-collection permissions from 002 (Editor add/change/choose; Reviewer choose; Admin all). Public
download rule: research R13 (ReferenceIndex → public content only).

## Tests (pytest)
- `courses/tests/test_permissions.py`: Editor can create a course/chapter/lesson and submit, cannot publish;
  Reviewer can publish; Instructor-role user gets 403 on `/cms-admin/`; snippet permissions per table.
- `courses/tests/test_public_rule.py`: every API endpoint hides draft/unpublished/empty courses, draft chapters
  and lessons, archived subjects and draft paths; document download 404s for documents only referenced by drafts.
- `courses/tests/test_redirects.py`: slug change and move of course, lesson, subject and path → permanent
  redirects (both locales via lookup), chain flattening, live-path shadow removal, admin-only redirect editing.

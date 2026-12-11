# Data model: Slice 025

App `setu`, migration `0002`. `models.py` becomes a package: `models/institutes.py` (024) and `models/students.py`.
All rows below have `institute` (CASCADE) and the manager with `of(institute)`. ⛓ = composite foreign key (R1).

**Course**: `name` (≤ 120, once per institute) · `about` (≤ 500) · `subjects` (array, ≤ 15 × 60) · `in_form` · `position`.

**Batch**: `course` ⛓ · `name` (≤ 60, once per course) · `days` (array 1–7) · `starts`, `ends` (time) · `room` (≤ 60) ·
`teacher` ⛓ Person, may be empty · `seats` (1–500) · `closed`.

**FormChoices** (one per institute): `hidden` (array of keys) · `questions` (JSON: key, `en`, `hi`, kind `text`/`yes_no`/`one_of`,
choices).

**Registration**: `course` ⛓ · `sent_by` (CASCADE while open, see below) · `for_self` · `name`, `born`, `phone` · `details` ·
`status` (`new`, `contact`, `waiting`, `accepted`, `declined`) · `reason` · `opened_at` · `decided_by`, `decided_at` ·
`student` ⛓, may be empty · `agreed_version`, `agreed_name`, `agreed_at` · `created_at`.
```
new → contact → accepted | waiting | declined        waiting → accepted | declined
```
`sent_by` is SET_NULL; deleting an account first deletes that person's undecided registrations (`setu.privacy`).

**Student**: `number` (`2027-0001`, unique per institute) · `name`, `born`, `phone` · `details` · `course` ⛓ · `batch` ⛓, may be
empty · `language` · `status` (`active`, `left`) · `search` · agreement as above · `created_at`.

**StudentAccess**: `student` ⛓ · `user` (CASCADE) · `relation` (`self`, `parent`). Unique (student, user); one `self` per
student.

**JoinCode**: `student` ⛓, one to one · `digest` · `expires_at` · `made_by`.

**StudentPaper**: `student` ⛓ · `kind` (`photo`, `paper`) · `name` (≤ 80) · `content` · `type`. One photo, at most 5 papers.

**StudentLog** (append-only): `student` ⛓ · `action` (`added`, `opened`, `changed`, `batch`, `left`, `back`, `paper_added`,
`paper_removed`, `slip`, `connected`, `disconnected`) · `by` (SET_NULL) · `detail` (names of fields, never values) ·
`created_at`.

**Series**: `kind` · `year` · `last`. Unique (institute, kind, year).

**Record** (024) gains: `course_saved`, `batch_saved`, `form_changed`, `students_downloaded`, `student_deleted` (with the
number and the reason).

**PublicPage** (delivery B, one per institute): `live` and `draft` (JSON, same shape: about, hours, whatsapp, teachers and that
they agreed, logo, pictures with words) · `state` (`draft`, `waiting`, `live`, `returned`) · `version` (grows with each change;
the owner decides about one version) · `reason` · `sent_at` · `checked_by`, `checked_at`.

**PagePicture**: `kind` (`logo` ≤ 480 px, `picture` ≤ 1,280 px) · `content` (JPEG) · `width`, `height`. Public while `live` names it;
deleted a day after no version names it; at most 30 per institute.

**Seat taken** = active students of the batch. **Purge**: declined registrations after 90 days, expired codes.
**Export** (`format_version` 10): `institutes.registrations`, `institutes.students` (number, course, batch, relation).

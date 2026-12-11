# Data model: Slice 026

App `setu`, migration `0005`, new file `models/documents.py`. All rows have `institute` (CASCADE) and the manager with
`of(institute)`. ⛓ = composite foreign key (025 R1).

**DocumentSettings** (one per institute): `signer_name` (≤ 80) · `signer_title` (≤ 60, e.g. "Head", "Director") ·
`receipt_note` (≤ 200) · `kinds` (array of the kinds the institute uses; empty at the start) · `changed_by`, `changed_at`.
No document can be made while `signer_name` is empty.

**IssuedDocument**: `kind` (`receipt`, `admission`, `studies`, `card`) · `number` (text as printed, unique per institute and
kind) · `fy` (2027 for 2027-28) · `code` (10 characters, unique in the table) · `language` (`en`, `hi`) · `student` ⛓,
may be empty (SET_NULL, R11) · `values` (JSON, checked per kind, below) · `made_by` (SET_NULL), `made_at` · `cancelled_at`,
`cancelled_by`, `reason` (≤ 200) · index (institute, kind, `-made_at`) and a `search` text (name and number).
A partial unique index allows one live card per student: (institute, student) where `kind = 'card'` and not cancelled.

`values` per kind (all with `institute_name`, `signer_name`, `signer_title`, `date`):
- `receipt`: `received_from` (≤ 120), `student_name`, `student_number` (may be empty), `purpose` (≤ 200), `rupees` (1 to
  1,000,000), `words` (as printed), `way` (`cash`, `upi`, `cheque`, `bank`, `other`), `reference` (≤ 40), `note`.
- `admission`: `student_name`, `student_number`, `guardian` (first parent's name, may be empty), `course`, `batch`, `days`,
  `starts`, `ends`, `room`, `from` (date).
- `studies`: `student_name`, `student_number`, `guardian`, `course`, `since` (date of joining), `purpose` (≤ 160).
- `card`: `student_name`, `student_number`, `course`, `batch`, `valid_until`, `institute_phone`. The photo is read at
  download time (it is the student's own paper; a deleted photo leaves the box empty).

**Series** (025) gains the kinds `receipt`, `admission`, `studies`, `card`; for them `year` is the start of the financial year.

**ClassDay**: `batch` ⛓ · `day` (date) · `saved_by` (SET_NULL), `saved_at`. Unique (institute, batch, day). Pair key for ⛓.

**Mark**: `class_day` ⛓ (CASCADE) · `student` ⛓ (CASCADE) · `present` (bool). Unique (class_day, student).

**ClassDayLog** (append-only): `class_day` ⛓ (CASCADE) · `by` (SET_NULL) · `absent` (count) · `changed` (array of student
numbers whose mark changed; empty the first time) · `created_at`.

**Record** (024) gains: `document_made`, `document_cancelled`, `documents_set`, `receipts_downloaded`,
`attendance_downloaded`. **StudentLog** (025) gains `document` (a document made for the student; detail: kind and number).

**Export** (`format_version` 11): a member's `institutes.students` gains, per student, the documents (kind, number, date,
cancelled) and the attendance counts per month. **Purge**: none new; marks go with the student, documents with the institute.

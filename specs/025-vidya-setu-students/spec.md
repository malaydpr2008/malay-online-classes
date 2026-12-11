# Feature Specification: Courses, batches, registration and students of an institute (Slice 025)

**Feature Branch**: `025-vidya-setu-students`

**Created**: 2026-12-11

**Status**: Approved (owner, 2026-12-11: "start slice 025"; plan: `docs/11-vidya-setu.md`, owner, 2026-12-11)

**Input**: "Institute public page, courses, batches, registration with alerts, students, joining slips, parent accounts"
(`docs/08-slice-roadmap.md` § 025, `docs/11-vidya-setu.md` parts 4 and 5)

**Owner decisions already made**: V4 no prices to pay, UPI or bank account anywhere; V5 the institute decides about course
and batch, visitors never see batches; V6 our staff see totals only; V7 every student has a website account, connected by a
registration or a slip, and a parent may hold several children; V11 the public page waits for the owner's check. Still
valid: D4 website only, D6 and D7 sign-up is not changed.

**Deliveries**: **A** (US1–US4: inside, registration, slips; in two steps, see the plan) and **B** (US5: the public page). A is useful alone: the
institute sends its registration link on WhatsApp.

## Clarifications

### Session 2026-12-11 (decided while writing, to change if the owner objects)

- **What must be filled in** to register: the student's name, date of birth, a phone number, the course; for a student under
  18 also a parent's name and their agreement. Everything else is asked but may stay empty.
- **Who may register**: any signed-in member, for themselves or for their child. Not signed in: sign in or sign up first, then
  the form opens.
- **A waiting registration** can be corrected or taken back by the person who sent it, until the institute accepts or declines.
- **Seats** are a number the institute sets. A full batch is shown as full and can still be chosen on purpose: the front desk
  knows its room.
- **Photo and papers** are optional, seen only by Head and Front desk, and kept in the database like the application paper
  until the server has a private folder with its own backup.
- **Teachers** see the students of their own batches (name, class, photo), never phones, addresses or papers.

## User Scenarios & Testing *(mandatory)*

Actors: **Head**, **Front desk**, **Page manager**, **Teacher** (people of an institute), **Member** (signed in), **Student**
and **Parent** (members connected to a student's record), **Owner** (Super Admin).

### User Story 1 - The institute sets up its courses and batches (Priority: P1)

Asha, head of Shreeji Tutorials, opens **Courses** and adds "Class 10: Maths and Science" with its subjects. Then she adds two
batches: "10-A, morning", Monday to Saturday 7 to 9, room 2, teacher Ravi, 30 seats, and "10-B, evening".

**Independent Test**: add a course with subjects, a batch in it, change both, close the batch.

**Acceptance Scenarios**:

1. **Given** a head or the front desk, **When** they save a course with a name, **Then** it can be chosen in the registration
   form at once. It can be hidden from the form without touching its students.
2. **Given** a course, **When** they add a batch with days, times, room, teacher and seats, **Then** the list shows how many
   seats are taken.
3. **Given** a batch with students, **When** somebody wants to delete it, **Then** it can only be closed; its students stay.
4. **Given** a teacher, **When** they open the institute, **Then** they see only their own batches and can change none.

---

### User Story 2 - A student registers and the institute decides (Priority: P1)

Meena's father gets the institute's link on WhatsApp. He opens it, signs in, chooses "for my child", fills in the form in Hindi
and sends it. The institute's head and front desk read on Telegram that a registration came, without the child's data in the
message. The front desk opens **Registrations**, calls him, presses **Accept** and chooses batch 10-A. He is told, and finds
Meena's page in his account: her course, batch and times.

**Independent Test**: register as a parent, accept into a batch, see the child's page.

**Acceptance Scenarios**:

1. **Given** an open institute with a course, **When** somebody opens its link, **Then** they read its name, city and courses,
   and can start the form after signing in.
2. **Given** the form, **When** it is sent, **Then** the sender reads "The institute will contact you about fees", and the head
   and front desk are alerted on Telegram and by one email.
3. **Given** new registrations, **Then** the list shows them first, and those nobody opened for 2 days above all others.
4. **Given** a registration, **When** the front desk marks it as in contact, accepts it (with or without a batch), puts it on
   the waiting list or declines it with a reason, **Then** the sender is told on the website and, if connected, on Telegram,
   and by email for accepted and declined.
5. **Given** an accepted registration, **Then** a student with a number exists, connected to the sender's account as self or
   as parent.
6. **Given** a student under 18, **When** the form has no parent's agreement, **Then** it can't be sent; the agreement is kept
   with its wording, its moment and who gave it.
7. **Given** the same child registered twice in the same institute, **Then** the front desk sees a note before accepting.
8. **Given** anybody who isn't Head or Front desk, **Then** no address shows them a registration.

---

### User Story 3 - A family at the counter (Priority: P1)

A mother without a phone at hand comes to the office. The front desk presses **New student**, fills in the same form with her
and prints a slip with a code and a QR. At home she scans it, signs in and sees her son's page. The institute used the record
from the first minute.

**Independent Test**: add a student at the desk, print the slip, connect another account with its code.

**Acceptance Scenarios**:

1. **Given** the front desk, **When** they save the form, **Then** the student exists at once and can be put into a batch.
2. **Given** a student without an account, **When** they press **Slip**, **Then** they get a PDF in the family's language with
   the institute's name, the student's name, a code of 8 characters and its QR. It works once and for 30 days.
3. **Given** the slip, **When** a signed-in person scans or types the code and says whether they are the student or a parent,
   **Then** the record is connected, and the front desk sees by whom.
4. **Given** a used, expired or wrong code, **Then** the same plain answer comes each time, and after ten tries in an hour the
   person waits.
5. **Given** a connected account that is the wrong one, **When** the front desk removes it, **Then** that account loses the
   student's page at once.

---

### User Story 4 - Students, parents and papers (Priority: P2)

The front desk searches "Meena", opens her record, corrects the phone number, adds her mother as a second parent and a photo of
her last marks sheet. The head downloads the list as a file for Excel.

**Acceptance Scenarios**:

1. **Given** a search by name, phone or number, **Then** the list answers while typing stops, also with 2,000 students.
2. **Given** a student, **Then** Head and Front desk see details, parents, papers, batch and the connected accounts, and can
   change them; every look and every change stands in the student's history for the head.
3. **Given** a student who left, **When** they are marked as left, **Then** their seat is free and their record stays.
4. **Given** a record made by mistake, **When** a head deletes it, **Then** a reason is asked and it is gone with its papers.
5. **Given** the form, **When** somebody presses **Print empty form**, **Then** they get a PDF in Hindi or English with the
   institute's name; a filled-in one prints the same way.
6. **Given** a parent with two children, also in two institutes, **Then** their account shows both.

---

### User Story 5 - The public page (Priority: P2)

The page manager opens **Public page**, adds a logo, a picture, a text about the institute, the teachers and contact details,
and sends it for the check. The owner looks at it under Vidya Setu and presses **Publish**. People find it under the institute's
own address, with a **Register** button.

**Acceptance Scenarios**:

1. **Given** a head or page manager, **When** they save, **Then** only they see it; **Send for the check** alerts the owner.
2. **Given** a page that waits, **When** the owner publishes it, **Then** it is public within a minute. If the owner sends it
   back with a reason, the institute reads it.
3. **Given** a public page, **When** text or pictures change, **Then** the old version stays public until the owner has checked
   the new one. Courses, phone and address follow at once.
4. **Given** a paused institute, **Then** its page and its registration form are gone within a minute.
5. **Given** the page, **Then** it never shows batches, prices, students or a person who hasn't agreed to be named.
6. **Given** search engines, **Then** pages of institutes aren't in them before slice 031, except Shreeji's if the owner wants.

### Edge Cases

- Two people of the office accept the same registration at the same moment: one student, one number.
- The last seat is given twice at the same moment: the second one reads that the batch is full and can confirm.
- A person registers for themselves and is under 18: a parent's name and agreement are asked all the same.
- A course is hidden while somebody fills in the form: the registration still arrives.
- The sender deletes their website account: a registration that still waits goes with it; an accepted student stays the
  institute's record, without the connection.
- A name in Hindi is found when typed in Hindi; a number is found with or without +91 and spaces.
- The institute is paused while a registration waits: nothing can be decided, and the sender reads that it takes longer.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Courses (name, text, subjects, shown in the form or not) and batches (course, name, days, times, room, teacher,
  seats, open or closed) are managed by Head and Front desk. A batch or course with students is never deleted.
- **FR-002**: Every row belongs to one institute, and PostgreSQL itself refuses a row that points at one of another institute
  (composite foreign keys, ADR-0019 wall 3).
- **FR-003**: The registration form exists once and serves the website, the counter and the printed page.
- **FR-004**: An institute can hide the optional parts of the form and add up to 10 questions of its own (short text, yes or
  no, one of several), in Hindi and English.
- **FR-005**: States: new → in contact → accepted, waiting list or declined; from the waiting list to accepted or declined.
  Accepted and declined are final. Each step records who and when.
- **FR-006**: Alerts never carry the name, age or phone of a student. One email per registration to the institute's own list
  (at most 3 addresses), at most 30 a day per institute; above that only Telegram and the website.
- **FR-007**: Student numbers count up per institute and year, without gaps, also when two are made at the same moment.
- **FR-008**: A slip's code is kept only as a hash, works once and for 30 days; a new slip ends the old one.
- **FR-009**: The student's page (student and parents) shows institute, course, batch, days, times and room. Nothing else
  before slice 030.
- **FR-010**: Every look by staff into a student's record, and every change, is recorded for the heads (who, when, which
  fields; never the values).
- **FR-011**: The download for Excel is made by a head only, is recorded, and can't carry a formula.
- **FR-012**: Our staff see counts of students, registrations and batches per institute, nothing more.
- **FR-013**: Pictures are drawn again without hidden data; papers are photos or PDFs of at most 5 MB, five per student.
- **FR-014**: A member's data export holds their registrations and the students connected to them; deleting the account follows
  the edge case above.
- **FR-015**: No field, page, form or PDF of this slice holds a price, UPI, account number or payment link.
- **FR-016**: Everything exists in Hindi and English and works on a phone of 360 px width.

### Key Entities

Course · Subject · Batch · FormQuestion · Registration · Student · Guardian · StudentPaper · Enrollment · StudentAccess
(account ↔ student, as self or parent) · JoinCode · PublicPage.

## Success Criteria *(mandatory)*

- **SC-001**: A parent registers a child on a phone in under 5 minutes, sign-up not counted.
- **SC-002**: From a new registration to a student in a batch in under 1 minute at the desk, the call not counted.
- **SC-003**: The other-institute test of slice 024 covers every new address and finds nothing; a direct database insert across
  institutes is refused.
- **SC-004**: Two hundred registrations sent at once give two hundred registrations; fifty accepted at once give fifty numbers
  without a gap or a double.
- **SC-005**: A search among 2,000 students answers in under 300 ms on the server.
- **SC-006**: Hindi names print correctly in the PDFs (compared as pictures in CI).
- **SC-007**: The existing account tests pass unchanged; the home page's script budget is unchanged.

## Assumptions and what stays out

- Attendance, receipts, identity cards, letters: slice 026. Coins: 027. Visitors, events, news, gallery: 028. Directory and
  posters: 029. Notices, questions and the full student page: 030.
- "Join as a visitor" comes with slice 028, when visitors get something from it. Until then a person simply registers.
- No import of old student lists in this slice. Shreeji's students register for April.

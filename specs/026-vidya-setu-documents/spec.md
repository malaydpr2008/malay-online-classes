# Feature Specification: Documents and attendance of an institute (Slice 026)

**Feature Branch**: `026-vidya-setu-documents`

**Created**: 2026-12-12

**Status**: Draft, waiting for the owner's approval (owner, 2026-12-12: "start slice 026, certificates later in their own
system")

**Input**: "Institute documents (forms, receipts, identity cards, letters) and attendance" (`docs/08-slice-roadmap.md` § 026,
`docs/11-vidya-setu.md` part 5 "Documents and attendance")

**Owner decisions already made**: V4 and V10 (we keep no money records: a receipt is a paper the institute fills in, no fee
plans, dues or totals); V6 our staff never see an institute's documents; documents and attendance are optional for an
institute. For Shreeji (2026-12-11): there is no receipt, card or form yet, we design them all; receipt numbers start again at
1 each April (`2027-28/0001`); receipts are made by Head and Front desk, not by teachers; the head is the one who signs.
**2026-12-12:** certificates come later in **their own certification system**, for website courses and institutes alike.
026 makes **no certificates**; it builds the numbering and the "real or not" check so that the later system reuses them.

**Deliveries**: **A** (US1, US2: receipts, the check, the documents page), **B** (US3, US4: attendance, what families see),
**C** (US5, US6: letters and identity cards). Each is useful alone and goes live by itself. Shreeji needs A and C for the April
admissions and B from the first class.

**Data, not code**: names, phone numbers and titles of Shreeji's people are typed in on the website by the institute. None of
them is written into code, seeds, tests or docs (the repository is public).

## Clarifications

### Session 2026-12-12 (decided while writing, to change if the owner objects)

- **Marks sheet** (docs/11 part 5) is not in 026: marks belong to results, which come with the certification system or slice
  030. The roadmap row for 026 never had it.
- **Who signs**: every letter and card carries the head's name and title as the institute types them under **Documents**, and
  an empty line for the hand signature and stamp. No picture of a signature is stored: anybody at the desk could otherwise
  print it.
- **Who cancels a receipt**: only a head, with a reason. The front desk can make receipts but not take them back, so money
  taken at the desk can't disappear quietly.
- **Receipt date**: today, or up to 30 days back (papers written by hand during a network cut), never ahead. The number is
  given when it is saved, in the financial year of that date.
- **Received from**: a name typed in, filled in for you when a student is chosen (the parent's name, else the student's).
  A receipt may be for somebody who isn't a student yet.
- **Ways of payment** on a receipt: cash, UPI, cheque, bank transfer, other; with an optional reference (UPI or cheque
  number). The institute's own UPI ID or bank account is never on a receipt (V4).
- **The identity card** shows the institute's phone, not the family's: a lost card mustn't give away a child's home.
- **Attendance** is one mark per student, batch and day: present or absent. "Late" and "leave" are not kept. A class on a day
  that isn't the batch's usual day can still be marked.
- **Who marks**: the batch's teacher, a head or the front desk. The teacher can correct their marks until the end of the next
  day, a head and the front desk later too; every correction is written down.
- **Families see** attendance and their own documents in the student's page (a small part; the full student page is
  slice 030). Messages to parents about an absence come with notices in slice 030.

## User Scenarios & Testing *(mandatory)*

Actors: **Head**, **Front desk**, **Teacher** (people of an institute), **Student** and **Parent** (members connected to a
student), **Anybody** (with or without an account), **Owner** (Super Admin).

### User Story 1 - A receipt at the desk (Priority: P1)

A father pays the first month's fee in cash. The front desk opens **Documents → New receipt**, chooses his daughter, and the
form already says the father's name. They type "Fee for April 2027", 1,500, cash, and press **Make receipt**. The PDF says
`2027-28/0001`, the amount in figures and in words ("Rupees One Thousand Five Hundred only"), the institute's name and logo,
and a small QR. The front desk sends it on WhatsApp or prints it.

**Independent Test**: make two receipts, the second gets the next number; the head cancels one, its number stays.

**Acceptance Scenarios**:

1. **Given** Head or Front desk, **When** they save a receipt with a name, a purpose, an amount and a way of payment,
   **Then** it gets the next number of its financial year and a PDF in the language they chose.
2. **Given** a receipt, **Then** it can't be changed or deleted. **When** a head cancels it with a reason, **Then** its number
   stays used, the PDF says "Cancelled" across the page, and the list shows it as cancelled.
3. **Given** the first receipt made on or after 1 April 2027, **Then** its number is `2027-28/0001`.
4. **Given** twenty receipts made at the same moment, **Then** they carry twenty numbers without a gap or a double.
5. **Given** the list of receipts, **Then** it can be searched by name, number and month, and shows **no total** anywhere.
6. **Given** a teacher or a page manager, **Then** no address shows them a receipt.
7. **Given** an amount of ₹0, a negative one or one over ₹10,00,000, **Then** it is refused.

---

### User Story 2 - Real or not (Priority: P1)

A school clerk gets a copy of a receipt and scans its QR with a phone. The page that opens, without signing in, says:
"Issued by Shreeji Tutorials · Receipt · 2027-28/0001 · 1 April 2027 · Valid". Another QR, of a cancelled receipt, says
"Cancelled on …". A made-up code says "No document with this code".

**Independent Test**: scan the QR of a PDF, see the four facts; cancel it, see "Cancelled".

**Acceptance Scenarios**:

1. **Given** any document of this slice, **Then** its PDF carries a QR and a printed check code that open the same page.
2. **Given** the page, **Then** it shows only the institute's name, the kind, the number, the date and valid or cancelled:
   never a person's name, an amount or a photo.
3. **Given** a code nobody issued, **Then** the same plain answer comes each time, and after 30 checks in an hour from one
   address the checker waits.
4. **Given** a paused institute, **Then** its documents still check as they are. **Given** an institute whose records were
   deleted after leaving, **Then** its codes answer "No document with this code".
5. **Given** the check page, **Then** search engines don't index it.

---

### User Story 3 - Attendance on a phone (Priority: P1)

Ravi teaches batch 10-A. At 7:05 he opens **Today** on his phone: "10-A, 7:00 to 9:00, attendance not marked". He taps it;
every student is marked present. He taps the three who are missing and presses **Save**. At the end of the month the head
prints the batch's attendance sheet.

**Independent Test**: mark 30 students with 3 absent in under 30 seconds; correct one mark; print the month.

**Acceptance Scenarios**:

1. **Given** a teacher, **When** they open **Today**, **Then** they see their batches that have class today, marked or not;
   a head and the front desk see all batches.
2. **Given** the list of a batch, **Then** everybody starts as present, one tap switches a student, and one **Save** keeps
   the whole day. Saving the same day again replaces the marks.
3. **Given** a teacher, **When** the day after next has begun, **Then** they can't change that day any more; a head and the
   front desk still can. Every change stands in the batch's history with who and when.
4. **Given** a student who joined the batch later or left it, **Then** they appear only on days they were in it.
5. **Given** a batch and a month, **When** somebody presses **Attendance sheet**, **Then** they get a PDF (A4, landscape)
   with a column per day of class and a row per student, and the days present out of the days marked.
6. **Given** a teacher, **Then** they can mark only their own batches, and no address shows them another batch.
7. **Given** the network drops while saving, **Then** the taps stay on the screen and **Save** can be pressed again.

---

### User Story 4 - The family sees it (Priority: P2)

Meena's father opens My account → Vidya Setu → Meena. Below her batch and times he reads "This month: present 18 of 20 days"
and the two days she was absent, and under **Documents** her receipts and her identity card, each to download.

**Acceptance Scenarios**:

1. **Given** a connected student or parent, **Then** they see attendance of the current and the last month, and the
   documents made for that student that aren't cancelled.
2. **Given** a receipt made for a typed name without a chosen student, **Then** no family sees it.
3. **Given** a connection removed by the front desk, **Then** the attendance and the documents are gone from that account at
   once.

---

### User Story 5 - Letters (Priority: P2)

A mother needs a paper for the school that her son studies at the institute. The front desk opens his record → **Documents →
"Studies here" letter**, types the purpose ("for the school's scholarship form"), and prints it. The letter is on the
institute's letterhead, numbered, with the head's name and title under an empty line for the signature and stamp, and a QR.
When a student is accepted into a batch, the front desk can also print an **Admission letter**: course, batch, days, times,
room, from which date.

**Acceptance Scenarios**:

1. **Given** a student, **When** Head or Front desk make a letter, **Then** what it says is fixed at that moment: a later
   change of the student's name or batch doesn't change a letter already made.
2. **Given** the institute hasn't typed the head's name for documents, **When** somebody makes a letter, **Then** they are
   asked to fill it in first (a head) or told to ask the head (front desk).
3. **Given** a letter, **Then** a head can cancel it with a reason, like a receipt.
4. **Given** the registration form of slice 025, **Then** it is the **admission form**, and it and the slip now carry the
   institute's logo too.

---

### User Story 6 - Identity cards (Priority: P2)

Before the first class the head opens batch 10-A → **Identity cards**, sets "valid until 31 March 2028", and prints one A4
sheet with ten cards to cut. Each card has the institute's name and logo, the student's photo, name, number, course and
batch, the institute's phone, the head's name and a QR. A student who loses a card gets a new one; the old card then checks
as cancelled.

**Acceptance Scenarios**:

1. **Given** a student with a photo, **When** a card is made, **Then** it is one card of 85.6 × 54 mm (bank card size) as a
   PDF, or ten on one A4 page for a batch.
2. **Given** a student without a photo, **Then** the card has an empty box for a photo to paste.
3. **Given** a new card for the same student, **Then** the earlier one is cancelled by itself, with the reason "new card".
4. **Given** a Hindi name, **Then** it prints correctly on the card (compared as a picture in CI).

### Edge Cases

- Two people make the last receipt of March and the first of April at the same moment: each gets the number of its own
  financial year.
- A receipt dated 31 March is saved on 2 April: it is numbered in 2026-27's row, the next free number there.
- The institute is paused: documents can be downloaded and checked, nothing can be made or cancelled, attendance can't be
  saved.
- A student's account is disconnected or deleted: documents stay the institute's records.
- A student is deleted by a head (slice 025): their attendance goes with them; their documents stay as issued, without the
  link, so numbers never vanish and checks still answer.
- A batch has no students: **Today** shows it, and marking it says there is nobody to mark.
- The amount in words for ₹1,00,000 is "Rupees One Lakh only" / "एक लाख रुपये मात्र" (Indian counting, not "hundred thousand").
- A teacher of 10-A is changed to 10-B: from then on they mark 10-B; 10-A's earlier days stay as marked.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every document made in this slice (receipt, admission letter, "studies here" letter, identity card) is one
  row that never changes after it is made, except to be cancelled with a reason by a head. What it shows is copied into it
  when it is made.
- **FR-002**: Each kind has its own number series per institute and financial year (April to March), without gaps, also
  under parallel use. Receipts look like `2027-28/0001`; the other kinds carry a short letter before it (`AL/`, `SL/`, `ID/`).
- **FR-003**: Each document has a check code that can't be guessed or counted (at least 50 random bits), printed and in a QR.
  The check page and its address are made so that the later certification system adds its own kinds to the same page.
- **FR-004**: Amounts are integer paise; a receipt holds whole rupees only (₹1 to ₹10,00,000), with the amount in words in
  the receipt's language, counted the Indian way.
- **FR-005**: No screen, API answer, PDF or download of the service sums receipts, shows dues or holds the institute's UPI ID,
  bank account or a payment link.
- **FR-006**: Head and Front desk make receipts, letters and cards; only a head cancels. Teachers and page managers never see
  a document. Every document made or cancelled, and every list downloaded, is in the institute's records (who, kind,
  number; never the amount or a name).
- **FR-007**: **Documents** settings, by a head: name and title of the head as they appear on papers, a line at the foot of
  receipts (≤ 200 characters, e.g. "Fees once paid are not returned"), which documents the institute uses (all off at the
  start until the head names who signs).
- **FR-008**: Attendance: one mark per student, batch and day, present or absent, saved as one day at a time. The marks,
  the history of changes and the monthly sheet are the institute's; marks are never shown to another student or family.
- **FR-009**: **Today** shows, per role, the batches with class today and whether attendance is marked.
- **FR-010**: A student and their parents see attendance of this and the last month and their own documents that aren't
  cancelled.
- **FR-011**: The head's download of everything (slice 031) will include documents and attendance; until then a head can
  download the list of receipts and a month of attendance as a file for Excel (recorded, no formulas, as in 025).
- **FR-012**: Every new table belongs to one institute with composite keys; the other-institute test covers every new address.
- **FR-013**: Everything exists in Hindi and English, PDFs too, and works on a phone of 360 px; buttons are at least 44 px
  for attendance.

### Key Entities

IssuedDocument (kind, number, check code, frozen values, student or none, cancelled) · DocumentSettings (one per institute) ·
ClassDay (batch, day) · Mark (class day, student, present) · ClassDayLog.

## Success Criteria *(mandatory)*

- **SC-001**: A receipt is made and on WhatsApp in under 1 minute at the desk.
- **SC-002**: Attendance for 30 students with 3 absent is saved in under 30 seconds on a phone (E2E counts the taps; the owner
  tries it on a real phone).
- **SC-003**: Fifty receipts made by eight threads at once carry fifty numbers without a gap or a double; two financial years
  at once stay apart.
- **SC-004**: The other-institute test covers every new address; a check code of another institute's document gives no more
  than the public check page.
- **SC-005**: Receipt, both letters, the card, the batch's card sheet and the attendance sheet print correctly in Hindi and
  English (compared as pictures in CI), and their QR leads to the check page (read by a program from the picture).
- **SC-006**: No total of receipts exists: a test searches the API schema and the web for sums of receipt amounts.
- **SC-007**: The home page's script budget is unchanged; existing tests pass.

## Assumptions and what stays out

- **Certificates** of any kind, and the title under Malay Dixit's name: the certification system, later (owner,
  2026-12-12). Marks and results too.
- Fee plans, dues, reminders of unpaid fees, totals, expenses, salaries: never (V4).
- Messages to parents about absences, notices: slice 030. Attendance by the student themselves (QR in the room): not planned.
- A stamp or signature picture on papers: not in 026 (see Clarifications).
- Old paper receipts are not typed in; the institute's first receipt on the website is `0001` of its financial year.
- The easier interface is its own step right after 026 (owner, 2026-12-11); 026's screens already follow its rules: few
  steps, plain words, big buttons, everything from the menu.

# 07 · Institute Management (offline courses)

> **Since 2026-12-13 (ADR-0020)** the institute service built as Vidya Setu is part of Shreeji Tutorials and carries its
> name; `/institute` is the door to all of it. **The plan is `docs/11-vidya-setu.md`** (slices 024–031). Still valid here:
> the facts about Shreeji Tutorials. No longer built: fee plans, installments, payments, dues, exams and ranks, `/staff`
> and `/portal`.

## The institute: Shreeji Tutorials (owner, 2026-11-27)
The offline institute is **Shreeji Tutorials**, the partner institute of Malay Online Classes. The website keeps
its name and domain; the institute is introduced on the home page and has its own page, `/institute`
(`docs/05-information-architecture.md`). Slices 011–013 run its day-to-day work with the model below.

| | |
|---|---|
| Address | BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan |
| WhatsApp | +91 94687 39118 (also takes calls: the site's "Call" button, owner 2026-12-04) |
| Map | "Get directions" searches the address until a Google Maps share link is entered (Settings → Partner institute) |
| Opening hours | 10 am to 8 pm (days to confirm) |
| Teaching experience | 25 years |
| Students taught | Over 1,000 |
| Results | 100% so far (scope to confirm) |
| Next batches | From April 2027 |
| Demo classes, workshops | Announced later |
| Logo, photos | Provided later by the owner (photos go on `/institute/gallery`; photos of students only with a guardian's consent) |

**Teachers**
- **Padmja Dixit:** 25 years of teaching English. English compulsory and English literature, Class 9 to 12 and
  college.
- **Malay Dixit:** artist, digital artist and filmmaker. Sketching and painting, colour theory, basic animation and
  the full game development pipeline.

**Programs** (two areas; ages, timings and fees to confirm)
| Program | Area | Teacher | For |
|---|---|---|---|
| School English (compulsory + literature) | English | Padmja Dixit | Class 9 to 12 |
| College English (compulsory + literature) | English | Padmja Dixit | College students |
| Sketching, painting and colour theory | Art, Animation and Game Development | Malay Dixit | to confirm |
| Basic animation | Art, Animation and Game Development | Malay Dixit | to confirm |
| Game development (full pipeline) | Art, Animation and Game Development | Malay Dixit | to confirm |

**Filmmaking is not a class.** Malay Dixit's films are a showcase on `/institute` only.

Until slice 011 exists, enquiries come by WhatsApp and phone and are noted by hand; the web enquiry form
(block 27) arrives with 011. Photos of children appear only with a guardian's recorded consent (DPDP).

## Flow
```mermaid
flowchart LR
  E[Enquiry<br/>web form / walk-in / WhatsApp / call] --> F[Follow-ups]
  F -->|converted| A[Admission<br/>student + guardian + documents + consent]
  A --> EN[Enrollment<br/>batch + fee plan]
  EN --> FS[Fee schedule<br/>installments]
  FS --> P[Payments<br/>cash / UPI / bank]
  P --> R[Receipt PDF]
  EN --> AT[Attendance]
  EN --> EX[Exams & results]
  EN --> C[Completion / certificate]
```

## Entities & rules
### Program (offline course)
Name*, subject, description (blocks), duration (weeks), mode (offline / hybrid), syllabus PDF,
linked online course (optional), active flag, public listing flag.

### Fee plan (per program, can have several)
- Types: **one-time**, **installments** (n parts with due offsets, e.g. 40% on admission, 30%
  at +30 days, 30% at +60 days), **monthly** (amount × months, due day of the month).
- Optional admission/registration fee and late fee rule (flat or per day, capped).
- Amounts are stored in **paise**. Plans are versioned, and an enrollment keeps the plan version
  it was created with.

### Batch
Program, name (e.g. "Morning A"), start/end dates, weekdays and time, room, teacher(s),
capacity, status (upcoming / running / completed / cancelled). Waitlist when full.

### Enquiry (lead)
Name, phone (WhatsApp), program interest, source (website / walk-in / WhatsApp / call /
referral / social), notes, assigned to, status: `new → contacted → visit scheduled → converted
| lost (reason)`. Follow-ups have a due date and appear in a front-desk "Today" list. A
click-to-WhatsApp button uses message templates.

### Student & guardian
Student ID (auto, e.g. `MOC-2026-0001`), name, DOB, photo, phone, email, address, school/class,
guardians (relation, phone, primary flag), documents (ID proof, photo, marksheet; private
storage), linked user account (for the portal; invited by SMS, WhatsApp link or email).
**Minors:** guardian consent is recorded before the profile is saved (DPDP).

### Enrollment
Student × batch × fee plan (version), discount/scholarship adjustments (reason, approver),
status: `active · on_hold · completed · dropped · transferred`. A transfer closes one
enrollment and opens a new one, carrying over the paid balance.

### Fees, payments and receipts
- The installment schedule is generated on enrollment and can be edited with an audit trail.
- **Payment** records amount, date, mode (cash / UPI / bank / cheque), reference (UTR or cheque
  number), received by, and notes. It is **allocated** to the oldest due installments first
  (FIFO). Manual allocation is allowed.
- **Receipt:** sequential number per financial year (`RCPT/2026-27/000123`). PDF with institute
  header, student, items, amount in words, mode and reference, and a "computer-generated"
  footer. It can be shared on WhatsApp (link) or printed.
- **Corrections:** payments are never edited or deleted. A reversal entry with a reason is
  created, and the receipt is marked cancelled (and remains in the sequence).
- The institute's UPI QR is printed on fee reminders and receipts so students can pay easily.
  Staff record the UTR.
- **Dues dashboard:** overdue, due this week, by batch, ageing buckets (0–30 / 31–60 / 60+).
  Bulk "send WhatsApp reminder" opens prefilled `wa.me` links one by one, with no API needed.

### Attendance
Class sessions are generated from the batch schedule (can be edited or cancelled). Teachers mark
attendance on mobile: everyone present by default, tap to toggle absent or late. Lock after 48 h
(admin can unlock). Alerts when a student's attendance is < 75%. Monthly sheet export.

### Exams & results
Exam (batch, name, date, max marks, subjects/sections) → results per student, rank and percentage
computed. Optional publishing to the portal. Report card PDF.

### Announcements
To a program, batch or everyone. Shown in the portal, optionally as email, with WhatsApp text to
copy.

### Student portal (`/portal`)
Dashboard: next class, attendance %, fee dues with the UPI QR, receipts, results, announcements,
materials (linked online course lessons and PDFs).

## Reports
Collections (day / month / mode / staff) · Outstanding dues · Admissions funnel (enquiries →
conversions by source) · Batch occupancy · Attendance summary · Student list exports (CSV/XLSX).

## Recommendations for running the institute
1. Publish fee plans per program publicly (transparency builds trust) and keep discounts in a
   documented scholarship policy with a required approver.
2. Enter every enquiry, even walk-ins. The funnel report shows which promotion works.
3. Make recording the UTR mandatory for UPI payments. Reconcile against the bank statement
   weekly with the collections report.
4. Use installment plans with a small upfront part to reduce drop-off. Send reminders 3 days
   before the due date, not after.
5. Link each offline program to free online courses for revision. This is your differentiator
   and pulls online learners into offline admissions.
6. Back up nightly and restrict fee permissions to the Accountant and Admin roles.

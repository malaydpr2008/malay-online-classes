# 07 · Institute Management (offline courses)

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

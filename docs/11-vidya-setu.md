# 11 · Vidya Setu (विद्या सेतु): the institute service

> **DRAFT, 2026-12-11. Waiting for the owner's yes.** Nothing here is built. Until the yes, `docs/07-institute.md`
> and slices 011–013 stay as they are. Parts 1 to 9 are written for the owner, part 10 for whoever builds it.

## 1. The idea
Vidya Setu ("bridge of learning") is a free service inside malayonlineclasses.in. A coaching institute opens an account
and does its daily work there: registrations, students, courses, batches, fee records, attendance, results, notices and
events. Each institute has a public page where people can visit, and a private part only its own people can open.

**Shreeji Tutorials is the first institute** and goes through the same steps as every other one. Coaching institutes come
first, then schools, then colleges.

**We manage the academics and give institutes tools to talk with their students. We never handle their money.**

## 2. Who can do what
| Person | Can |
|---|---|
| **Owner (you)** | Approve or pause institutes, approve public pages and programs, create coins, see totals only |
| **Head** of an institute | Everything in their institute: people and roles, courses, page, reports, download of all records |
| **Front desk** | Registrations, students, batches, joining slips |
| **Accountant** | Fee plans, fee records, receipts, dues |
| **Teacher** | Attendance, results and notices for their own batches |
| **Student** | Their own timetable, attendance, results, fee records and notices |
| **Parent** | The same for their children; one parent account can hold several children |
| **Visitor** | Anybody with a website account who joined the institute: its news, events and gallery. Never batches or students |

One person can have several roles, also in different institutes. Institute staff never enter our own staff area
(`/cms-admin/`), and our staff don't see an institute's students or fees.

## 3. How an institute joins
1. The head signs in to the website, opens **Vidya Setu → Open an institute** and gives the name, city, address, phone,
   what is taught, and one paper that shows the institute is real (a registration paper, or a photo of the signboard).
2. You get an alert, call them, and press **Approve** or **Decline** with a reason.
3. The head gets a short list of first steps: logo, courses, batches, people, page.
4. You check the public page before it goes public, and again when its main text or pictures change.

You can **pause** an institute at any time. Its people then see their records but can't change them, and the public page
is hidden.

## 4. How a student registers
```mermaid
flowchart LR
  A[Join as a visitor] --> B[Choose a course,<br/>fill in the form]
  B --> C[Institute is alerted]
  C --> D{Institute checks}
  D -->|Accept| E[Choose a batch]
  D -->|Ask or call| C
  D -->|Decline| F[Person is told, with the reason]
  E --> G[Student: portal opens]
```
1. A person with a website account joins an institute as a **visitor**.
2. They choose a course and fill in the registration form, for themselves or for their child.
3. The institute is **alerted at once**: on the website, on Telegram if connected, and by email.
   Registrations nobody opened for 2 days are shown again at the top.
4. The front desk checks it and calls if needed: `New → In contact → Accepted | Waiting list | Declined`.
5. Accepted: the front desk chooses the batch. The person is told, and the student portal opens.

**The website shows no UPI, bank account or price to pay.** The person reads: "The institute will contact you about fees."

**At the counter:** the front desk fills in the form with the family and prints a **slip with a code (and QR)**. The student
or parent enters the code in their account, and the record is connected. The code works once and for 30 days. The
institute can already use the record before that.

**The form** is complete from the start: student, parents, address, school and class, course, earlier marks, photo, papers.
Each institute can hide parts and add its own questions. It can be printed **empty** or **filled in** as a PDF, with the
institute's name and logo.

## 5. Daily work of an institute
| Part | What it does |
|---|---|
| **Today** | New registrations, classes today, attendance not marked yet, fees due, notices |
| **Courses, subjects, batches** | The institute decides all of them: days, times, room, teacher, seats, waiting list |
| **Students** | Details, parents, papers, batch history, notes; search; list as a file for Excel |
| **Fee records** | The institute's own fee plans (once, in parts, monthly), discounts with a reason, what was paid and how (cash, UPI, bank), what is due. **Only a record:** the money goes to the institute directly |
| **Receipts** | Numbered PDF with name and logo. A mistake is cancelled with a reason, never deleted |
| **Attendance** | On a phone: everybody present, tap who isn't. 30 students in under 30 seconds |
| **Exams and results** | Marks, ranks, report card PDF |
| **Notices** | To a batch, a course or everybody: in the portal, on Telegram, and as text to copy into WhatsApp |
| **Questions** | A student or parent writes to the institute, the office or teacher answers. The head can read every conversation: no hidden chats between adults and children |
| **Public page** | Courses, news, events, gallery, achievements, and numbers the institute chooses to show, such as years and students taught. No student's name or photo without recorded permission |

Salaries, rent and other expenses are not part of it for now. Hindi and English everywhere, made for phones first.

## 6. Privacy and safety
- Each institute's records are locked apart from all others. An automatic test tries every page and address as a person of
  another institute, on every change; it must find nothing.
- **You see totals only** (how many students, batches, registrations). If an institute asks for help, its head can open its
  records to you for a few days; it is written down and closes by itself.
- Every look into a student's record by staff, and every change, is logged for the head.
- For a child, the form records the parent's agreement (the rule `docs/07` already has for institute students).
- An institute can download everything at any time. After leaving, its records are deleted after 90 days, and from the
  backups within a further 6 months.

## 7. Coins: only the foundation for now
**Rules you decided**
- Only you create coins. Institutes and other people can only **receive** a volume from you and hand it out.
- An institute registers a **program** with us; after your approval it gets its volume. You can also give coins for our own
  events and activities, or at will.
- Coins are handed out as one-time cards, printed or digital. A card works once and then is used up.
- Coins are never sold for money and never changed into money.

**Built now:** the register of programs with your approval, and the **coin book**: every coin created, given or used is one
line that can't be changed or deleted, and the totals must always match.
**Later:** cards and scanning, the members' coin page, the game, certificates.

**Open for later:** the name. "Paisa" is real money, and the same screens show fees in rupees, so I advise another one.

## 8. The steps
Dates are the latest I aim for, if there are no surprises. Each step is tested and goes live by itself.

| Slice | What you get | Latest |
|---|---|---|
| **024** | Vidya Setu opens: an institute applies, you approve, roles and people, the locked-apart records | 10 January 2027 |
| **025** | Courses, batches, registration with alerts, students, joining slips, parent accounts, form PDFs, a simple public page | 5 February |
| **026** | Fee plans, fee records, receipts, dues | 25 February |
| | **Shreeji tries it with real papers; admissions for April run on it** | **from 1 March** |
| **027** | Student and parent portal, attendance, notices | 31 March |
| **028** | Full public page: news, events, gallery, numbers; visitors | 30 April |
| **029** | Exams, results, report cards, questions to the institute | 31 May |
| **030** | Coin foundation: programs and the coin book | 20 June |
| **031** | Ready for others: download and leaving, guide in Hindi and English, test with many institutes | July, before the first outside institute |

Later: schools (classes, sections, timetable, transfer certificate), colleges (semesters), coin cards, the game,
certificates, expenses. These slices **replace 011, 012 and 013**.

**Before the first outside institute (July):** backup power for the server, a second copy of the data in another place (you
arrange both), and the lawyer's look at the list below.

## 9. Points to know and to decide
**For the lawyer, before outside institutes join**
1. A short agreement between you and each institute: the institute is responsible for its students' data, we keep it for them.
2. A parent's agreement for children in the registration form: is our wording enough?
3. A paragraph about Vidya Setu in the Privacy notice and the Terms.

**Limits**
- The website can send **300 emails a day** for free. Vidya Setu therefore uses the website and Telegram for daily notices,
  and email only for the few important ones (a new registration, an answer to it).
- Free for institutes means the cost stays with you: mostly the server, power and your time for approvals and questions.

**My suggestions, please say if you want it differently**
| # | Suggestion |
|---|---|
| S1 | The head and the accountant sign in with a second step (a code from an app), as our own staff do. Optional for teachers and the front desk |
| S2 | An institute can work inside at once after your approval; only its public page waits for your check |
| S3 | The page `/institute` of Shreeji stays as it is. Its new Vidya Setu page links to it, and they can become one later |
| S4 | "We only manage academics" still includes fee **records** and receipts, because the institute needs to know who has paid |

## 10. For the builder
**Decisions (owner, 2026-12-11)**
| # | Decision |
|---|---|
| V1 | Institute management is a free service for many institutes; coaching first, then schools, then colleges. Shreeji Tutorials is an ordinary tenant and uses it for the April 2027 admissions |
| V2 | Same website, repo and accounts; its own name (**Vidya Setu**), section and code module. No second site |
| V3 | An institute joins only after the owner's approval |
| V4 | No money and no payment details anywhere: no gateway, no institute UPI or bank account, not even to accepted students |
| V5 | A registration alerts the institute, which decides about course and batch. Visitors never see batches |
| V6 | The owner and our staff see totals, never an institute's students or fees, unless its head opens them for support |
| V7 | Every student has a website account, connected by the registration or by a slip with a code; one parent account may hold several children |
| V8 | Only the owner creates coins. Institutes and members receive volumes and hand them out. Never sold or changed into money |
| V9 | An institute can download its records; they are deleted 90 days after it leaves |

**Shape**
- A new Django app `setu`, apart from `institute` (Shreeji's CMS pages). Other apps never import its models; it uses
  `accounts`, `telegram` and `core` through their public functions. That keeps a later move possible.
- Addresses: `/vidya-setu` (what it is, apply), `/institutes`, `/institutes/{slug}` (public), `/setu/{slug}/…` (work
  area, Next.js, replaces the planned `/staff`), `/me/institutes/{slug}` (portal, replaces `/portal`). `vidya-setu`,
  `institutes` and `setu` join `RESERVED_SLUGS`. The owner's screens (approvals, totals, coins) are in `/cms-admin/`.
- **Tenancy:** every row carries its `institute`. One scoped manager is the only way to query; composite foreign keys
  `(institute, id)` make a cross-institute reference impossible in PostgreSQL. Slice 024's research decides on row level
  security as a second wall (it must work with the app's one database role, Celery and migrations). Another institute's
  object answers 404, never 403. Private tables are in neither admin.
- **Roles** are rows (`StaffMember`: person, institute, roles), not Django groups, and never set `is_staff`. The
  seeded groups Front Desk, Accountant, Teacher and Student aren't used.
- **Files** (papers, photos of students): private storage, served through a checked view, never `/media/`.
- **Alerts:** `Notification` on the website; Telegram through the one bot (ADR-0018) for connected people; email by the
  300-a-day rule, with a daily ceiling per institute.
- **Money records** keep the rules of `docs/07`: paise as integers, versioned plans, payments append-only with
  reversals, oldest due first, receipt numbers per institute and financial year without gaps. Dropped from it: the
  institute's UPI QR on reminders and receipts.
- **Coin book:** append-only double entry (`CoinEntry` pairs), creation only by Super Admin, database triggers against
  update and delete, a nightly sum check.
- **PDF** (form, slip, receipt, report card) in Hindi and English needs a renderer that shapes Devanagari; chosen in 025.

**Main entities:** Institute · InstituteRequest · StaffMember · Follower (visitor) · Student · StudentAccess (account ↔
student, as self or parent) · JoinCode · Guardian · Document · Course · Subject · Batch · FormQuestion · Registration ·
Enrollment · FeePlan · Installment · Adjustment · Payment · Allocation · Receipt · ClassSession · Attendance · Exam ·
Result · Notice · Question · PublicPage · News · InstituteEvent · Photo · SupportAccess · Program · CoinEntry.

**Acceptance, across slices:** the other-institute test over every address finds nothing; registration to batch in one sitting
on a phone; attendance for 30 in under 30 s; the fee sums of `docs/07` as unit tests; no page of the service contains a
payment link; the existing sign-up is unchanged.

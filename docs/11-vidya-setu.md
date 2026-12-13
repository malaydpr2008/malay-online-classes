# 11 · Shreeji Tutorials: the institute service (formerly Vidya Setu)

> **Changed by the owner on 2026-12-13 (ADR-0020, `docs/12-prd.md`):** the service is no longer called Vidya Setu. It is
> part of **Shreeji Tutorials** and carries its name; the Shreeji Tutorials page `/institute` is the door to all of it, and
> its addresses move under `/institute/…` (slice 026c). Other institutes may still join under the brand. The code keeps the
> app name `setu`. Programs and coins (part 7) belong to Malay Online Classes as a whole. Below, read "Vidya Setu" as
> "the institute service of Shreeji Tutorials"; where this file and ADR-0020 disagree, ADR-0020 wins.

> **Approved by the owner on 2026-12-11** ("you may start now and upgrade our plan"). It replaces the institute part of
> `docs/07-institute.md` and slices 011–013. Parts 1 to 9 are written for the owner, part 10 for whoever builds it.

## 1. The idea
Vidya Setu ("bridge of learning") is a free service inside malayonlineclasses.in. It gives a coaching institute what a
professional institute has, in three parts, in this order of importance:

1. **Reach:** a public page, events, news, posters and promotion by us, so that more students find the institute.
2. **Organisation:** registrations, students, batches, notices, and talking with students and parents.
3. **Documents and attendance:** receipts, forms, identity cards and letters, for institutes that want them.

Our work with institutes turns mostly around their **programs and the coins** we give for them (part 7).

**Academics stay light, and we don't manage anybody's money.** An institute can type an amount and print a receipt; we
keep no accounts, no dues and no totals, and no payment goes through the website.

**Shreeji Tutorials is the first institute** and goes through the same steps as every other one. Coaching institutes come
first, then schools, then colleges.

## 2. Who can do what
| Person | Can |
|---|---|
| **Owner (you)** | Approve or pause institutes, approve public pages and programs, promote institutes and events, create coins, see totals only |
| **Head** of an institute | Everything in their institute: people and roles, courses, page, documents, download of all records |
| **Front desk** | Registrations, students, batches, joining slips, receipts and other documents |
| **Page manager** | Public page, news, events, gallery, posters |
| **Teacher** | Attendance and notices for their own batches |
| **Student** | Their own batch and times, attendance, documents and notices |
| **Parent** | The same for their children; one parent account can hold several children |
| **Visitor** | Anybody with a website account who joined the institute: its news, events and gallery. Never batches or students |

One person can have several roles, also in different institutes. Institute staff never enter our own staff area
(`/cms-admin/`), and our staff don't see an institute's students or documents.

## 3. How an institute joins
1. The head signs in, **connects Telegram (every institute must have it)**, opens **Vidya Setu →
   Open an institute** and gives the name, city, address, phone, what is taught, and one paper that shows the institute is
   real (a registration paper, or a photo of the signboard).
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
  E --> G[Student page opens]
```
1. A person with a website account joins an institute as a **visitor**.
2. They choose a course and fill in the registration form, for themselves or for their child.
3. The institute is **alerted at once**: on the website, on Telegram if connected, and by email.
   Registrations nobody opened for 2 days are shown again at the top.
4. The front desk checks it and calls if needed: `New → In contact → Accepted | Waiting list | Declined`.
5. Accepted: the front desk chooses the batch. The person is told, and their student page opens (course, batch, times; the rest in slice 029).

**The website shows no UPI, bank account or price to pay.** The person reads: "The institute will contact you about fees."

**At the counter:** the front desk fills in the form with the family and prints a **slip with a code (and QR)**. The student
or parent enters the code in their account, and the record is connected. The code works once and for 30 days. The
institute can already use the record before that.

**The form** is complete from the start: student, parents, address, school and class, course, earlier marks, photo, papers.
Each institute can hide parts and add its own questions. It can be printed **empty** or **filled in** as a PDF, with the
institute's name and logo.

## 5. What an institute gets
### Reach (the main part)
| Part | What it does |
|---|---|
| **Public page** | Own address, logo, courses, teachers, achievements, contact, "Register" button; numbers the institute chooses to show. No student's name or photo without recorded permission |
| **Find an institute** | Our list of institutes by city and subject, made to be found on Google |
| **Events** | Workshops, demo classes, competitions, exhibitions: date, seats, registration, entry pass with a QR, reminders, who came |
| **News and gallery** | Short news and photos; visitors who joined get a regular newsletter |
| **Posters** | From an event, course or admission notice, a ready picture with logo and QR: for WhatsApp, Instagram, Telegram and for printing |
| **Promotion by us** | You can show an institute or event on our home page and make a Telegram post of it with one press |
| **Reach report** | How many people visited, shared, registered, and from which poster or link. Counted without names |

### Organisation
| Part | What it does |
|---|---|
| **Today** | New registrations, classes and events today, attendance not marked yet |
| **Courses, subjects, batches** | The institute decides all of them: days, times, room, teacher, seats, waiting list |
| **Students** | Details, parents, papers, batch; search; list as a file for Excel |
| **Notices** | To a batch, a course or everybody: on the website, on Telegram, and as text to copy into WhatsApp |
| **Questions** | A student or parent writes to the institute, the office or teacher answers. The head can read every conversation: no hidden chats between adults and children |

### Documents and attendance (only if they want; built in slice 026)
| Part | What it does |
|---|---|
| **Receipt** | Enter name, for what, amount and how it was paid → numbered PDF with name, logo and amount in words. A wrong one is marked cancelled, its number stays. No fee plans, no dues, no totals |
| **Other documents** | Admission form, admission letter, identity card, "studies here" letter, attendance sheet. Certificates and marks come later with their own certification system (owner, 2026-12-12) |
| **Real or not** | Each document has a QR. Scanning it shows only: issued by this institute, kind, number, date, valid or cancelled |
| **Attendance** | On a phone: everybody present, tap who isn't. 30 students in under 30 seconds |

Not part of it: fee plans, reminders of unpaid fees, salaries and expenses, exam planning, ranks. Hindi and English
everywhere, made for phones first.

## 6. Privacy and safety
- **Sign-in codes:** to work in the institute, the head enters a code our Telegram bot sends (free), once a week on each
  device. SMS codes can be added later, see part 9.
- Each institute's records are locked apart from all others. An automatic test tries every page and address as a person of
  another institute, on every change; it must find nothing.
- **You see totals only** (how many students, batches, registrations). If an institute asks for help, its head can open its
  records to you for a few days; it is written down and closes by itself.
- Every look into a student's record by staff, and every change, is logged for the head.
- For a child, the form records the parent's agreement (the rule `docs/07` already has for institute students).
- An institute can download everything at any time. After leaving, its records are deleted after 90 days, and from the
  backups within a further 6 months.

## 7. Programs, coins and the game
**Rules you decided**
- Only you create coins. Institutes and other people can only **receive** a volume from you and hand it out.
- An institute registers a **program** with us; after your approval it gets its volume. You can also give coins for our own
  events and activities, or at will.
- Coins are handed out as one-time cards, printed or digital. A card works once and then is used up.
- Coins are never sold for money and never changed into money.

**First version, kept simple (slice 027)**
1. An institute registers a program or event. You approve it and decide how many coins it gets.
2. The institute makes cards from its volume: a sheet to print, or a picture to send.
3. Somebody scans a card with their phone. The website opens. Signed in: the coins are theirs at once. Not signed in:
   they sign in or sign up, and then get them. **Sign-up itself stays as it is.**
4. Members see their coins and where they came from in their account.

Behind it is the **coin book**: every coin created, given or used is one line that can't be changed or deleted, and the
totals must always match.

**Later: the game profile.** Members get game stats on the website. Attendance, results and programs of an institute raise
them, coins bring progress, and good work makes the profile strong. Then custom challenges, lobbies and tasks, as the
institutes need them and with our guidance, and events with rewards: mostly coins, sometimes items in the game. The mobile
game connects to this profile.

**To design well when we get there**
- Nobody may read a student's marks from their game stats. Stats show levels, never marks, and only what the student shows.
- Reward effort and improvement too, not only top marks, or the students who need it most give up.
- The name of the coin: "paisa" is real money, and receipts on the same website are in rupees, so I advise another one.

## 8. The steps
Dates are the latest I aim for, if there are no surprises. Each step is tested and goes live by itself.

| Slice | What you get | Latest |
|---|---|---|
| **024** | Vidya Setu opens: an institute applies, you approve, people and roles, the locked-apart records, codes by Telegram | 10 January 2027 |
| **025** | Public page, courses, batches, registration with alerts, students, joining slips, parent accounts | 10 February |
| **026** | Documents: forms, receipts, identity cards, letters; attendance | 25 February |
| | **Shreeji tries it with real papers; admissions for April run on it** | **from 1 March** |
| **027** | Programs, the coin book, coin cards: scan, sign up, get the coins | 31 March |
| **028** | Events with seats, registration, passes and reminders; news, gallery, visitors, newsletter | 25 April |
| **029** | Promotion: posters, "Find an institute", home page and Telegram promotion, reach report | 20 May |
| **030** | Student and parent page in full, notices, questions | 10 June |
| **031** | Ready for others: download and leaving, guide in Hindi and English, test with many institutes | July, before the first outside institute |
| **032 and on** | Game profile, challenges, lobbies, tasks, the connection to the mobile game | planned with you after July |

Until 031 only people of our own staff can open an institute, so Shreeji is alone in it. A switch opens it to everybody.

Later: schools (classes, sections, timetable, transfer certificate), colleges (semesters), certificates. These slices **replace 011, 012 and 013**.

**Before the first outside institute (July):** backup power for the server, a second copy of the data in another place (you
arrange both), and the lawyer's look at the list below.

## 9. Points to know and to decide
**For the lawyer, before outside institutes join**
1. A short agreement between you and each institute: the institute is responsible for its students' data, we keep it for them.
2. A parent's agreement for children in the registration form: is our wording enough?
3. A paragraph about Vidya Setu in the Privacy notice and the Terms.
4. Coins for children, used in a game that also sells items for money: what must we tell parents?

**Limits**
- The website can send **300 emails a day** for free. Vidya Setu therefore uses the website and Telegram for daily notices,
  and email only for the few important ones (a new registration, an answer to it).
- Free for institutes means the cost stays with you: mostly the server, power and your time for approvals and questions.

**SMS codes (asked by the owner, checked on 2026-12-11)**
- Sending SMS in India needs a registration with a telecom operator (DLT, a rule of the regulator TRAI): business papers such
  as PAN, and at some operators about ₹5,900. Each message text is approved beforehand.
- One provider (MSG91) asks ₹0.25 per code at 5,000 codes (₹1,250 plus 18% GST).
- **Decided:** codes by Telegram, and Telegram is mandatory for every institute. SMS can be added when other institutes
  join, once you have the registration.

**Agreed:** an institute works inside at once after your approval; only its public page waits for your check.
**Suggestion:** the page `/institute` of Shreeji stays as it is, and its Vidya Setu page links to it.

## 10. For the builder
**Decisions (owner, 2026-12-11)**
| # | Decision |
|---|---|
| V1 | Institute management is a free service for many institutes; coaching first, then schools, then colleges. Shreeji Tutorials is an ordinary tenant and uses it for the April 2027 admissions |
| V2 | Same website, repo and accounts; its own name (**Vidya Setu**), section and code module. No second site |
| V3 | An institute joins only after the owner's approval |
| V4 | No money and no payment details anywhere: no gateway, no institute UPI or bank account, not even to accepted students. We keep no fee accounts: a receipt is a document the institute fills in |
| V5 | A registration alerts the institute, which decides about course and batch. Visitors never see batches |
| V6 | The owner and our staff see totals, never an institute's students or documents, unless its head opens them for support |
| V7 | Every student has a website account, connected by the registration or by a slip with a code; one parent account may hold several children |
| V8 | Only the owner creates coins. Institutes and members receive volumes and hand them out. Never sold or changed into money |
| V9 | An institute can download its records; they are deleted 90 days after it leaves |
| V10 | Reach, events and organisation first; academics stay light (attendance and documents) |
| V11 | After approval an institute works inside at once; its public page waits for the owner's check |
| V12 | Telegram is mandatory for institutes: the head must have it connected; sign-in codes come through it |
| V13 | The work turns around programs and coins. First version: scan a card → website → sign in or up → coins. Game profile, challenges, lobbies, tasks and the mobile game follow later |
| V15 | **(2026-12-13, replaces V2's name and section)** The service is part of Shreeji Tutorials and carries its name; `/institute` is its door and its addresses live under `/institute/…`; old addresses redirect. Code names (`setu`) stay. ADR-0020 |
| V16 | **(2026-12-13)** Other institutes may still join, under the Shreeji Tutorials brand (V1 holds; how they are named is open, `docs/12-prd.md` Q1) |
| V17 | **(2026-12-13)** Programs, the coin book and coin cards belong to Malay Online Classes as a whole; institutes and our own events hand cards out |
| V18 | **(2026-12-13)** Shreeji Tutorials is the brand and a centre; other institutes are child institutes. `/institute/gallery` is the brand gallery with a sub-gallery per child; children design their pages from our blocks, after the owner's check. ADR-0021 |
| V14 | Certificates get their own certification system later, for website courses and institutes alike (owner, 2026-12-12). Slice 026 makes none; its numbering and QR check are built for that system to reuse |

**Shape**
- A new Django app `setu`, apart from `institute` (Shreeji's CMS pages). Other apps never import its models; it uses
  `accounts`, `telegram` and `core` through their public functions. That keeps a later move possible.
- Addresses (slice 026c, ADR-0020): `/institute/for-institutes` (what it is, apply), `/institute/{slug}` (public; the
  brand's own centre is `/institute` itself), `/institute/work/{slug}/…` (work area, Next.js, replaces the planned
  `/staff`), `/institute/register` (the centre's form), `/me/institutes/{slug}` (portal, replaces `/portal`). The old
  `/setu…`, `/vidya-setu` and `/institutes/…` answer one 308 and stay in `RESERVED_SLUGS`. `setu/addresses.py` (API) and
  `lib/setu-paths.ts` (web) are the only writers of these addresses. The owner's screens (approvals, totals, coins,
  the brand's own centre) are in `/cms-admin/`.
- **Tenancy:** every row carries its `institute`. One scoped manager is the only way to query; composite foreign keys
  `(institute, id)` make a cross-institute reference impossible in PostgreSQL. No row level security (specs/024-vidya-setu/research.md R1);
  looked at again in 031. Another institute's
  object answers 404, never 403. Private tables are in neither admin.
- **Roles** are rows (`Person`: account, institute, roles), not Django groups, and never set `is_staff`. The
  seeded groups Front Desk, Accountant, Teacher and Student aren't used.
- **Files** (papers, photos of students): private storage, served through a checked view, never `/media/`.
- **Alerts:** `Notification` on the website; Telegram through the one bot (ADR-0018) for connected people; email by the
  300-a-day rule, with a daily ceiling per institute.
- **Receipts** are rows of `IssuedDocument` with the typed values frozen: amount in paise, number per institute and financial
  year without gaps, cancel with a reason, never edit or delete. No sums over them on any screen or API. The fee model of
  `docs/07` (plans, installments, allocations, dues) isn't built.
- **Second step:** a code by Telegram is a new authenticator beside TOTP, for institute heads only; our staff policy
  (ADR-0006) stays TOTP. One interface for sending codes, so an SMS provider can be added.
- **Events** are new models of `setu`; the Telegram events of slice 022 stay for our own groups. Reuse `sharing`'s drawing
  for posters and `telegram.auto` for the owner's one-press promotion.
- **Reach counts** are daily totals per page and link, no person, IP or cookie stored.
- **Coin book:** append-only double entry (`CoinEntry` pairs), creation only by Super Admin, database triggers against
  update and delete, a nightly sum check.
- **PDF** (form, slip, receipt, card, letter) in Hindi and English needs a renderer that shapes Devanagari; chosen in 025.

**Main entities:** Institute (applied · approved · declined · paused) · Person (roles) · Invite · Follower (visitor) · Student · StudentAccess (account ↔
student, as self or parent) · JoinCode · Guardian · StudentPaper · Course · Subject · Batch · FormQuestion · Registration ·
Enrollment · IssuedDocument · ClassSession · Attendance · PublicPage · News · InstituteEvent · EventPass · Photo · Poster ·
ReachCount · Notice · Question · SupportAccess · Program · CoinCard · CoinEntry.

**Acceptance, across slices:** the other-institute test over every address finds nothing; registration to batch in one sitting
on a phone; attendance for 30 in under 30 s; receipt numbers without gaps under parallel use; no page of the service contains a
payment link; the existing sign-up is unchanged.

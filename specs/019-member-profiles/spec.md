# Feature Specification: Member profiles (Slice 019)

**Feature Branch**: `019-member-profiles`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Slice 019 · Member profiles. Sign-up unchanged (D7); welcome card → `/me/welcome`
(phone only, Save or Later); profile questions, all optional (D6), as a 'More about you' section on the existing
`/me`, bio; data export and deletion include them; Reports → Learners gains profile filters, the profile on its
member page, CSV export (audited). Acceptance: sign-up plus phone in about 1 minute, the existing sign-up tests pass
unchanged; no public page asks for sign-in, phone or details first (E2E); filters on every field; no account can
reach another member's phone or email (tests); the home JS budget unchanged. Constraints: see constitution I–IX."
(see `docs/08-slice-roadmap.md` § 019, `docs/10-profile-and-telegram.md` §2–§4, §7, §8, §11)

**Owner decisions already made (2026-12-08/09):**
- D2: we register people and give them a profile, to reach them later on Telegram (slices 020–023).
- D3: no minimum age and no guardian consent for these profiles.
- D6: nothing is forced to see articles, courses or anything else; every profile question is basic, easy and
  optional.
- D7: the existing sign-up (form, email code, Google/Facebook) is not disturbed. The name is already collected
  there; only the phone is asked, once a person has signed up.

## Clarifications

### Session 2026-12-09

- Q: Do accounts created before this slice that have no phone also get the welcome card? → A: Yes, the same card
  with Later, the next time they visit (US1 scenario 8, FR-008).
- Q: After a member presses Later, is the phone ever asked again? → A: Never; only the quiet reminder on `/me`
  stays (FR-006).

## User Scenarios & Testing *(mandatory)*

Actors: **Visitor** (not signed in), **Member** (any signed-in account; called Learner in the workspace),
**Admin** (Super Admin or Admin; the Owner works as one). Other staff roles see nothing new.

The principle throughout: ask, never force. Every page that is open today stays open, to everyone, whatever their
profile holds. The sign-up and sign-in screens and what happens when they finish do not change.

### User Story 1 - A new member adds their phone in one step (Priority: P1)

Priya signs up the way she would today, from the article she was reading. As today, she lands back on that article.
A small card now appears at the bottom of the screen: "Welcome! Add your phone number" with **Add** and **Later**.
**Add** opens a page with one field, her phone number (India +91 already chosen, any country possible), and
**Save** / **Later**. She types ten digits, saves, and goes back to her article. The card never shows again. If she
had pressed **Later**, the card would leave her alone and her profile page would keep a quiet reminder.

**Why this priority**: the phone is the one thing the owner asked to collect, and it is what connects a member to
Telegram later. Everything else in this slice is optional.

**Independent Test**: sign up a new account by email (with the existing E2E steps, unchanged), land on the page
you came from, see the card, add a phone and see it saved on `/me`; repeat with "Later" and see the card gone from
other pages and the reminder on `/me`; sign up with a phone already saved (an older account) and see no card.

**Acceptance Scenarios**:

1. **Given** a signed-in member without a phone who has not chosen Later, **When** any page loads, **Then** the
   welcome card shows at the bottom of the screen without moving the page's content, and the page's content is
   shown in full underneath it.
2. **Given** the card, **When** the member chooses **Add**, **Then** a page with only the phone field opens; saving
   a valid number stores it and returns them to the page they came from; the card does not show again.
3. **Given** the phone page, **When** the member enters a number that is not a valid phone number, **Then** they see
   a clear message in their language and nothing is stored.
4. **Given** the card or the phone page, **When** the member chooses **Later**, **Then** the card stops showing on
   every page and device for that account, for good (it is never asked again), and `/me` shows a quiet "Add your phone number" reminder next to the
   phone field.
5. **Given** a member who has a phone, **When** any page loads, **Then** no card shows.
6. **Given** a visitor (not signed in), **When** any page loads, **Then** nothing about phones or profiles shows,
   and the page is exactly as today.
7. **Given** the sign-up by email, Google or Facebook, **When** it finishes, **Then** the person lands where they
   land today; the existing sign-up tests pass without any change.
8. **Given** an account created before this slice that has no phone, **When** it next visits any page signed in,
   **Then** it gets the same welcome card, with the same Add and Later.

---

### User Story 2 - A member tells us a little more about themselves (Priority: P2)

On `/me`, below the existing photo, name, email, phone and language, Priya finds **More about you**: city, state,
"I am a" (Student, Parent, Teacher, Working professional, Other), her class or exam (shown when she picks Student),
school or college, subjects she likes, what she wants to learn, how she heard about us, and a short bio. Each is a
tap or a few words, none is required, and she can save any part of it, any time. A note above the empty questions
says "Add more about you"; she can dismiss it.

**Why this priority**: staff need to know who joined (students of which class, from where) to send the right
groups and events later; but it is optional by the owner's decision, so it follows the phone.

**Independent Test**: as a member, open `/me`, answer three questions and the bio, save, reload and see them; clear
one and save; answer nothing at all and still reach every page of the site; switch to Hindi and see every question
and choice in Hindi.

**Acceptance Scenarios**:

1. **Given** a member on `/me`, **When** they answer any subset of the questions and save, **Then** those answers are
   stored and shown again; unanswered questions stay empty; nothing is ever required.
2. **Given** "I am a" is not Student, **When** the section shows, **Then** the class or exam question is hidden, and
   any earlier answer to it is kept but not shown or used.
3. **Given** a bio longer than 160 characters, **When** the member saves, **Then** they are told the limit and
   nothing is lost from what they typed.
4. **Given** the member dismisses the "Add more about you" note, **When** they return, **Then** the note stays
   hidden; the questions are still there.
5. **Given** the Hindi site, **When** the section shows, **Then** every question, choice, hint and message is in
   Hindi; answers typed by the member are kept as typed.
6. **Given** a member with an empty profile, **When** they use the site (courses, lessons, articles, Answers,
   comments, likes, questions, donations), **Then** nothing asks them to fill the profile first.

---

### User Story 3 - Admins see who joined and can filter and export (Priority: P2)

The Owner opens Reports → Learners in the workspace. Beside the search and role filter that exist today, they can
filter by phone given or not, and by any profile question: state, "I am a", class or exam, subjects, how they heard
about us, and any answer given or not given. Opening a Learner shows the phone and the answers on the existing
Learner page, still with no progress. **Download CSV** gives the filtered list with the same columns.

**Why this priority**: this is how the owner uses the data now (who joined, from where, which class) and how
broadcasts will pick people later (slice 022).

**Independent Test**: seed accounts with varied answers; as an Admin filter "Student, Class 10, Rajasthan" and get
exactly the matching accounts; download the CSV and find the same rows; see the look-up and the download in the
audit list; as a Reviewer the report is still refused.

**Acceptance Scenarios**:

1. **Given** an Admin on Reports → Learners, **When** they combine filters (role, phone given, any profile question),
   **Then** only accounts matching all of them are listed, and the count is shown.
2. **Given** a filtered list, **When** the Admin downloads the CSV, **Then** it holds exactly the listed accounts with
   name, email, phone, joined date, last active date, roles and one column per profile question, and the download is
   recorded in the audit list.
3. **Given** an Admin opens one Learner, **When** the page shows, **Then** it lists the phone, the bio and the answers
   alongside today's account facts, still with no lesson or course progress, and the look-up is recorded as today.
4. **Given** any staff member without the Learners permission (Editor, Reviewer, Writer), **When** they try the report,
   a Learner page or the CSV, **Then** they are refused, as today.

---

### User Story 4 - Admins keep the questions up to date (Priority: P3)

The Owner wants to add "Which board? (CBSE, RBSE, other)". In the workspace's Settings they add a question with its
English and Hindi wording and choices, place it in the list, and members see it on `/me` at once. A question no
longer wanted is archived: members stop seeing it, past answers stay in exports and on the Learner page.

**Why this priority**: the owner said the list may change later; without this every change needs a developer. It
is P3 because the starting list ships with the slice.

**Independent Test**: as an Admin add a choice question with en/hi wording, see it on `/me` in both languages,
answer it as a member, filter by it in Reports → Learners; archive it and see it gone from `/me` but present in the
member's export.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they add, reword, reorder or archive a question or a choice, **Then** `/me` follows
   at once, in both languages, and the change is audit-logged.
2. **Given** a choice is renamed, **When** members' earlier answers show, **Then** they show the new wording (answers
   are kept by the choice, not by its words).
3. **Given** a staff member who is not an Admin, **When** they look for the questions, **Then** they can't see or
   change them.

---

### User Story 5 - Members' data stays theirs (Priority: P1)

A member's phone, email and answers are seen only by that member and by staff with the Learners permission. The
data export includes everything this slice adds; deleting the account deletes it.

**Why this priority**: phone numbers of many young people are sensitive (DPDP Act 2023); a leak would be the worst
outcome of this slice.

**Independent Test**: as member A, try to read member B's phone, email or answers through every endpoint and page
(including comment names, Q&A and the session answer) and get nothing; request an export and find the phone, bio,
answers and the Later choice; delete the account and find no answers left after the grace period.

**Acceptance Scenarios**:

1. **Given** any account, **When** it reads any public or member endpoint, **Then** no other account's phone, email,
   bio or answers are in the response (tests over every endpoint).
2. **Given** a member requests their data export, **When** it is ready, **Then** it includes the phone, the bio, every
   answer with its question, and the welcome choices (Later, note dismissed).
3. **Given** a member's account deletion completes, **When** the grace period has passed, **Then** their answers and
   bio are gone with the account.

---

### Edge Cases

- A family shares one phone: several accounts may hold the same number; nothing refuses a duplicate.
- A number entered with spaces, dashes or a leading 0 (e.g. `098765 43210`): it is understood and stored in
  international form (`+919876543210`); a number that can't be a phone is refused with a message.
- The member changes their phone later on `/me`: it is stored as today; the card stays gone.
- The member removes their phone on `/me`: they are an account without a phone again, so the card shows again
  unless they had chosen Later; Later still ends it for good.
- A page is served from the cache to everyone: the card is added in the browser for the signed-in member only; the
  cached page never holds anyone's data.
- The phone page is opened by a visitor (not signed in): they are sent to sign in, as for every `/me` page.
- The phone page is opened by a member who already has a phone: it shows the number with **Save** to change it.
- An archived question had answers: they stay in the export and on the Learner page, marked "archived".
- A question's Hindi wording is missing: the English wording shows (two-way fallback, as for content).
- A screen reader user: the card is announced politely, can be reached and dismissed by keyboard, and never traps
  focus.

## Requirements *(mandatory)*

### Functional Requirements

**Sign-up and the phone (US1)**

- **FR-001**: The existing sign-up, email verification, sign-in, Google and Facebook flows, and where each sends the
  person when it finishes, MUST NOT change; their existing automated tests MUST pass unmodified.
- **FR-002**: No public page, course, lesson, article, Answer or other content MUST require sign-in, a phone or any
  profile answer that it does not require today.
- **FR-003**: A signed-in member who has no phone and has not chosen Later MUST see the welcome card on every page
  except the sign-in/sign-up pages and the phone page itself. The card MUST NOT move page content (no layout shift),
  MUST be dismissible with Later, and MUST offer Add.
- **FR-004**: The phone page MUST hold one field (phone, India +91 preselected, any country allowed), Save and Later,
  and after Save or Later MUST return the member to the page they came from (or `/me` if none, same-site only).
- **FR-005**: Phones MUST be validated and stored in international (E.164) form; common Indian ways of writing a number
  (spaces, dashes, leading 0, without +91) MUST be accepted.
- **FR-006**: The Later choice and its time MUST be stored on the account (so it holds on every device). After Later,
  the card MUST NOT show again; `/me` MUST show a quiet reminder while the phone is empty.
- **FR-007**: The phone MUST stay optional in the account's data; nothing elsewhere may start to require it.
- **FR-008**: Accounts created before this slice without a phone MUST get the same card (US1 scenario 8).

**More about you (US2)**

- **FR-009**: `/me` MUST keep everything it has today and MUST gain "Member since" (the join date) and a "More about you" section with the active
  questions in their order, and a bio (at most 160 characters).
- **FR-010**: Every question MUST be optional. Saving MUST store only what was given; clearing an answer MUST remove
  it.
- **FR-011**: A question MAY be shown only when another answer has a given value (starting use: class or exam only for
  Students). Hidden answers MUST be kept but neither shown nor used in filters.
- **FR-012**: The starting questions MUST be: City/town (text), State (choice: India's states and union territories,
  and "Outside India"), I am a (choice: Student, Parent, Teacher, Working professional, Other), Class/course/exam
  (choice, Students only: Class 1–12, Undergraduate, Postgraduate, Competitive exam, Other), School/college/institute
  (text), Subjects of interest (several choices: the site's Subjects), What I want to learn (short text), How did you
  hear about us (choice: Friend or family, YouTube, WhatsApp, Facebook/Instagram, Google search, Shreeji Tutorials,
  Other).
- **FR-013**: Every question, choice, hint and message MUST exist in English and Hindi; a missing Hindi wording MUST
  fall back to English.
- **FR-014**: The "Add more about you" note MUST be dismissible and stay dismissed for that account.

**Workspace (US3, US4)**

- **FR-015**: Reports → Learners MUST keep today's search, role filter, permission and audit, and MUST add filters for
  phone given/not given and for every active question (choice questions by choice; text questions given/not given
  and by contained text), combinable, with the matching count.
- **FR-016**: The Learner page MUST show the phone, bio and answers (archived questions marked), and MUST still show
  no lesson or course progress.
- **FR-017**: Reports → Learners MUST offer a CSV download of the filtered list (name, email, phone, joined, last
  active, roles, one column per question including archived ones), for the same people who may open the report;
  each download MUST be audited as a report export.
- **FR-018**: Admins (and only Admins) MUST be able to add, reword (en/hi), reorder, archive and restore questions and
  their choices in the workspace; every change MUST be audit-logged. Answers MUST be stored against stable question
  and choice keys so rewording never changes them.

**Privacy (US5)**

- **FR-019**: No response or page MUST expose an account's phone, email, bio or answers to anyone but that account and
  staff with the Learners permission. The public name rules (short names on comments and Q&A) MUST NOT change.
- **FR-020**: The data export MUST include the phone (already there), the bio, every answer with its question's
  wording, and the welcome choices; its format version MUST go up by one.
- **FR-021**: Deleting an account MUST delete its answers and bio with it, after the existing grace period.
- **FR-022**: The welcome card's markup MUST hold no personal data; whether to show it MUST come from the member's own
  session answer, so cached public pages stay the same for everyone.

**Quality**

- **FR-023**: The home page JS budget, LCP and CLS MUST stay within today's limits; public pages MUST stay ISR.
- **FR-024**: Every new endpoint MUST be in the OpenAPI schema, used through the generated client, and listed in the
  public-read guard as not content.

### Key Entities

- **Account** (exists): gains a bio, the time the member chose Later on the phone, and the time they dismissed the
  "Add more about you" note. Name, email, phone, photo and language are unchanged.
- **Profile question**: a stable key, English and Hindi wording and hint, kind (short text, one choice, several
  choices), order, an optional "shown only when" rule on another question's choice, archived or active.
- **Profile choice**: belongs to a question; a stable key, English and Hindi wording, order, archived or active. The
  Subjects question takes its choices from the site's Subjects.
- **Profile answer**: one account's answer to one question (text, one choice or several), with when it was last
  changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new member goes from the end of sign-up to a saved phone in **under 1 minute** (measured in E2E as
  under 30 seconds of steps).
- **SC-002**: **0** public pages ask a visitor or a member with an empty profile to sign in, add a phone or answer a
  question before showing content (E2E over the main page types, both languages).
- **SC-003**: **100%** of the existing sign-up, sign-in and social sign-in tests pass without any change.
- **SC-004**: **0** responses expose another account's phone, email, bio or answers (tests over every endpoint).
- **SC-005**: An Admin finds "Students of Class 10 in Rajasthan who gave a phone" and downloads them in **under
  1 minute**; the report answers in under 1 second with 10,000 accounts.
- **SC-006**: Home JS, LCP and CLS stay within the CI budgets (home JS ≤ 150 KB, LCP ≤ 2.0 s, CLS ≤ 0.1).
- **SC-007**: Every new screen, question and message reads correctly in English and Hindi, and passes the WCAG 2.2 AA
  checks used on every route.

## Assumptions

- Phones are not verified in this slice; slice 020 verifies them for free when a member shares their number from
  Telegram. No SMS is sent.
- Several accounts may share a phone (families); the phone is not a sign-in method.
- The starting choices for class/exam and "how did you hear" (FR-012) are reasonable defaults the owner can change in
  the workspace (US4) without a release.
- Who may see member data is unchanged: Super Admin and Admin, through `workspace.view_learners` (owner's rule:
  new screens start with Admins).
- The Learners report keeps its name in the workspace ("Learners"); members and Learners are the same accounts.
- The Telegram card, badges and public profile pages are out of this slice (020, later, O4).

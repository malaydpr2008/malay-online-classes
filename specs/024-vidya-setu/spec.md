# Feature Specification: Vidya Setu opens (Slice 024)

**Feature Branch**: `024-vidya-setu`

**Created**: 2026-12-11

**Status**: Approved (owner, 2026-12-11: "you may start now and upgrade our plan")

**Input**: "Vidya Setu opens: an institute applies, the owner approves, people and roles, separate records, codes by
Telegram" (`docs/08-slice-roadmap.md` § 024, `docs/11-vidya-setu.md`)

**Owner decisions already made** (`docs/11-vidya-setu.md` part 10): V1–V13. The ones this slice carries: V2 same website
and accounts; V3 only after the owner's approval; V4 no payment details anywhere; V6 totals only; V11 an institute works
inside at once after approval; V12 Telegram is mandatory for institutes, codes come through it. Still valid: D4 website
only, D7 the existing sign-up is not changed.

## Clarifications

### Session 2026-12-11

- Q: Sign-in codes by SMS or Telegram? → A: Telegram, and Telegram is mandatory for institutes (FR-004, FR-013).
- Q: "Page manager" instead of "accountant"? → A: Yes (FR-008).
- Decided while writing, to change if the owner objects:
  - Telegram is mandatory for the **head**. Other staff may work without it.
  - Until slice 031 only our own staff can apply. A switch opens it to every member (FR-002).
  - People are invited with a link that the head sends in WhatsApp or Telegram, not by typing their email (FR-009).

## User Scenarios & Testing *(mandatory)*

Actors: **Owner** (Super Admin), **Applicant**, **Head**, **Front desk**, **Page manager**, **Teacher** (people of an
institute), **Member** (signed in, in no institute).

### User Story 1 - An institute applies and the owner decides (Priority: P1)

Ravi runs a coaching institute. Signed in on the website he opens **Vidya Setu** in his account and presses **Open an
institute**. The page first asks him to connect Telegram. Then he fills in the name, city, address, phone, what is taught,
adds a photo of the signboard, and sends it. The owner gets an alert on Telegram, by email and on the dashboard, opens
**Vidya Setu** in the menu, reads the application, looks at the paper, calls Ravi and presses **Approve**. Ravi is told at
once.

**Why this priority**: without an approved institute there is nothing else.

**Independent Test**: apply as a member, approve from the owner's menu, and see the institute open for the applicant.

**Acceptance Scenarios**:

1. **Given** a member who may apply and has no Telegram connected, **When** they open the application, **Then** they are
   asked to connect it first and can't send the form.
2. **Given** Telegram is connected, **When** they send the form with a paper, **Then** the application waits, the page says
   so, and the owner is alerted.
3. **Given** a waiting application, **When** the owner approves it, **Then** the applicant is its head, is told on Telegram
   and by email, and can work inside at once.
4. **Given** a waiting application, **When** the owner declines it, **Then** a reason is required, the applicant reads it,
   can correct the application and send it again.
5. **Given** somebody who isn't the owner, **When** they look for applications, **Then** they find neither menu nor page.
6. **Given** the switch is off, **When** a member who isn't our staff opens Vidya Setu, **Then** it says that applications
   open later, and no form shows.

---

### User Story 2 - The head builds the team (Priority: P1)

Ravi opens his institute, presses **Invite a person**, writes "Meena", ticks **Front desk** and gets a link. He sends it
to her on WhatsApp. Meena opens it, signs in (or signs up as usual), reads "Ravi Coaching invites you: Front desk", and
presses **Accept**. Ravi sees her in the list, can change her roles and remove her.

**Independent Test**: invite, accept with another account, change the roles, remove.

**Acceptance Scenarios**:

1. **Given** a head, **When** they make an invitation, **Then** they get a link that works once and for 7 days, with a
   button to copy it and one to send it on WhatsApp.
2. **Given** that link, **When** a signed-in person accepts, **Then** they have the roles, the heads are told on Telegram
   who accepted, and the link no longer works.
3. **Given** a person with two roles, **When** the head changes or removes them, **Then** it counts from their next click.
4. **Given** an institute with one head, **When** anybody tries to remove that head or take the role away, **Then** it is
   refused: an institute always has a head.
5. **Given** somebody without the role Head, **When** they open the institute, **Then** they can't invite, change or
   remove people, and the buttons don't show.
6. **Given** anybody in an institute who isn't its last head, **When** they press Leave, **Then** they are out.

---

### User Story 3 - The head's second step (Priority: P1)

When Ravi opens his institute on a device for the first time, he presses **Send me a code**. Our bot sends six digits. He
types them and is in, for a week on this device.

**Why this priority**: a stolen password must not open the records of hundreds of children.

**Acceptance Scenarios**:

1. **Given** a head without a code on this device this week, **When** they open their institute, **Then** they see only
   its name and the code step, and every address of the institute refuses.
2. **Given** a code, **When** it is typed within 10 minutes, **Then** they are in for 7 days on this device; after five
   wrong tries the code is dead.
3. **Given** a head who disconnected Telegram or blocked the bot, **Then** they are asked to connect it again first.
4. **Given** updates are turned off with /stop, **When** the head asks for a code, **Then** it comes all the same: they
   asked for it.
5. **Given** a head who signed in with our staff's two-step verification, **Then** no code is asked.

---

### User Story 4 - The owner keeps the overview (Priority: P2)

Under Vidya Setu the owner sees every institute with its state and number of people, can pause one and open it again, and
can make a link for a new head if the old one lost their account.

**Acceptance Scenarios**:

1. **Given** an institute, **When** the owner pauses it with a reason, **Then** its people still read everything, can
   change nothing, and read why.
2. **Given** a paused institute, **When** the owner resumes it, **Then** they can work again.
3. **Given** an institute without a reachable head, **When** the owner makes a head's link, **Then** whoever accepts it is
   a head, and it stands in the institute's record.
4. **Given** the owner's pages, **Then** they show the applicant's data and totals, never a list of the institute's people.

### Edge Cases
- Two heads remove each other at the same moment: one of them stays.
- The same link is accepted by two people at the same moment: one is in, the other reads that it was used.
- A person is invited again: the new roles are added to those they have.
- A head deletes their website account: their place goes with it. Without another head the institute shows up in
  "Needs your attention" for the owner.
- Two institutes with the same name: the second address gets a number (`ravi-coaching-2`).
- A name in Hindi gets an address in English letters.

## Requirements *(mandatory)*

### Functional Requirements

**Applying**
- **FR-001**: A signed-in member finds Vidya Setu in their account when they may apply or belong to an institute.
- **FR-002**: Only our staff may apply until the owner turns on "Open to every member".
- **FR-003**: The application has: kind (coaching, school, college), name, city, address, phone, what is taught, one paper
  (photo or PDF, at most 5 MB). Photos are stored without their hidden data (place, camera).
- **FR-004**: Applying needs a connected Telegram. A person has at most one waiting application.
- **FR-005**: The owner is alerted of every application on Telegram, by email and on the dashboard, and decides: approve, or
  decline with a reason. The applicant is told on Telegram and by email, in their language.
- **FR-006**: A declined or waiting application can be corrected and sent again.
- **FR-007**: The paper is seen by the owner only. It is deleted 90 days after the decision; a declined application
  completely, 90 days after it was declined.

**People and roles**
- **FR-008**: Roles: Head, Front desk, Page manager, Teacher. A person can have several, in several institutes. They are
  no roles of our website and never open `/cms-admin/` or `/admin/`.
- **FR-009**: Heads invite with a one-time link, valid 7 days, for chosen roles; they see open invitations and can take one
  back.
- **FR-010**: Heads change roles and remove people; anybody can leave; an institute always keeps a head.
- **FR-011**: Heads can correct the address, city, phone and what is taught. The name is changed by the owner only.
- **FR-012**: Who did what is recorded for the heads: applied, decided, invited, joined, roles, removed, details, paused.
  Records can't be changed.

**Safety**
- **FR-013**: A head works only with Telegram connected and a code typed on this device in the last 7 days, or our
  staff's two-step verification in this session.
- **FR-014**: Nobody outside an institute can tell from any answer whether it exists: another institute's address answers
  like one that doesn't exist.
- **FR-015**: While an institute isn't approved, or is paused, nothing inside it can be changed.
- **FR-016**: The owner sees applications, states and totals, not the people of an institute.
- **FR-017**: A member's data export has their applications, institutes and roles. Deleting the account removes them from
  every institute; the record keeps "a former person".

**Pages**
- **FR-018**: `/vidya-setu` says in Hindi and English what the service is and how to join. Until slice 031 it isn't linked
  in the public menus and not offered to search engines.
- **FR-019**: Everything works in both languages, on a phone and with the keyboard.
- **FR-020**: No page of the service has a payment detail or payment link.

### Key Entities
Institute, its paper, Person (with roles), Invite, code of the second step, Record (what happened), the owner's switch.

## Success Criteria *(mandatory)*
- **SC-001**: From "Open an institute" to a sent application in under 3 minutes on a phone (Telegram already connected).
- **SC-002**: From invitation to the new person inside in under 2 minutes with an existing account.
- **SC-003**: An automatic test that tries every address of the service as a person of another institute, as a visitor and
  without the needed role finds none that answers.
- **SC-004**: The existing sign-up, sign-in and account tests pass unchanged.
- **SC-005**: The home page's script budget is unchanged.

## Out of scope
Public page, courses, batches, students, registration (025); documents, attendance (026); programs and coins (027); the
list "Find an institute" (029); leaving and downloading everything (031). **Opening records to the owner for support**
comes with the first student records (025): until then there is nothing to open.

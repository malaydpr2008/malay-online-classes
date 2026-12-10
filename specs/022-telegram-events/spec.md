# Feature Specification: Telegram workspace II: events, messages to members, saved texts (Slice 022)

**Feature Branch**: `022-telegram-events`

**Created**: 2026-12-11

**Status**: Draft, waiting for the owner's approval

**Input**: "022 · Telegram workspace II. Events with announcement, reminders and RSVP buttons; broadcasts with a live
count, schedule, progress, failures and the weekly soft-limit warning (O8); templates. Acceptance: 5,000 fake linked
members in < 5 min within limits (fake Bot API); RSVP counts match taps." (`docs/08-slice-roadmap.md`,
`docs/10-profile-and-telegram.md` §5–§8, ADR-0018)

**Owner decisions already made:** D4 website only. D6 nothing is forced. D10 Telegram stays staff-only until an Admin
opens it after the lawyer's check (after 2026-12-25). From slice 021's try (2026-12-10): **every step is reachable from
the menu with buttons; no address to know, and every button says what it does.**

## Clarifications

### Session 2026-12-11

- Q: Whose answer to an event counts? → **For the owner** (recommended: everybody's tap counts, names only of registered
  members; FR-008).
- Q: May members who said Going or Maybe get a reminder of their own? → **For the owner** (recommended: yes; FR-011).

Defaults taken, for the owner to correct:

- Q: How many messages to members a week before the page warns (O8)? → A: 3. It is a warning, never a block (FR-018).
- Q: One text or two languages? → A: An event is written once, in the language staff choose; its fixed words follow. A
  message to members may have a Hindi version, which members who chose Hindi get (FR-015).
- Q: Are events shown on the website too? → A: Not in this slice; they live on Telegram.

## User Scenarios & Testing *(mandatory)*

Actors: **Admin** (Super Admin or Admin), **Member** (registered, Telegram connected), **Visitor** (in one of our chats,
not registered or not connected).

### User Story 1 - An event people can answer (Priority: P1)

The Owner opens Telegram → **Events** and presses **Add event**: a name, when it is, where or a link, a few words, a
picture if they like, and the chats it is for. The next page shows it as Telegram will. They send it to themselves, then
press **Announce it now** (or choose a time). In each chat it shows three buttons: **Going**, **Maybe**, **Can't**, with
how many chose each. People tap; the numbers move. A day and an hour before, the bot reminds the chats by itself.

**Why this priority**: classes, doubt sessions and meetings are why people should look at Telegram, and knowing who
comes is what a plain post can't give.

**Independent Test**: with the fake Telegram: announce to 3 chats, play taps of 10 people, change some answers, let the
clock pass the reminders; the numbers are right everywhere and each reminder came once.

**Acceptance Scenarios**:

1. **Given** a saved event, **When** the Admin opens its page, **Then** it shows the announcement as Telegram will, says
   when the reminders will go, and nothing has been sent.
2. **Given** an announced event, **When** somebody taps **Going**, **Then** they see that it was noted within 2 seconds,
   and the numbers under the announcement follow in every chat within 15 seconds.
3. **Given** somebody who tapped Going, **When** they tap **Can't**, **Then** they are counted once, under Can't.
4. **Given** reminders a day and an hour before, **When** each time comes, **Then** every chat gets it once, within a
   minute, with the buttons and the link to join.
5. **Given** an event announced 5 hours before it starts, **Then** the reminder of a day before is left out.
6. **Given** members who said Going or Maybe, **When** the last reminder goes, **Then** they also get it themselves,
   unless they turned messages off.
7. **Given** a new time or place, **When** the Admin saves it, **Then** the announcement is corrected in every chat, the
   reminders move, and the Admin can also post a short "Changed" notice.
8. **Given** a cancelled event, **Then** the announcement says so, its buttons are gone, no reminder goes out, the chats
   and those who said Going or Maybe are told.
9. **Given** the event's page, **Then** it lists the registered members under each answer and the number of others.
10. **Given** an event that has started, **When** somebody taps, **Then** they read that it has started, and nothing
    changes.

---

### User Story 2 - A message to members themselves (Priority: P1)

The Owner opens Telegram → **Messages to members** and presses **Write a message**. They choose who: everybody connected,
or by profile ("Class 10", "phone verified", "in the group Class 10"). They write it, with a Hindi version if they like.
The next page says **"120 people will get it"**, and who won't and why. They send it to themselves, then to all, or at a
time. The page shows how far it is and, at the end, how many got it.

**Why this priority**: groups are noisy and not everybody is in one; this reaches a person.

**Independent Test**: seed 500 connected members with a slow fake Telegram: a filter's number equals the messages sent,
nobody gets two, those who said `/stop` or blocked get none, and it finishes in 30 seconds.

**Acceptance Scenarios**:

1. **Given** a filter, **When** the page opens, **Then** it shows how many people will get the message and how many of
   those who match won't (messages off, bot blocked), counted now.
2. **Given** 5,000 members, **When** it is sent, **Then** it is done in under 5 minutes, and sign-up emails and posts are
   not held up meanwhile.
3. **Given** a member who turns messages off while it is going out, **Then** they don't get it if it hadn't reached them.
4. **Given** a message going out, **When** the Admin presses **Stop sending**, **Then** nobody further gets it, and the
   page says how many did.
5. **Given** a Hindi version, **Then** members whose language is Hindi get it and the others get the first text.
6. **Given** three messages to members in the last 7 days, **When** the Admin opens a fourth, **Then** the page warns that
   people may turn messages off. Sending stays possible.
7. **Given** a mistake, **When** the Admin presses **Delete it everywhere** within 48 hours, **Then** it disappears from
   the members' chats; **Correct** changes it there.
8. **Given** failures, **Then** the page groups them by reason in plain words; somebody who blocked the bot is not a
   failure to look at.

---

### User Story 3 - Saved texts (Priority: P2)

The Owner saves the texts they use again and again under Telegram → **Saved texts**, in English and Hindi. When writing a
post or a message they pick one, and the form is filled in.

**Independent Test**: save a text in both languages; start a post and a message from it; change the post; the saved text
stays as it was.

**Acceptance Scenarios**:

1. **Given** a saved text, **When** the Admin presses **Write a post with it** or **Message members with it**, **Then**
   the form opens with the text in it.
2. **Given** the writing form, **Then** the saved texts are offered at its top.
3. **Given** a post worth keeping, **When** the Admin presses **Save this text for later** on its page, **Then** it is
   under Saved texts.

---

### Edge Cases

- Two people tap in the same moment, or one person twice: each person has one answer, and the numbers match the answers.
- Hundreds tap within a minute: Telegram allows only a few changes of a message a minute in one group, so the numbers are
  updated together every few seconds, and the last one is always right.
- The announcement is forwarded: Telegram leaves the buttons out.
- The server was off when a reminder was due: it goes out when the server is back, unless a later one is due or the event
  has started.
- An event is deleted everywhere: its reminders go too, and the answers are removed.
- An event's chat was removed meanwhile: that chat fails with the reason, the others go on.
- A visitor who tapped connects later: from then on the answer is theirs.
- Two presses on Send, or two workers: each member gets one message.
- Telegram doesn't answer in time: not repeated by itself, as with posts.
- The filter matches nobody: the send button isn't there and the page says why.
- A member connects after a message was sent: they don't get it later.
- A saved text is longer than a photo's text may be: the form says so when a photo is added.

## Requirements *(mandatory)*

**Everywhere**
- **FR-001**: Events, Messages to members and Saved texts MUST need `telegram.run_telegram`, hide without a bot token, and
  be audit-logged without texts or names, as in slice 021.
- **FR-002**: Every step MUST be reachable from the Telegram menu by buttons: each list row has a button named after its
  next step, each page leads back to its list, and no text that does something looks like plain text.
- **FR-003**: Saving MUST never send. Sending, scheduling, cancelling and deleting are separate, confirmed actions on the
  item's own page, below its preview. "Send to me only" exists for each.

**Events**
- **FR-004**: An event has a title, start and optional end (India time), a place or a web link or both, an optional text
  and picture, the chats and topics it is for, its language (English or Hindi, for the fixed words), and its reminders
  (1 day and 1 hour before, both ticked at first). Telegram's length limits MUST be checked when saving.
- **FR-005**: The announcement MUST show the day, time and place in the event's language with the buttons Going, Maybe and
  Can't, each with its number, and a button for the link.
- **FR-006**: A tap MUST be answered within 2 seconds in the person's language; the last answer counts; after the start or
  a cancellation nothing changes.
- **FR-007**: The numbers MUST equal the answers stored, in every chat, within 15 seconds of the last tap.
- **FR-008**: *(recommended, owner to confirm)* Everybody's tap counts. Of people who aren't connected only an unreadable
  code is kept, so that each counts once; it is removed 30 days after the event. They are told they can register to get
  reminders.
- **FR-009**: Staff MUST see the registered members under each answer, by name, and the number of others.
- **FR-010**: Each reminder MUST go once to each chat within one minute of its time, with the buttons; reminders whose time
  was before the announcement, or after a cancellation, MUST NOT go.
- **FR-011**: *(recommended, owner to confirm)* With the last reminder, and for a change or cancellation staff choose to
  tell, connected members who said Going or Maybe MUST get it themselves, unless they turned messages off. These don't
  count as weekly messages.
- **FR-012**: Changing an announced event MUST correct its announcement everywhere and move its reminders; the chats can't
  change after the announcement.
- **FR-013**: Cancelling MUST mark the announcement, remove its buttons, stop reminders and tell those in FR-011.

**Messages to members**
- **FR-014**: The audience is everybody connected, or those matching: profile answers (any within a question, all
  questions together), verified phone, and being in any of the chosen chats. Only members who are connected, active, have
  messages on and haven't blocked the bot MUST get it; this is checked again when their turn comes.
- **FR-015**: The content is as a post's (text, photos, document; formatting, buttons, silent) without polls; the text may
  have a Hindi version for members whose language is Hindi.
- **FR-016**: The page MUST show the number of people who will get it, counted when it opens, and who match but won't, with
  the reason; afterwards the progress and the result.
- **FR-017**: Each member MUST get it at most once; sending MUST stay within 20 a second, leave room for posts, answers and
  emails, and can be stopped.
- **FR-018**: Past 3 messages to members in 7 days the page MUST warn (soft limit, O8).
- **FR-019**: After sending, text and buttons can be corrected and the message deleted everywhere, as far as Telegram
  allows (48 hours for deleting).

**Saved texts**
- **FR-020**: A saved text has a name, a text and an optional Hindi text, with a post's formatting. Writing a post or a
  message can start from one, in English, Hindi or both; what is written then is a copy.

**Privacy and quality**
- **FR-021**: The data export MUST include the member's answers to events and the messages sent to them in the last 90 days
  (time and result; format version 8). Disconnecting or deleting the account MUST remove them; event numbers then follow.
  Records per member are removed after 90 days; the totals stay.
- **FR-022**: "Needs your attention" MUST count events and messages with failures together with posts; "New event" is a
  quick action.
- **FR-023**: Member-facing texts exist in English and Hindi; staff screens are in English, as elsewhere.
- **FR-024**: Public pages, the home JS budget, LCP and CLS stay as they are.

### Key Entities

- **Event**: what, when, where, for which chats, its reminders and its state.
- **Answer**: one person's Going, Maybe or Can't for one event.
- **Post** (exists): what is sent. New: it may belong to an event (announcement, reminder, notice), and it may go to
  members instead of chats.
- **Member delivery**: one message to one member and its result.
- **Saved text**: a text to start from, in one or two languages.

## Success Criteria *(mandatory)*

- **SC-001**: A message to **5,000** members takes **under 5 minutes** within Telegram's limits (measured in CI as 500
  members in 30 seconds on the fake Telegram with 100 ms an answer).
- **SC-002**: **0** members get a message twice, and **0** get one after `/stop`.
- **SC-003**: After 200 taps by 100 people, the numbers shown equal the answers stored.
- **SC-004**: Each reminder arrives **once** per chat, within **1 minute** of its time.
- **SC-005**: Starting from the menu and using only buttons, the E2E tests announce an event, cancel one, send a message
  to members and use a saved text. The owner does the same on the live site without help.
- **SC-006**: Slices 020 and 021's tests and the sign-up and sign-in tests pass without change of meaning; CI budgets hold.

## Assumptions

- Until Telegram is open to members (D10), "members" are the staff who connected theirs.
- Events repeat by being made again; repeating events, a calendar file and events on the website can come later.
- Automatic posts for new courses, articles and answers are slice 023.
- The lawyer's check also covers the answers to events and the messages to members (§8 of docs/10 already names both).

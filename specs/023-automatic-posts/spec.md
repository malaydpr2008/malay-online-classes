# Feature Specification: Automatic Telegram posts (Slice 023)

**Feature Branch**: `023-automatic-posts`

**Created**: 2026-12-11

**Status**: Approved by the owner, 2026-12-11

**Input**: "023 · Automatic posts. Publishing a new course, article or Answer makes a Post for the chats chosen for that
kind, as a draft or sent at once (owner's choice per kind)." (`docs/08-slice-roadmap.md`, `docs/10-profile-and-telegram.md`
§7, ADR-0018)

**Owner decisions already made:** D4 website only. D10 Telegram stays staff-only until an Admin opens it after the
lawyer's check. Every step is reachable from the menu with buttons (slice 021).

## Clarifications

### Session 2026-12-11

- Q: How do automatic posts go out at first? → A (owner, D14): as a **draft**; staff look at it and press send. It can be
  changed for each kind later (FR-002).
- Q: Do new lessons in a published course make a post? → A (owner, D15): Yes, **one post a day per course** with all
  lessons added that day (FR-007).
- Q: Which language? → A (owner, D16): **chosen per chat**; when a page exists in only one language, the post uses that
  one (FR-008).

Defaults taken, for the owner to correct:

- Q: "Send it by itself": when? → A: 10 minutes after publishing, so there is time to stop it; new lessons at 7 pm India
  time, so that the day's lessons are together (FR-003, FR-007).
- Q: Which chats at first? → A: All chats where the bot may post; staff can untick some for each kind, and for each post.
- Q: What is already on the website? → A: Never posted; only what is published from now on (FR-005).

## User Scenarios & Testing *(mandatory)*

Actors: **Admin** (Super Admin or Admin), **Author** (publishes content in the workspace).

### User Story 1 - A new page is announced without writing anything (Priority: P1) 🎯

An Author publishes an article. A minute later "Needs your attention" on the dashboard says **Automatic Telegram posts to
check (1)**. The Admin opens it: the post has the page's picture card, its title and short description, and a button to
the page. They press **Send it now to 3 chats**.

**Why this priority**: announcing everything new by hand is the work this slice takes away.

**Independent Test**: publish a course, an article and an Answer; each makes one draft, which is sent with two presses.

**Acceptance Scenarios**:

1. **Given** the kind is on "Make a draft", **When** an article is published for the first time, **Then** one draft exists
   within 2 minutes, for the chats chosen for articles, and nothing was sent.
2. **Given** such a draft, **When** the page's title is corrected or its Hindi version is published, **Then** the draft
   follows, unless staff have changed its text.
3. **Given** an article that was published, **When** it is published again, unpublished and published, or its post is
   deleted, **Then** no second post is made.
4. **Given** a chat set to Hindi and one to English, **When** the post of a page in both languages is sent, **Then** each
   gets its own language: text, picture card, button and address.
5. **Given** a draft whose page was taken off the website, **When** staff press send, **Then** it isn't sent and the page
   says why.
6. **Given** the kind is on "Send it by itself", **When** a course is published, **Then** its post is scheduled for 10
   minutes later, can be stopped until then, and goes out by itself.

---

### User Story 2 - The day's new lessons in one post (Priority: P2)

An Author adds eight lessons to a published course during the day. One draft collects them: "8 new lessons in Maths Class
9", with their titles.

**Independent Test**: publish lessons at different times of two days; the posts and their lists are right.

**Acceptance Scenarios**:

1. **Given** a published course, **When** three lessons are added one after another, **Then** one draft lists all three.
2. **Given** that draft was sent, **When** another lesson is added the same day, **Then** it waits and comes in the next
   day's post.
3. **Given** a course published today, **When** its lessons are published the same day, **Then** only the course's own
   post is made.

---

### User Story 3 - Staff decide what is automatic (Priority: P1)

Telegram → **Automatic posts** shows four kinds (courses, articles, Answers, new lessons). For each: **Nothing**, **Make a
draft, I press send** or **Send it by itself**, and the chats it is for. Below it, the language of each chat.

**Acceptance Scenarios**:

1. **Given** a new installation, **When** an Admin opens the page, **Then** all four are on "Make a draft" with every chat
   ticked and every chat in English.
2. **Given** a kind was off for a month, **When** it is turned on, **Then** nothing published in that month is posted.
3. **Given** "Send it by itself" without a chat, **When** it is saved, **Then** it is refused with the reason.

### Edge Cases

- No bot token, or the bot in no chat → no posts are made, and what was published meanwhile isn't caught up later.
- A course published before it has a lesson isn't on the website yet; its post comes when it is.
- A page first published by the schedule or a workflow, or by the YouTube sync, counts like any other.
- An English version of an old Hindi page is not new.
- Two workers look at the same time → one post.
- 100 lessons from one playlist → one post, with the first titles and "and 90 more".

## Requirements *(mandatory)*

- **FR-001**: Telegram → Automatic posts MUST need `telegram.run_telegram`, hide without a bot token, and be in the
  Telegram menu.
- **FR-002**: For each kind (course, article, Answer, new lessons) staff choose: nothing, a draft, or sending by itself;
  and the chats and topics. Default: a draft, every chat.
- **FR-003**: "Send it by itself" MUST schedule the post 10 minutes after it was noticed; until then it can be changed or
  stopped like any scheduled post.
- **FR-004**: A page MUST be noticed within 2 minutes of being public, however it was published, and exactly once ever.
- **FR-005**: What was first published before the kind was turned on MUST NOT be posted.
- **FR-006**: The post has the page's picture card, a fixed heading, the title and short description, and a button to the
  page. Until staff change its text it follows the page.
- **FR-007**: New lessons of a course that was already public make one post a day per course; lessons that come after it was
  sent wait for the next day. "Send by itself" sends it at 7 pm India time.
- **FR-008**: Each chat has a language. It gets text, card, button and address in it when the page has that language, else
  in the one it has. Staff can change both texts.
- **FR-009**: A post whose page isn't public any more MUST NOT go out, and says why.
- **FR-010**: Waiting automatic drafts MUST be in "Needs your attention" and in the list of posts as "Automatic".
- **FR-011**: Sending, results, corrections, deletion and limits are those of posts (slice 021).
- **FR-012**: Public pages, the home JS budget, LCP and CLS stay as they are; publishing doesn't get slower.

### Key Entities

- **Rule**: what happens for a kind, where, and since when. **Noticed**: a page that was handled, once ever.

## Success Criteria *(mandatory)*

- **SC-001**: From "publish" to the sent post: **2 presses** and no typing.
- **SC-002**: **1** post per new page after re-publishing, a translation and two workers at once; **0** for old pages.
- **SC-003**: The draft exists within **2 minutes** of the page being public.
- **SC-004**: From the menu by buttons only (E2E): set the kinds, find the draft, send it.
- **SC-005**: Earlier tests and all CI budgets hold.

## Assumptions

- The beat and the default worker run (they do since slice 021).
- Share cards (slice 008) exist for courses, articles and Answers in both languages.

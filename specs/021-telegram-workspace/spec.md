# Feature Specification: Telegram workspace I: chats and posts (Slice 021)

**Feature Branch**: `021-telegram-workspace`

**Created**: 2026-12-10

**Status**: Draft

**Input**: "021 · Telegram workspace I. `my_chat_member` → chats with rights check; audience and join mode; personal
invite links; join-request approval for registered members; ban/unban/mute; forum topics; compose, schedule, preview,
per-chat results, edit/pin/delete everywhere; sending limits; attention kinds (join requests, failed sends).
Acceptance: one post to 10 chats in < 1 min; delete removes it from all; a non-member's join request is declined."
(`docs/08-slice-roadmap.md`, `docs/10-profile-and-telegram.md` §5–§8, ADR-0018)

**Owner decisions already made:** D4 website only. D6 nothing is forced. D7 sign-up is not disturbed. D8
@MalayOnlineClassesBot. D10 Telegram stays staff-only until an Admin opens it after the lawyer's check.

## Clarifications

### Session 2026-12-10 (defaults taken from docs/10, for the owner to correct)

- Q: Who may use the new screens (O9)? → A: Super Admin and Admin, through a permission of their own, so a "Community
  manager" role can get it later (FR-001).
- Q: What happens to a registered member who asks to join a group that isn't meant for them? → A: Staff decide; the
  request waits under "Needs your attention" (FR-011).
- Q: A link per member, or one per chat? → A: One per chat. The bot checks **who** asks, so a forwarded link lets nobody
  in who shouldn't be; a link per member would add records and protect nothing more (FR-009).
- Q: What if a stranger adds the bot to their own group? → A: The bot leaves at once and nothing is kept (FR-004).

## User Scenarios & Testing *(mandatory)*

Actors: **Admin** (Super Admin or Admin), **Member** (registered, Telegram connected), **Stranger** (a Telegram user
with no connected account).

### User Story 1 - One post to every group (Priority: P1)

The Owner writes a post once in Telegram → **Posts**: formatted text, up to 10 photos, a document, or a poll or quiz,
with link buttons. They tick the groups, channels and topics it is for. The next page shows it as Telegram will show it.
They send it to themselves first, then press **Send now** or choose a time. The page then lists every chat with its
result. A mistake? They correct the text once and it changes everywhere, or delete it everywhere.

**Why this priority**: it is the owner's purpose for Telegram ("manage everything from the website").

**Independent Test**: with the fake Telegram and 10 chats: send, see 10 results, edit, delete; nothing is left.

**Acceptance Scenarios**:

1. **Given** 10 chats, **When** a post is sent to all, **Then** it arrives in each, once, in under a minute, and the
   page shows each chat's result by itself.
2. **Given** a draft, **When** the Admin opens it, **Then** the preview shows the formatting, photos, poll and buttons
   as Telegram shows them, and nothing has been sent.
3. **Given** a time in the future (India time), **When** it comes, **Then** the post goes out within a minute of it;
   until then it can be changed or the schedule taken back.
4. **Given** one chat refuses (the bot lost its right), **When** the post is sent, **Then** the others still get it,
   that chat shows the reason in plain words, "Needs your attention" counts it, and **Try the failed ones again** sends
   only to it.
5. **Given** a sent post, **When** its text or buttons are corrected, **Then** every chat shows the new version.
6. **Given** a sent post, **When** it is deleted everywhere, **Then** it is gone from all chats, or the page names
   those where Telegram refused.
7. **Given** a post set to be pinned or silent, **Then** it is pinned in each chat, or sent without a sound.
8. **Given** text longer than Telegram allows, or buttons on an album, **When** it is saved, **Then** the form says
   what to change; nothing fails later.

---

### User Story 2 - Groups and channels appear by themselves (Priority: P1)

The Owner creates a group or channel in the Telegram app, then presses **Add a chat** in Telegram → **Chats**: Telegram
opens, they pick the group, and it appears in the list with its member count, what the bot may do there and what is
missing. They say who it is for ("Class 10") and how people join.

**Why this priority**: posts and joining both need the chats.

**Independent Test**: play "the bot became an admin here" and see the chat; take a right away and see what is missing;
remove the bot and see it marked.

**Acceptance Scenarios**:

1. **Given** an Admin whose own Telegram is connected, **When** they add the bot to a group or channel, **Then** the
   chat is listed within 5 seconds with its rights.
2. **Given** anyone else adds the bot, **Then** it leaves at once and nothing about that group is kept.
3. **Given** a missing right, **Then** the chat's page says what won't work without it and how to give it.
4. **Given** the bot is removed, **Then** the chat shows "The bot was removed", and posts no longer offer it.
5. **Given** a group that Telegram turns into a supergroup, **Then** it stays the same chat here.
6. **Given** a group with topics, **When** a topic is made in Telegram or on the page, **Then** posts can go to it.

---

### User Story 3 - The right people get in (Priority: P1)

Priya (class 10, Telegram connected) sees "Your groups" on My account → Telegram, and in the bot with `/groups`. She
presses **Join**; Telegram asks the bot, the bot sees she is registered and in class 10, and she is in. A stranger with
the same link is declined and told where to register. Someone registered but not in class 10 waits for the staff.

**Why this priority**: groups of registered students are only safe if strangers stay out.

**Independent Test**: play three join requests (right member, stranger, other member) and see approved, declined and
waiting; decide the waiting one.

**Acceptance Scenarios**:

1. **Given** a member the group is for, **When** they ask to join, **Then** they are approved within 5 seconds.
2. **Given** a stranger, **When** they ask, **Then** they are declined, get one message saying where to register (in
   their Telegram language), and nothing about them is kept.
3. **Given** a member outside the audience, **When** they ask, **Then** the request waits for staff and is counted under
   "Needs your attention"; Approve or Decline ends it.
4. **Given** a chat with "Open link", **Then** anyone can join with it and the bot isn't asked.
5. **Given** a chat with joining off, **Then** no link is shown to anyone.
6. **Given** the groups for a member, **Then** they see only those meant for them, in Hindi or English.

---

### User Story 4 - Keeping order (Priority: P2)

On a chat's page the Owner sees the registered members in it and can **remove** one, let them back, or **mute** them for
an hour, a day or a week.

**Independent Test**: mute, unmute, remove and allow back a seeded member; each reaches the fake Telegram once and is in
the audit log.

**Acceptance Scenarios**:

1. **Given** a registered member in a supergroup, **When** staff mute them for a day, **Then** they can read but not
   write for a day.
2. **Given** a member who was removed, **When** they use the link again, **Then** they can't get in until staff allow it.
3. **Given** someone in the group who isn't registered, **Then** they aren't listed (Telegram doesn't tell bots who is
   in a group); the page says to use Telegram for them.

---

### Edge Cases

- Two presses on Send, or two workers: each chat gets the post once.
- Telegram doesn't answer in time: we can't know if the post arrived, so it is not repeated by itself; the chat shows
  "Telegram didn't answer. Look in the chat before trying again."
- Telegram asks us to slow down: we wait as long as it says and go on with the other chats.
- The server restarts in the middle of a post: the chats not yet reached get it when it is back.
- A chat is removed while a post for it is scheduled: that chat fails with the reason, the rest go.
- A post's photo or document is deleted from the library before sending: the post fails with the reason.
- The name in a post ("5 < 6", "&") never breaks the formatting.
- Ordinary messages in groups reach the bot because it is an admin there: they are dropped unread and never stored.
- A member disconnects Telegram: their group records go; the bot doesn't throw them out of groups.
- The bot's token is missing: the Telegram menu doesn't show.

## Requirements *(mandatory)*

**Access**
- **FR-001**: Chats, Posts and Join requests MUST need the permission `telegram.run_telegram`, given to Super Admin and
  Admin. Every change MUST be audit-logged without post texts or names.
- **FR-002**: With no bot token, none of the screens or menu items show.

**Chats**
- **FR-003**: When the bot is made a member or admin of a group or channel by someone with FR-001's permission whose
  Telegram is connected, the chat MUST be listed: name, kind, member count, topics, rights held and missing.
- **FR-004**: When anyone else adds it, the bot MUST leave and keep nothing.
- **FR-005**: Changes Telegram reports (rights, title, removal, move to a supergroup, topics made, renamed or closed)
  MUST be followed; **Check now** and a daily check MUST correct what was missed.
- **FR-006**: "Add a chat" MUST open Telegram with the rights already chosen.
- **FR-007**: Staff MUST be able to set who a chat is for: all registered members, or those whose profile answers match
  (any of the chosen answers within a question, all questions together), optionally only with a verified phone.
- **FR-008**: Staff MUST be able to make a topic, and make the bot leave a chat.

**Joining**
- **FR-009**: Each chat has one way to join: **off** (default), **approval** (a link where each person asks and the bot
  decides) or **open** (a link for anyone). Changing it, or **New link**, MUST stop the old link.
- **FR-010**: With approval: a connected, active member in the audience MUST be approved; a person with no connected
  account MUST be declined, told once where to register, and not stored.
- **FR-011**: A connected member outside the audience MUST wait for staff, who approve or decline.
- **FR-012**: `/me/telegram` and `/groups` in the bot MUST list the chats a connected member may join, with the link, and
  whether they are in. Links MUST NOT reach anyone else from us.

**Posts**
- **FR-013**: A post is one of: text (≤ 4,096 characters), 1–10 photos, a document (≤ 25 MB, the library's limit), a poll or a quiz (2–12
  options); with formatting (bold, italic, strikethrough, link, quote, bulleted list), up to 6 link buttons, silent, pin.
  Text with photos or a document is ≤ 1,024 characters. Telegram's limits MUST be checked when saving.
- **FR-014**: Nothing is sent by saving. Sending, scheduling and deleting are separate, confirmed actions on the post's
  own page, which shows the preview.
- **FR-015**: "Send to me" MUST send the post to the Admin's own Telegram only.
- **FR-016**: Each chosen chat or topic MUST get the post at most once per send, independent of the others, with its own
  result and reason.
- **FR-017**: Scheduled posts MUST go out within one minute of their time (India time).
- **FR-018**: After sending, text and buttons can be edited everywhere; the post can be pinned, unpinned and deleted
  everywhere. Photos, documents and polls can't be changed once sent.
- **FR-019**: Sending MUST stay within Telegram's limits (≤ 25 a second overall, ≤ 18 a minute to one group) and obey
  its requests to wait.

**Members in chats**
- **FR-020**: For connected members the system MUST record which of our chats they are in, and let staff remove, allow
  back, mute (1 hour, 1 day, 1 week) and unmute. Nobody else in a group is recorded.
- **FR-021**: The data export MUST include the member's groups and join requests (format version 7). Disconnecting or
  deleting the account MUST remove them.

**Quality**
- **FR-022**: "Needs your attention" MUST count waiting join requests and posts with failures; "New post" is a quick
  action.
- **FR-023**: No message people write in groups may be stored or logged.
- **FR-024**: Member-facing texts exist in English and Hindi; staff screens are in English, as elsewhere.
- **FR-025**: Public pages, the home JS budget, LCP and CLS stay as they are.

### Key Entities

- **Chat**: a group, supergroup or channel the bot is in: rights, audience, way to join, link, topics.
- **Post** and its **deliveries**: what was written, for which chats, when, and the result in each.
- **Membership**: a connected member in one of our chats: in, left, muted until, removed.
- **Join request**: a connected member's request and the decision.

## Success Criteria *(mandatory)*

- **SC-001**: One post reaches 10 chats in **under 1 minute** (fake Telegram in CI; the owner's real groups once).
- **SC-002**: Delete everywhere leaves it in **0** chats where the bot has its rights.
- **SC-003**: **100%** of strangers' requests are declined and **0** rows about them are stored.
- **SC-004**: **0** chats get a post twice when Send is pressed twice or two workers run.
- **SC-005**: **0** ordinary group messages leave a row or a log line.
- **SC-006**: Existing sign-up, sign-in and slice 020 tests pass without change; CI budgets hold.

## Assumptions

- Events, broadcasts to members, templates (022) and automatic posts (023) are later slices.
- Members can use this only once Telegram is open to them (D10); until then staff try it among themselves.
- Photos and documents come from the workspace's library; video is posted as a link, or from the Telegram app.
- Groups and channels are created in the Telegram app (ADR-0018).

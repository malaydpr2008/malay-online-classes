# Feature Specification: Telegram link (Slice 020)

**Feature Branch**: `020-telegram-link`

**Created**: 2026-12-10

**Status**: Draft

**Input**: "Slice 020 · Telegram link. Spike against the Bot API docs; bot client, webhook with secret, fake Bot API
for tests and CI, `/me/telegram`, linking, phone sharing and verification, `/stop`, blocked-bot detection, consent
record, bot texts en/hi. Acceptance: link and verify on a real phone in < 30 s; a different number is not verified;
`/stop` stops messages." (`docs/08-slice-roadmap.md` § 020, `docs/10-profile-and-telegram.md` §5, §6, §8, ADR-0018)

**Owner decisions already made:**
- D4: website only, no mobile apps. D6: nothing is forced. D7: sign-up is not disturbed.
- O1 (2026-12-10): the bot exists: **@MalayOnlineClassesBot**. Its token goes only onto the server.

## Clarifications

### Session 2026-12-10

- Q: A member without a phone on the website shares their number in Telegram: save it to their profile? → A: Yes, and
  it is marked verified. Sharing stays optional (FR-009).
- Q: A member shares a number different from the one on the website? → A: Keep the website number, say that they
  don't match, not verified; Telegram still connects (FR-010).
- Q: Who sees "Connect Telegram" first? → A: Staff only; an Admin opens it to all members with a switch in Settings
  after the lawyer's check (FR-003).

## User Scenarios & Testing *(mandatory)*

Actors: **Member** (signed in), **Staff** (a member who may open the workspace), **Admin** (Super Admin or Admin),
**Stranger** (someone who finds the bot in Telegram without coming from the website).

### User Story 1 - A member connects Telegram and verifies their phone (Priority: P1)

On `/me` Priya sees a "Telegram" card. It opens a page that says what she gets, with one tick: "Send me updates on
Telegram". She ticks it and presses **Open Telegram**. On a computer she can scan a QR code with her phone instead.
Telegram opens our bot and she presses **Start**. The bot says, in her language, which account this is (her name and a
partly hidden email) and offers **Share my phone number**. One tap later the bot says "Your number is verified", and the
website page, still open, shows "Connected" and "Phone verified".

**Why this priority**: every later Telegram slice (groups, posts, events, broadcasts) needs members who are linked.

**Independent Test**: with the fake Telegram, connect an account, share the matching number, and see both the bot's
answers and the page change without a reload; on the real site do the same on a real phone in under 30 seconds.

**Acceptance Scenarios**:

1. **Given** a member who may use Telegram, **When** they tick the box and press Open Telegram, **Then** our bot opens
   with a link that works once and for 15 minutes; without the tick there is no link.
2. **Given** that link, **When** they press Start, **Then** their Telegram is connected, the consent is recorded, the
   bot names the account and offers to share the phone, and the website page shows "Connected" within 5 seconds.
3. **Given** a connected member whose profile has a phone, **When** they share the same number, **Then** it is marked
   verified and both the bot and the website say so.
4. **Given** a connected member with no phone, **When** they share a number, **Then** it is saved to their profile,
   marked verified, and the "Add your phone number" banner no longer shows.
5. **Given** a connected member, **When** they share a number different from the one on the website, **Then** the
   website number stays and is not verified, the bot and page say the numbers don't match and where to change it, the
   shared number is not kept, and Telegram stays connected.
6. **Given** someone shares another person's contact card, **When** the bot receives it, **Then** it is refused:
   only their own number counts.
7. **Given** a member who does not share their phone, **When** they leave the chat, **Then** Telegram is connected
   all the same and nothing asks again except a line on the page.
8. **Given** a link that has expired or was used, **When** Start is pressed, **Then** nothing is connected and the bot
   says how to get a new one.

---

### User Story 2 - A member stays in control (Priority: P1)

Priya sends `/stop` to the bot: it says updates are off, and nothing more is sent to her until she turns them on again,
in the bot or with the switch on the website. She can disconnect altogether from either side. If she blocks the bot, we
notice and stop trying.

**Why this priority**: consent that can't be withdrawn is not consent (DPDP Act 2023), and Telegram bans bots that keep
messaging people who said no.

**Independent Test**: connect, send the test message and receive it; `/stop`, send it again and nothing arrives;
turn updates on and it arrives; block the bot, and the page and the workspace say so; disconnect and connect again.

**Acceptance Scenarios**:

1. **Given** a connected member, **When** they send `/stop` or turn the website switch off, **Then** updates are off,
   the withdrawal is recorded, the other side shows it, and no message goes to them except direct answers to what they
   send the bot.
2. **Given** updates are off, **When** they send `/start` or turn the switch on, **Then** updates are on and the
   consent is recorded again.
3. **Given** a connected member, **When** they block the bot, **Then** we record it and send nothing; the page says the
   bot is blocked and how to undo it; unblocking clears it.
4. **Given** a connected member, **When** they choose Disconnect on the page, or "This is not my account" or
   `/disconnect` in the bot, **Then** the connection is removed and the withdrawal recorded. A phone already verified
   stays verified.
5. **Given** a verified phone, **When** the member changes the number on the website, **Then** it is no longer verified.
6. **Given** a Telegram account connected to one website account, **When** it is used with another account's link,
   **Then** it is refused with how to disconnect the first.
7. **Given** a member asks for their data, **Then** the export has the Telegram connection, consents and withdrawals;
   **When** they ask to delete the account, **Then** messages stop at once and the connection goes with the account.

---

### User Story 3 - The owner checks it works, then opens it to everyone (Priority: P1)

After the token is on the server, the Owner opens Settings → **Telegram** in the workspace and sees the bot's name,
"Receiving messages: yes", and how many members are connected and verified. Only staff see Connect Telegram on the
website. The Owner connects their own phone and presses **Send me a test message**. When the lawyer has checked the
texts, they tick **Open to all members**.

**Why this priority**: it is how the slice is accepted on the real site without exposing members to unchecked texts.

**Independent Test**: as an Admin see the page, connect, get the test message; as an ordinary member see no Telegram
card; switch it open and the member sees it.

**Acceptance Scenarios**:

1. **Given** no bot token on the server, **When** anyone opens the website, **Then** nothing about Telegram shows, and
   Settings → Telegram says what is missing.
2. **Given** the token and the switch off, **When** a member who is not staff opens `/me` or `/me/telegram`, **Then**
   no card shows and the page says Telegram isn't available yet; staff can connect.
3. **Given** the switch is turned on by an Admin, **When** any member opens `/me`, **Then** the card shows; the change
   is in the audit log.
4. **Given** Telegram can't deliver to us, **When** an Admin opens the page, **Then** it shows Telegram's last error
   and how many messages wait.
5. **Given** staff who are not Admins, **When** they look for Settings → Telegram, **Then** they can't open it.

---

### User Story 4 - Admins see who is connected (Priority: P3)

In Reports → Learners, the Owner filters by "Telegram connected" and "Phone verified", sees both on a Learner's page and
in the CSV.

**Independent Test**: seed accounts in each state; each filter returns exactly the matching ones; the CSV has both
columns; other roles are refused as today.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they filter by Telegram (connected, updates off, blocked, not connected) or phone
   verified (yes, no), alone or with today's filters, **Then** exactly the matching accounts are listed.
2. **Given** a Learner's page or the CSV, **Then** both facts show; the Telegram id never does.

---

### Edge Cases

- A stranger writes to the bot: one short answer, "Register at malayonlineclasses.in first", in their Telegram
  language (Hindi or English); nothing about them is stored.
- Any other text, photo or sticker from a member: a short help text; the content is never stored.
- The bot is added to a group: ignored in this slice (slice 021).
- Telegram sends the same update twice, or two at once: the effect happens once.
- Someone other than Telegram calls our receiving address: refused, nothing is processed.
- Telegram is down or slow: the member's page keeps working; answers are retried, then given up and logged.
- A person is tricked into pressing somebody else's link: the bot names that account and offers "This is not my
  account" before any number is shared.
- A family shares a phone: two website accounts may hold the same verified number, but one Telegram account connects to
  one website account at a time.
- The page is closed before Start is pressed: the connection still works; the page shows it when opened again.
- Opening Telegram does nothing (no app): the page also shows the bot's name, the QR code and how to install Telegram.
- The token is replaced: members stay connected, since a bot keeps its identity.

## Requirements *(mandatory)*

### Functional Requirements

**Connecting (US1)**

- **FR-001**: Connecting Telegram MUST be optional. No page, sign-up step or content may ask for it first. The existing
  sign-up and sign-in MUST NOT change (D6, D7).
- **FR-002**: `/me` MUST show a Telegram card to members who may use it, leading to `/me/telegram`.
- **FR-003**: Telegram MUST be shown to nobody while no token is set, to staff only while the switch is off, and to all
  members when it is on. The backend decides.
- **FR-004**: A connect link MUST need the member's tick, work once, expire after 15 minutes, and be replaced by a newer
  one. The code MUST NOT be stored in readable form.
- **FR-005**: Start with a valid code MUST connect that Telegram account to that website account, one to one.
- **FR-006**: The bot's first answer MUST name the website account (short name and partly hidden email) and offer
  "Share my phone number" and "This is not my account".
- **FR-007**: The page MUST show the result within 5 seconds without a reload, and MUST offer a QR code on computers.
- **FR-008**: A shared contact MUST count only when Telegram says it is the sender's own.
- **FR-009**: The same number MUST be marked verified; with no number on the profile the shared one MUST be saved and
  marked verified.
- **FR-010**: A different number MUST NOT be verified, saved or logged; the website number stays.
- **FR-011**: A verified mark MUST hold only for the number it was given for, however the number is changed.

**Control (US2)**

- **FR-012**: `/stop` and the website switch MUST turn updates off at once; `/start` and the switch turn them on. Each
  change MUST write a consent record (given or withdrawn, time, text version, from bot or website).
- **FR-013**: Every message that is not a direct answer to the member MUST go through one check: connected, updates on,
  not blocked, account active.
- **FR-014**: A blocked bot MUST be noticed from Telegram's notice or a refused send, and cleared when unblocked.
- **FR-015**: Disconnecting MUST be possible from the website and the bot.
- **FR-016**: The data export MUST include the connection, phone verification, consents and withdrawals (format version
  6); deleting the account MUST remove them; a requested deletion MUST stop messages at once.

**Receiving and sending**

- **FR-017**: Our receiving address MUST refuse any call without Telegram's secret, and MUST handle each update once.
- **FR-018**: The content of messages sent to the bot MUST NOT be stored; only what kind of update it was and what we
  did, for 7 days.
- **FR-019**: The bot token MUST live only in the server's environment: never in git, the database, a page, a log or an
  error message.
- **FR-020**: Sending MUST respect Telegram's limits, wait when told to, retry failures 3 times, then log without
  personal data.
- **FR-021**: Tests, CI and dev MUST use a fake Telegram and never call the real one; production MUST refuse the fake.

**Workspace (US3, US4)**

- **FR-022**: Settings → Telegram MUST show the bot, whether it receives messages, the last error, counts (connected,
  updates off, blocked, phone verified), the "Open to all members" switch and "Send me a test message"; Admins only;
  the switch is audit-logged.
- **FR-023**: A deploy MUST register the bot with Telegram by itself once the token is set. A failure there MUST NOT
  stop the deploy or the website, and MUST show in Settings → Telegram.
- **FR-024**: Reports → Learners MUST gain the two filters, the facts on the Learner page and two CSV columns, under
  today's permission and audit.

**Quality**

- **FR-025**: Every bot message and website text MUST exist in English and Hindi. The bot uses the member's website
  language, and Telegram's language for strangers.
- **FR-026**: No other account may see a member's Telegram details; staff see connected, updates and blocked, never the
  Telegram id.
- **FR-027**: Public pages, the home JS budget, LCP and CLS MUST stay as they are.

### Key Entities

- **Telegram connection**: one per member: their Telegram account, its name and username, when connected, updates
  on/off, blocked since, whether a different number was shared.
- **Connect code**: one use, 15 minutes, the consent it was asked with.
- **Account** (exists): gains which phone number was verified and when.
- **Consent record** (exists, never edited): gains the purpose "Telegram updates", given or withdrawn, the text version.
- **Handled update**: Telegram's update number, its kind and the outcome; kept 7 days.
- **Telegram settings**: open to all members, yes or no.

## Success Criteria *(mandatory)*

- **SC-001**: On a real phone a member goes from Open Telegram to "Phone verified" in **under 30 seconds**.
- **SC-002**: **0** different or foreign numbers become verified or are stored.
- **SC-003**: After `/stop`, the switch, a block or a deletion request, **0** messages other than direct answers are sent.
- **SC-004**: **0** responses expose another member's Telegram details or verified state; **0** log lines hold the token
  or a phone number (tests).
- **SC-005**: The page shows a new connection within **5 seconds** of Start.
- **SC-006**: 100 updates arriving at once are all handled once, each answered to Telegram in **under 1 second**.
- **SC-007**: **100%** of existing sign-up, sign-in and social sign-in tests pass without change; home JS, LCP and CLS
  stay within the CI budgets.

## Assumptions

- Groups, invite links, posts, events and broadcasts are slices 021–023. Here the bot only answers, and sends the test
  message.
- Connecting Telegram is not a way to sign in to the website.
- Telegram's app must be installed, or Telegram Desktop; sharing a phone needs one of those.
- O3 (lawyer) and O7 (grievance contact) are the owner's, needed before the switch is opened, not before the build.
- Production needs one new secret, typed on the server only, and one request to the server side (home-cloud).

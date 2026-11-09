# Feature Specification: Donations + Goals/About (Slice 009)

**Feature Branch**: `009-donations-goals-about`

**Created**: 2026-11-09

**Status**: Draft

**Input**: User description: "Slice 009 · Donations + Goals/About. Scope: blocks 24, 25, 11, 9, 30; UPI deep link and QR from SiteSettings; optional 'I donated' form (DonationIntent) and donor wall; Goals/About/Donate page templates. Acceptance: the UPI intent opens payment apps on Android and iOS, and the QR scans correctly. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 009, `docs/06-cms-blocks.md` blocks 9, 11, 24, 25, 30 and page templates, `docs/03-domain-model.md` § Donations, `docs/05-information-architecture.md` routes, navigation and home composition, `docs/02-course-structure.md` § course page, `docs/04-roles-permissions.md`)

## Clarifications

### Session 2026-11-09

- Q: Is the UPI ID a business (merchant) ID or a personal one (UPI apps often block prefilled amounts to personal IDs)? → A: An Admin switch in Site settings, "Prefill amounts in payment links", off by default. Off: suggested amounts are hints the Donor types in the app. On: they are passed in the link.
- Q: On iPhone (no app chooser for UPI links), how does the pay control work? → A: On iOS, text buttons for Google Pay, PhonePe, Paytm and "Other UPI app" (the generic link). Android and other phones keep one "Pay with UPI app" button with the system chooser.
- Q: Which reports appear on the public supporters wall? → A: Only opted-in reports an Admin has approved for the wall.
- Q: Which real devices run the acceptance check? → A: The owner's Android phone and iPhone, opening the production build through the temporary public tunnel (`just share-tunnel`) during wrap-up; results go in `validation.md`.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor / Learner:** anyone on the site, signed in or not, who may want to support it.
- **Donor:** a Visitor who pays through a UPI app and may tell the site about it.
- **Editor:** a Content Editor or Admin who builds pages from blocks in the CMS.
- **Admin:** Admin or Super Admin; sets the UPI ID in Site settings and reviews donation reports.

"UPI app" means any app that pays through UPI (for example Google Pay, PhonePe, Paytm, BHIM, a bank app). The site never
takes money itself: there is no payment gateway and no callback, so the site cannot know whether a payment happened.

### User Story 1 - A Donor pays through UPI from the donation card (Priority: P1)

On the Donate page (and wherever an Editor places the UPI donation card), a Donor sees a short appeal, a few suggested
amounts, and three ways to pay: on a phone, a "Pay with UPI app" button that opens a UPI app with the site's UPI ID,
payee name and a note ("Donation to Malay Online Classes") already filled in; on a computer, a QR code to scan with a
phone; and everywhere, the UPI ID with a Copy button. When the Admin has switched on "Prefill amounts in payment links",
choosing a suggested amount opens the UPI app with that amount filled in; otherwise the amounts are hints ("Suggested:
₹100 · ₹500 · ₹1,000") and the Donor types the amount in the app.

**Why this priority**: it is the slice's acceptance criterion and the only way the free platform receives money.

**Independent Test**: set a UPI ID in Site settings, publish a page with the card, then on an Android phone and an iPhone
press the pay button and each suggested amount, scan the QR from a computer screen with three UPI apps, and press Copy.

**Acceptance Scenarios**:

1. **Given** a UPI ID is set and an Android phone has at least one UPI app, **When** the Donor presses "Pay with UPI
   app", **Then** Android offers the installed UPI apps (or opens the only one) on a payment screen showing the site's UPI
   ID, payee name and note.
2. **Given** an iPhone with Google Pay, PhonePe or Paytm installed, **When** the Donor presses that app's button, **Then**
   that app opens on a payment screen for the site's UPI ID; "Other UPI app" opens whichever UPI app iOS chooses.
3. **Given** prefilling is on, **When** the Donor presses the ₹500 amount on a phone, **Then** the UPI app opens with
   ₹500 filled in; **Given** prefilling is off, **Then** the amounts are plain text hints and no link carries an amount.
4. **Given** the Donate page on a computer, **When** the Donor scans the QR with Google Pay, PhonePe, Paytm or BHIM,
   **Then** each app recognises it and shows the site's UPI ID and payee name, in the light and the dark theme. The QR
   never carries an amount.
5. **Given** any device, **When** the Donor presses Copy next to the UPI ID, **Then** the UPI ID is on the clipboard and
   a polite "Copied" confirmation is announced; without the clipboard the UPI ID stays selectable text.
6. **Given** the Hindi page, **When** the card shows, **Then** every label is in Hindi, and the note sent to the UPI app
   is the configured note.
7. **Given** no UPI ID is set in Site settings, **When** a page with the card is shown, **Then** the card is not rendered
   on the public site, and the CMS preview shows the Editor a notice that the UPI ID is missing.

---

### User Story 2 - Visitors understand the site's goals and progress (Priority: P1)

The Donate page tells the story: why the platform is free, what has been done, what is in progress and what is planned
(Timeline / Goals block), and how close each funding goal is (Impact / goal progress block: goal title, target amount,
current amount entered by an Editor, progress bar and percentage). An About page introduces the teachers (Instructor
spotlight block) and partners and supporters (Logo / partner strip block).

**Why this priority**: people give when they understand the goal; the About page builds the trust the donation needs.

**Independent Test**: seed the Donate and About pages, open `/donate`, `/about`, `/hi/donate`, `/hi/about`, and check
each block in every theme and both languages in the block gallery.

**Acceptance Scenarios**:

1. **Given** a goal of ₹50,000 with ₹12,500 raised, **When** the page renders, **Then** the bar is 25 % full, the amounts
   are shown in Indian format (₹12,500 of ₹50,000) and the percentage is readable by screen readers, not shown by colour
   alone.
2. **Given** the current amount exceeds the target, **When** the page renders, **Then** the bar is full and the text says
   the goal is reached (the percentage may exceed 100 %).
3. **Given** a Timeline with done, in-progress and planned items, **When** it renders vertically or horizontally,
   **Then** each item shows its status as icon and text.
4. **Given** an Instructor spotlight set to "single", **When** it renders, **Then** one instructor shows large with photo,
   name, title and bio; set to "grid", **Then** the chosen instructors (or all, in their sort order) show as cards. In
   Hindi, the Hindi instructor translation is used where it exists.
5. **Given** a partner strip with logos, **When** it renders, **Then** logos appear greyscale and turn to colour on hover
   or keyboard focus (always in colour for users who prefer reduced motion or on touch screens is acceptable), every logo
   has alt text, and a logo with a link opens the partner's site in a new tab.
6. **Given** a fresh site, **When** the seed runs, **Then** "About" (`/about`) and "Our goals & donate" (`/donate`) pages
   exist with a starting composition the Editor can edit or copy, and the header and footer link to them.

---

### User Story 3 - A Donor tells the site about a donation (Priority: P2)

After paying, a Donor can press "I donated — tell us" and fill a short optional form: amount, name, message, and a tick
box "Show my name and message on the supporters wall". Every field is optional. The Donor sees a thank-you. Nothing is
asked that the site does not need (no email, no phone).

**Why this priority**: it lets the team thank donors and show support publicly, but paying works without it.

**Independent Test**: submit the form as a Visitor and as a signed-in Learner, with and without each field, then find the
report in the admin.

**Acceptance Scenarios**:

1. **Given** the form, **When** the Donor submits ₹500, "Asha" and a message with the wall box ticked, **Then** a report
   is saved with amount 500 rupees, the name, the message, the wall choice, the time and the page's campaign source
   (UTM) if any, and a thank-you appears.
2. **Given** an empty form, **When** it is submitted, **Then** it is accepted (an anonymous "someone donated" report).
3. **Given** an amount of 0, a negative number, more than two decimals or more than ₹10,00,000, **When** submitted,
   **Then** a clear field error is shown.
4. **Given** someone submits many reports quickly or a bot fills hidden fields, **When** limits are exceeded, **Then**
   further reports are refused with a friendly "try again later" message and nothing is saved.

---

### User Story 4 - An Admin reviews reports and runs the supporters wall (Priority: P2)

An Admin opens "Donations" in the CMS admin, sees reports newest first with amount, name, message, wall choice and
status, matches them against the bank statement, and marks a report as verified (optionally correcting the amount), and
approves an opted-in report for the wall (or removes it again). Editors can place a Supporters wall block that lists
the approved reports. Nothing written by a Donor reaches the public site without an Admin's approval.

**Why this priority**: public thanks encourage giving, but the wall is public text written by anyone, so it needs control.

**Independent Test**: create reports in each state, review them in the admin as Admin and as Content Editor, then look at
a page with the wall block.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they open Donations, **Then** they can filter by verified / unverified / waiting for wall
   approval / on wall, mark a report verified, and approve it for or remove it from the wall; each change is recorded in
   the audit log with who and when.
2. **Given** a Content Editor, Reviewer or any non-Admin, **When** they try to open Donations, **Then** access is denied.
3. **Given** an opted-in report not yet approved, **When** the wall renders, **Then** it does not appear.
4. **Given** a report that is approved for the wall, **When** the wall renders, **Then** it shows the name (or nothing if no name was
   given) and message and the month, never the amount, email or any account detail, newest first, at most the number the
   Editor chose.
5. **Given** an Admin approves or removes a report, **When** the wall is next shown, **Then** the change is visible within
   one minute.
6. **Given** a report whose Donor did not tick "show on wall" or gave no name, **When** an Admin views it, **Then** it
   cannot be approved for the wall.

---

### User Story 5 - A gentle donation prompt on home and course pages (Priority: P3)

The home page's default composition ends with a compact donation card (appeal, "Pay with UPI app" on phones, link to the
Donate page), and each course page shows a small "Support free learning" card after the course content, linking to the
Donate page.

**Why this priority**: it widens reach, but it must never slow the pages or nag.

**Independent Test**: open home and a course page on a phone and a computer; check the card, its links, and that home JS,
LCP and CLS stay within budget.

**Acceptance Scenarios**:

1. **Given** the home page, **When** it loads, **Then** the compact card appears near the bottom with no QR code and adds
   no script to the page.
2. **Given** a course page, **When** it loads, **Then** a short "Support free learning" card links to `/donate` (or
   `/hi/donate`).
3. **Given** no UPI ID is set, **When** these pages load, **Then** the compact card still links to the Donate page but shows
   no pay button.

---

### Edge Cases

- UPI ID with unusual but valid characters (dots, hyphens, digits): the link and QR encode it so every app reads it
  exactly; the payee name and note with spaces, `&` or Hindi text are encoded safely.
- Phone with no UPI app installed: pressing the pay button does nothing harmful; the QR, Copy and a short hint ("No UPI
  app? Scan the QR from another phone or copy the UPI ID") remain.
- In-app browsers (WhatsApp, Instagram, Facebook): the pay button still tries to open the UPI app; Copy remains a fallback.
- Dark theme: the QR is always dark modules on a light square with a quiet zone so it scans.
- The UPI ID changes in Site settings: every card, QR and link shows the new ID after the site refreshes (same rule as
  other Site settings changes).
- Goal with target 0 or missing current amount: the block refuses to save (target must be > 0; current ≥ 0).
- Instructor removed or unpublished after being chosen in a spotlight: it is skipped; an empty spotlight renders nothing.
- Partner logo without alt text: cannot be saved.
- Donation form message with a link or blocked word: saved, flagged for the Admin in the list, and never shown unless
  an Admin approves it.
- iOS detection fails or the device is an iPad in desktop mode: the generic "Pay with UPI app" button and the QR are
  still shown, so payment is never blocked.
- Very long names or messages: limited (name ≤ 60, message ≤ 280 characters).
- Hindi page whose source is English only: blocks fall back to English with the existing fallback notice.

## Requirements *(mandatory)*

### Functional Requirements

**UPI payment**
- **FR-001**: The UPI ID, payee name, payment note and the "Prefill amounts in payment links" switch (default off) MUST
  be set by an Admin in Site settings (UPI ID already exists; the others are added). Only Super Admin and Admin can
  change them.
- **FR-002**: The site MUST build one standard UPI payment link from those settings (payee UPI ID, payee name, currency
  INR, note, optional amount) and use the same link for the button and the QR, so they never disagree.
- **FR-003**: On phones the card MUST show a pay control that opens a UPI app: one "Pay with UPI app" button (system
  chooser) by default, and on iOS buttons for Google Pay, PhonePe, Paytm and "Other UPI app" instead. The page MUST work
  (generic button, QR, Copy) if iOS detection does not run. On computers the pay control MAY be hidden and the QR shown
  prominently.
- **FR-004**: The QR MUST be generated by the site from the payment link (no third-party QR service), be rendered without
  scripts, keep enough size, contrast and quiet zone to scan from a phone at arm's length, and have a text alternative.
- **FR-005**: The card MUST offer the UPI ID as text with a Copy button that announces success to screen readers.
- **FR-006**: The card MUST show 0–6 Editor-chosen suggested amounts (whole rupees). With prefilling on, each amount is
  a pay control that passes the amount; with it off, the amounts are text hints and no link or QR carries an amount.
- **FR-007**: When no UPI ID is set, the full card MUST not render publicly and the compact card MUST render without a pay
  control.

**Blocks**
- **FR-008**: Block #24 UPI donation card MUST offer `full` (appeal, amounts, pay button, QR, UPI ID, "I donated" link) and
  `compact` (appeal, pay button on phones, link to Donate page; no QR) variants, plus the shared block options.
- **FR-009**: Block #25 Impact / goal progress MUST hold 1–4 goals, each with title, optional description, target and
  current amount (rupees, entered by the Editor), and show an accessible progress bar, both amounts in Indian number
  format and the percentage.
- **FR-010**: Block #11 Timeline / Goals (built in slice 002) MUST be checked against this spec and reused unchanged
  unless a gap is found.
- **FR-011**: Block #9 Instructor spotlight MUST offer `single` (one chosen instructor, large) and `grid` (chosen
  instructors, or all in sort order, up to 12) variants, using the instructor's localized name, title, photo and bio, and
  never exposing the linked staff account.
- **FR-012**: Block #30 Logo / partner strip MUST hold 2–24 logos, each with an image, required alt text and an optional
  link, shown greyscale and turning to colour on hover and keyboard focus.
- **FR-013**: A Supporters wall block MUST list wall-eligible donation reports (name if given, message, month), newest
  first, with an Editor-chosen limit (6–60) and an optional heading; it renders nothing when empty.
- **FR-014**: All new blocks MUST render on the server with no client components, work in every block theme and both
  languages, and appear in the block gallery.

**Donation reports**
- **FR-015**: Anyone MUST be able to submit a donation report with all-optional amount (₹1–₹10,00,000, up to 2 decimals),
  name (≤ 60), message (≤ 280) and "show on wall" (default off); the report stores the time and the UTM source, medium
  and campaign the Donor arrived with, and no email, phone, IP address or account link.
- **FR-016**: Report submission MUST be protected against abuse with per-client rate limits and a bot trap, consistent
  with the site's other public forms.
- **FR-017**: Only Admin and Super Admin MUST be able to list, filter, verify (with optional corrected amount), approve
  for or remove from the wall, and delete reports; every change is audited. Reports whose message contains a link or a
  blocked word (the site's existing profanity list) are flagged in the list.
- **FR-018**: A report MUST appear on the wall only when the Donor opted in, gave a name, and an Admin approved it for the
  wall; approval can be withdrawn at any time.
- **FR-019**: The wall MUST refresh within one minute of an Admin change.

**Pages and navigation**
- **FR-020**: The seed MUST create "About" (`/about`) and "Our goals & donate" (`/donate`) pages with starting
  compositions (Donate: heading, goal progress, UPI card, timeline, supporters wall, FAQ; About: hero/heading, rich text,
  instructor spotlight, partner strip, CTA), in English with Hindi translations, idempotently.
- **FR-021**: The header's Donate link and the footer's About link MUST point to these pages in the current language.
- **FR-022**: The default home composition MUST end with the compact UPI card (before the FAQ), and each course page
  MUST show a small "Support free learning" card linking to the Donate page.
- **FR-023**: All new strings MUST exist in English and Hindi.

### Key Entities

- **Site settings (extended)**: adds the UPI payee name and payment note next to the existing UPI ID.
- **Donation report** (`DonationIntent`): optional amount (paise), name, message, show-on-wall choice, UTM source /
  medium / campaign, created and updated time, verified flag with who verified and when, wall
  approval with who approved and when, flagged (link or blocked word). Not linked to an account.
- **Instructor** (existing): name, title, photo, bio, sort order, per-language translation.
- **Blocks**: UPI donation card, Impact / goal progress, Instructor spotlight, Logo / partner strip, Supporters wall
  (new); Timeline / Goals (existing).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a real Android phone and a real iPhone, each with at least one UPI app, the pay control opens a UPI app
  on its payment screen showing the site's UPI ID in 2 of 2 devices (the acceptance criterion); on the iPhone, every
  per-app button for an installed app opens that app.
- **SC-002**: The Donate page QR is recognised by at least 3 UPI apps (from Google Pay, PhonePe, Paytm, BHIM) in both
  themes, at 100 % zoom on a laptop screen, on the first scan.
- **SC-003**: A Donor can go from opening the Donate page to a UPI app's payment screen in at most 2 taps on a phone.
- **SC-004**: Home JS stays within the 150 KB budget, and home and Donate pages keep LCP ≤ 2.0 s and CLS ≤ 0.1 in CI.
- **SC-005**: A report submission takes the Donor under 30 seconds and confirms in under 1 second.
- **SC-006**: No public response or page ever contains a donor's amount on the wall, an email, or an account detail
  (checked by automated tests).
- **SC-007**: All new blocks pass the automated accessibility checks and AA contrast in every theme and both languages.

## Assumptions

- No payment gateway (constitution): the site cannot confirm payments; "verified" means an Admin matched a report to the
  bank statement by hand.
- Goal "current" amounts are entered by Editors, not computed from reports (reports are unconfirmed and optional).
- The supporters wall never shows amounts; donors who give no name do not appear on the wall.
- Reports are not linked to accounts, so they are not part of a user's data export or account deletion.
- Tax receipts (80G) are out of scope; the Donate page text is the Editor's responsibility.
- Admin email notification of new reports is out of scope; Admins check the Donations list.
- "Goals" is a section of the Donate page (`/donate` = "Our goals & donate", docs/05), not a separate route.
- Real-device checks (SC-001, SC-002) are done once during wrap-up by the owner on their Android phone and iPhone, via
  the temporary public tunnel, and recorded in `validation.md`, like slice 008's external checks. Automated tests
  cover the link format and decode the QR back to the same link.

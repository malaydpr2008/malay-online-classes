# Feature Specification: Public Redesign & Home Page (Slice 016)

**Feature Branch**: `016-public-redesign-home`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Slice 016 · Public redesign & home page. The public website's redesign uses the Mantine UI
library (owner, 2026-11-15); the slice starts by measuring Mantine's cost on the home page and proposes a new budget and
an ADR for the owner to approve. Owner, 2026-11-27: the home page introduces the partner institute, Shreeji Tutorials;
the site keeps its name and domain. Scope: the Mantine measurement and ADR; the home page composition (Shreeji
Tutorials band, hero secondary button, header and Menu link); donations visible but small (compact strip, header and
footer links, one line at the end of a course); address and opening hours in Site settings next to WhatsApp.
Acceptance: the new home page passes /ui-review in en and hi, and CI holds the budgets (home JS, LCP, CLS).
Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 016, `docs/05-information-architecture.md`
§ Global navigation, § Home page, `docs/07-institute.md` § The institute: Shreeji Tutorials, `docs/06-cms-blocks.md`
blocks 3, 5, 9, 23, 24, `specs/009-donations-goals-about/contracts/blocks.md` § #24)

## Clarifications

### Session 2026-11-27

- Q: Until `/institute` (slice 017) is published, what do "See Shreeji Tutorials", "Visit Shreeji Tutorials" and the
  navigation link do? → A: They are hidden, and appear on their own once a live page exists at `/institute`; until
  then the band keeps "WhatsApp us" only.
- Q: If the Owner approves the UI library during this slice, does this slice restyle the home page with it? → A: No.
  This slice measures and proposes the decision record only; the home page ships with today's components, and
  adoption starts in a later slice.
- Q: Are Site settings' existing contact fields the institute's, or does the institute get its own? → A: A separate
  "Partner institute" set in Site settings (name, WhatsApp, phone, address, opening hours); the site's own contact
  fields stay for online-class questions.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor / Learner:** anyone on the public site, signed in or not. Most home-page visitors come for the free courses.
- **Parent or student:** a Visitor from in or around Dungarpur looking for English tuition or art, animation and game
  development classes.
- **Editor:** a Content Editor or Admin who composes pages from blocks in the CMS.
- **Admin:** sets contact details and other Site settings.
- **Owner:** approves the redesign's library and budget decision.

"Shreeji Tutorials" is the partner institute of Malay Online Classes (`docs/07-institute.md`). Its own page,
`/institute`, is built in slice 017; this slice introduces it on the home page and in the navigation.

### User Story 1 - A Visitor meets Shreeji Tutorials on the home page and contacts it (Priority: P1)

Scrolling the home page past the featured free courses, a Visitor reaches a band, visibly different from the course
rows, labelled "Our partner institute". It names Shreeji Tutorials, says in one line what is taught in person in
Dungarpur, says when new batches start, shows three proof numbers and the two teachers, and offers two actions: see the
institute, and message it on WhatsApp. "WhatsApp us" opens a WhatsApp chat with the institute's number and a ready
message that names Shreeji Tutorials, in the page's language.

**Why this priority**: it is the owner's main request for the home page, and the band is the only way the institute is
introduced until its own page exists.

**Independent Test**: with the default home composition and the institute's WhatsApp number in Site settings, open the
home page in English and Hindi on a phone and on a computer, find the band, read its contents, and press "WhatsApp us".

**Acceptance Scenarios**:

1. **Given** the default home composition, **When** a Visitor scrolls past the featured courses, **Then** the next
   section is the Shreeji Tutorials band with: the label "Our partner institute", the name Shreeji Tutorials (as text
   until a logo is uploaded), one line on what is taught in Dungarpur, "New batches from April 2027", three numbers
   (25 years of teaching · over 1,000 students · 100% results), a card for Padmja Dixit (English, Class 9 to 12 and
   college) and one for Malay Dixit (art, animation and game development), and the buttons "See Shreeji Tutorials" and
   "WhatsApp us".
2. **Given** a phone with WhatsApp installed, **When** the Visitor presses "WhatsApp us", **Then** WhatsApp opens a
   chat with the number from Site settings and a prefilled message naming Shreeji Tutorials; **Given** a computer,
   **Then** WhatsApp Web (or the desktop app) opens the same chat.
3. **Given** the Hindi home page, **When** the band shows, **Then** every word in it is Hindi, the prefilled WhatsApp
   message is Hindi, and the numbers read correctly.
4. **Given** a phone 360 px wide, **When** the band shows, **Then** its parts stack in one column, the three numbers sit
   in one row, nothing scrolls sideways, and every button is at least 44 px tall.
5. **Given** an Editor opens the home page in the CMS, **When** they change the band's wording, numbers, teachers or
   buttons and publish, **Then** the public home page shows the change; nothing in the band is fixed in code.
6. **Given** no institute WhatsApp number is set in Site settings, **When** the home page renders, **Then** the
   "WhatsApp us" button is not shown (never a broken link).

---

### User Story 2 - An Admin keeps the institute's contact details in one place (Priority: P1)

The Admin enters the institute's WhatsApp number, phone, address and opening hours once in Site settings. Every place
that shows them (the band's WhatsApp button, the footer contact, later the Shreeji Tutorials page) reads them from
there, in English and Hindi.

**Why this priority**: the WhatsApp button and footer cannot be right without it, and the brief forbids hard-coded
numbers.

**Independent Test**: set the number, address and opening hours in Site settings, check the home band and the footer
in both languages, change the hours, and see every place update.

**Acceptance Scenarios**:

1. **Given** Site settings, **When** the Admin opens the "Partner institute" section, **Then** they find the
   institute's name, WhatsApp number, phone, address and opening hours together, with help text for each format, apart
   from the site's own contact fields.
2. **Given** opening hours of 10 am to 8 pm on chosen days, **When** the footer shows them, **Then** English reads in a
   12-hour format (for example "10 am – 8 pm, Mon–Sat") and Hindi reads in Hindi, from the same stored values.
3. **Given** the Admin changes the WhatsApp number or hours and saves, **When** a Visitor next loads any page, **Then**
   the new values show within 1 minute.
4. **Given** an invalid number (letters, missing country code), **When** the Admin saves, **Then** the form refuses it
   with a message, as it does today.

---

### User Story 3 - Visitors find Shreeji Tutorials from anywhere on the site (Priority: P2)

The header link "Institute" becomes "Shreeji Tutorials". On phones, Shreeji Tutorials and Donate sit at the top of the
Menu; the bottom tab bar is unchanged. The home hero keeps "Browse free courses" as its main button, and its second
button becomes "Visit Shreeji Tutorials".

**Why this priority**: navigation is how returning Visitors find the institute, but the band alone already introduces it.

**Independent Test**: on a computer and a phone, in both languages, follow each link and check its label and target.

**Acceptance Scenarios**:

1. **Given** any public page on a computer, **When** the Visitor reads the header, **Then** it shows "Shreeji
   Tutorials" where "Institute" was, and pressing it goes to the institute's page.
2. **Given** a phone, **When** the Visitor opens the Menu, **Then** Shreeji Tutorials and Donate are its first entries;
   the bottom tab bar still shows Home, Courses, Answers, My Learning, Menu.
3. **Given** the home hero, **When** it renders, **Then** its main button is "Browse free courses" and its second
   button is "Visit Shreeji Tutorials", and the hero's headline is still the first large thing drawn.
4. **Given** the institute page (slice 017) is not published yet, **When** a Visitor would follow "See Shreeji
   Tutorials", "Visit Shreeji Tutorials" or the navigation link, **Then** those three links are not shown (the band
   keeps "WhatsApp us"), so no Visitor reaches a "not found" page.
5. **Given** a live page is then published at `/institute`, **When** any public page next renders (within 1 minute of
   publishing), **Then** the three links appear without an Editor touching the home page or the navigation.

---

### User Story 4 - Donations are easy to find but never in the way (Priority: P2)

A Visitor who wants to support the free courses finds a way to donate on every page (header, footer, phone Menu), a
slim "Support us" strip near the end of the home page, and one quiet line at the end of a course. Nothing pops up, and
the strip is small.

**Why this priority**: the owner asked for donations to be visible, accessible and not too big; it changes placement
of things that exist, not how giving works.

**Independent Test**: on a phone and a computer, in both languages, find Donate from the home page, a course page, a
lesson and the Menu; measure the strip's height against a row of course cards; finish the last lesson of a course.

**Acceptance Scenarios**:

1. **Given** the default home composition, **When** a Visitor scrolls to just before the FAQ, **Then** a "Support us"
   strip shows a one-line appeal, a way to pay with a UPI app on phones, and a link to the Donate page; it shows no QR
   code and no amounts, and is no taller than a row of course cards at the same screen width.
2. **Given** the page of a course's last lesson, **When** the Visitor reaches its end, **Then** one line, "Liked this
   course? Support free classes", links to the Donate page; course pages keep slice 009's small support card.
3. **Given** any public page, **When** the Visitor looks for Donate, **Then** it is in the header (computer), at the top
   of the Menu (phone) and in the footer, and reached in at most two taps.
4. **Given** any page, **When** it loads or the Visitor scrolls, **Then** no donation dialog, pop-up or banner covers
   the content.
5. **Given** no UPI ID is set, **When** the strip renders, **Then** it shows the appeal and the Donate page link only,
   as the compact card does today.

---

### User Story 5 - The Owner decides on the redesign library with measured numbers (Priority: P2)

Before the chosen UI library (Mantine) enters the public site, the Owner gets a written decision record with measured
costs on the home page: bytes of script and style it adds, its effect on load time and layout shift, and options for
adopting it within or beside the budget. The Owner approves or changes the proposal; nothing is added to the live site
before that.

**Why this priority**: the brief says the slice starts with it, and every later redesign slice depends on the answer;
it delivers no Visitor-facing change by itself.

**Independent Test**: read the decision record; check that every number in it came from a repeatable measurement on a
production build, and that the live web app has no new library dependency.

**Acceptance Scenarios**:

1. **Given** a production build of the home page with and without the library's provider and base styles, **When** the
   measurement runs, **Then** the record states the added first-load script bytes, added style bytes, the load-time
   (LCP) and layout-shift (CLS) difference, each with the method and the run count.
2. **Given** the measurements, **When** the record is written, **Then** it compares at least three adoption options
   (for example: on every page; only on interactive routes; styles only, no script on the home page) against the
   150 KB home budget, recommends one, and proposes the budget that goes with it.
3. **Given** the record is proposed, **When** the slice is merged, **Then** the web app's dependencies and pages are
   unchanged by the experiment, and the record's status is "Proposed" until the Owner approves.
4. **Given** the Owner approves the record during this slice, **When** the slice is merged, **Then** the home page
   still uses today's components; adoption is the scope of a later slice.

---

### Edge Cases

- A teacher card without a photo shows a tidy no-photo layout (initials or no image), never a broken image or a stock
  placeholder.
- The institute's logo is not uploaded yet: the name shows as text in the site's type.
- The Hindi home page has not been translated yet: the existing English fallback notice applies; the band never mixes
  languages inside one sentence.
- JavaScript is off or fails: every link and the WhatsApp button still work as plain links.
- A signed-in Learner sees "Continue learning" above the featured courses; the band's position relative to the courses
  does not change.
- The announcement bar is empty or expired: nothing shows and nothing shifts.
- WhatsApp is not installed on a phone: the link falls back to WhatsApp's web page, which offers to open or install it.
- Large text size (reader text size or browser zoom 200%): band text wraps, numbers stay readable, nothing overlaps.
- Dark theme: the band and strip keep AA contrast.
- An Editor removes the band or the strip from the home page: the page still renders and nothing else depends on them.

## Requirements *(mandatory)*

### Functional Requirements

**Home page composition**
- **FR-001**: The default home composition MUST be, in order: announcement bar (optional), hero, trust stats,
  "Continue learning" (signed-in only), featured courses, Shreeji Tutorials band, subjects and learning paths, latest
  video answers, instructor spotlight and testimonials, "Support us" strip, FAQ (`docs/05` § Home page).
- **FR-002**: The band MUST show the label "Our partner institute", the institute's name (an uploaded logo when one
  exists, otherwise the name as text), one line on what is taught, the next-batch line, up to three proof numbers, up to
  two teacher cards (name, subject, who they teach, optional photo), and up to two buttons.
- **FR-003**: Every word, number, teacher and button in the band MUST be editable by an Editor in the CMS, in English and
  Hindi; the owner's facts (25 years, over 1,000 students, 100% results, April 2027, the two teachers) are content,
  not code.
- **FR-004**: The band MUST look clearly different from the course rows (a distinct section theme) and keep AA contrast
  in light and dark themes.
- **FR-005**: The band SHOULD be composed from existing blocks (heading, stats, instructor spotlight, call to action);
  a dedicated block is allowed only if the design cannot be met that way, and then follows the one-block-one-component
  rule.
- **FR-006**: The hero's main button MUST stay "Browse free courses"; its second button MUST read "Visit Shreeji
  Tutorials" and lead to the institute's page (see FR-013).

**WhatsApp and contact details**
- **FR-007**: A "WhatsApp us" button MUST open a chat with the institute's WhatsApp number from Site settings and a
  prefilled message in the page's language; the number MUST NOT be typed into pages or code.
- **FR-008**: When no WhatsApp number is set, every WhatsApp button MUST be hidden.
- **FR-009**: The admin's settings area MUST gain a separate "Partner institute" record: name and address (translated
  into Hindi like other site content), WhatsApp number (digits with country code, validated like the existing field),
  phone and opening hours (opening time, closing time, open days), shared by both languages; the web MUST format the
  hours per language from the stored values.
- **FR-010**: The footer MUST show the partner institute's name, address, opening hours, phone and WhatsApp, each only
  when set, beside the site's own contact, which stays as it is.
- **FR-011**: A change to these settings MUST reach every public page within 1 minute of saving.
- **FR-012**: The site's existing contact fields (WhatsApp, phone, address, email) MUST keep their current meaning and
  places; the band and every institute link MUST use the partner-institute set only.

**Navigation**
- **FR-013**: The header link "Institute" MUST read "Shreeji Tutorials" in English and its Hindi equivalent, and lead to
  `/institute`. While no live page exists at `/institute`, it, the hero's second button and the band's "See Shreeji
  Tutorials" button MUST be hidden, and MUST appear within 1 minute of that page being published.
- **FR-014**: On phones, the Menu MUST list Shreeji Tutorials and Donate first; the bottom tab bar MUST stay unchanged.

**Donations**
- **FR-015**: The home "Support us" strip MUST use the compact donation card as built in slice 009 (appeal, pay link on
  touch devices, "Ways to give" link; no QR, no amounts) and be no taller than a row of course cards at the same width.
- **FR-016**: Course and masterclass pages MUST keep the support card added in slice 009; the page of a course's last
  lesson MUST end with one line, "Liked this course? Support free classes", linking to `/donate`, in both languages.
- **FR-017**: Donate MUST stay reachable from the header, the phone Menu and the footer on every public page.
- **FR-018**: The site MUST NOT show donation pop-ups, dialogs or overlays.
- **FR-019**: The institute's page MUST NOT carry donation sections beyond the shared footer link (applies to slice 017;
  recorded here so 017 inherits it).

**Library decision**
- **FR-020**: The slice MUST measure, on a production build of the home page, the cost of adding the chosen UI
  library's provider and base styles: added first-load script bytes, added style bytes, LCP and CLS difference, with a
  repeatable method.
- **FR-021**: The slice MUST deliver a decision record (ADR) with status "Proposed" that compares at least three
  adoption options, recommends one and proposes the matching home budget.
- **FR-022**: The live web app MUST NOT gain the library as a dependency in this slice, even if the Owner approves the
  record before it ends; adoption is a later slice.

**Quality**
- **FR-023**: Every new or changed UI string MUST exist in English and Hindi.
- **FR-024**: The home page MUST keep first-load script at or below 150 KB, LCP at or below 2.0 s and CLS at or below
  0.1 as measured by CI; the band and strip MUST add no client-side script to the home page beyond the shared shell
  script.
- **FR-025**: Seeds and production setup MUST NOT invent claims: the band's facts are the owner's (`docs/07`), and
  photos of children appear only with a guardian's recorded consent.

### Key Entities *(include if feature involves data)*

- **Site settings (site contact):** unchanged: the site's own email, WhatsApp, phone and address.
- **Partner institute (settings area):** new, one record per language: name, address and WhatsApp message (translated),
  WhatsApp number (digits with country code), phone, opening time, closing time, open days (shared by both languages).
- **Home page:** a CMS page whose body is a list of blocks; the default composition is set by the CMS seed and the
  production setup.
- **Teacher (instructor):** an existing translatable record with name, photo, short bio and subject, used by the
  instructor spotlight block; Padmja Dixit and Malay Dixit are added as records.
- **Library decision record:** an ADR in `docs/adr/` with measurements, options, recommendation, proposed budget and
  status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a 360 × 740 px phone, the Shreeji Tutorials band starts within the first 5 screen heights of the home
  page for a Visitor who is not signed in.
- **SC-002**: From the band, a Visitor opens a WhatsApp chat with the institute, message prefilled, in 1 tap on Android,
  iPhone and a computer.
- **SC-003**: The home page keeps first-load script at or below 150 KB, LCP at or below 2.0 s and CLS at or below 0.1
  in CI, in English and Hindi.
- **SC-004**: The "Support us" strip is no taller than one row of course cards at 360 px and 1280 px widths, and Donate
  is reachable in at most 2 taps from any public page.
- **SC-005**: An Admin changes the opening hours once and every page shows the new hours within 1 minute.
- **SC-006**: The Owner receives a decision record whose every number can be reproduced by one documented command, and
  records a decision on it.
- **SC-007**: The home page passes `/ui-review` in English and Hindi, and the translation check reports no missing
  strings.

## Assumptions

- The site keeps the Malay Online Classes name, logo, domain and design tokens; only the home composition, navigation
  labels, footer contact and donation placement change.
- The institute's page `/institute` and its sections are slice 017; program cards, the enquiry form and live batches
  are slice 011.
- Opening days are entered by the Admin; the owner has given 10 am to 8 pm, days to be confirmed.
- Numbers show in Western digits in both languages, as elsewhere on the site.
- Teacher photos and the institute logo arrive later; the band works without them.
- The production server's deploy gate and the CI budgets are the measurement of record; local Windows or Linux numbers
  are advisory.
- Analytics for WhatsApp taps are out of scope (page analytics are on the roadmap's "Later" list).

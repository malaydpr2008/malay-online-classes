# Feature Specification: Shreeji Tutorials Page (Slice 017)

**Feature Branch**: `017-institute-page`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Slice 017 · Shreeji Tutorials page (`/institute`): hero, achievements, teachers, programs as
CMS content, results and testimonials, galleries with a student-work filter and the films showcase, upcoming batches,
FAQ, block 28 (Contact & map, map on tap), `/institute/gallery`. Content comes from the owner (logo, photos with
consent); sections without content stay hidden. Depends on 016a. Blocks 26–27 and live program data stay in 011.
Acceptance: a parent on a phone finds the teachers, programs, address and WhatsApp in under a minute, in en and hi;
the page passes /ui-review. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 017,
`docs/05-information-architecture.md` § Shreeji Tutorials page and § Global navigation, `docs/07-institute.md` § The
institute: Shreeji Tutorials, `docs/06-cms-blocks.md` blocks 1, 5, 9, 10, 11, 13, 14, 20, 28)

## Clarifications

### Session 2026-12-04

- Q: In the "Visit us" box, what happens when a parent taps the map control? → A: A "Get directions" link that opens
  the phone's maps app (Google Maps) at the institute; no map is drawn on our page, no new third-party origin.
- Q: Who switches the page on in production? → A: The Owner signs the page off at wrap-up (dev site, en + hi);
  production's site setup then publishes it once, in English and Hindi. After that first publish the setup never
  touches it again; the Owner can still edit or unpublish it in the CMS.
- Q: Where does "Get directions" point? → A: To the exact pin once an Editor enters one in the Partner institute
  record; until then, to a Google Maps search for the record's address. Absent only when there is neither.
- Q: Production's home page predates the Shreeji Tutorials band; may the setup replace it with the current default?
  → A: Yes. Nobody has edited it (owner, 2026-12-04). The rule: the setup upgrades a home page that no person ever
  saved; a home page a person saved is left alone.
- Q: Which number does "Call" use? → A: The same number as WhatsApp, +91 94687 39118 (owner, 2026-12-04).

## User Scenarios & Testing *(mandatory)*

Actors: **Parent / student** (a Visitor, usually on a phone, often reading Hindi), **Editor** (fills and publishes the
page in the CMS), **Owner** (supplies the facts, logo, photos and films, and decides when the page goes live).

### User Story 1 - A parent finds the teachers, programs, address and WhatsApp in under a minute (Priority: P1)

A parent in Dungarpur hears about Shreeji Tutorials, opens `/institute` (from the home band, the Menu or a shared
link) on a phone and, without hunting, learns who teaches, what is taught, where the institute is and how to message
it. They tap "WhatsApp us" and their WhatsApp opens with a greeting already typed.

**Why this priority**: this is the slice's acceptance test and the reason the page exists: enquiries come by
WhatsApp and phone until slice 011.

**Independent Test**: publish the default page, open it on a phone-sized screen in English and in Hindi, and time a
first-time reader finding the four facts; tap every WhatsApp entry point.

**Acceptance Scenarios**:

1. **Given** the published page, **When** a Visitor opens `/institute` on a phone, **Then** the first screen shows the
   institute's name, "Our partner institute", "Dungarpur, Rajasthan", what is taught, "New batches from April 2027"
   and a "WhatsApp us" button.
2. **Given** the page, **When** the Visitor scrolls, **Then** the sections appear in this order: hero, achievements,
   teachers, programs, results and testimonials, galleries, upcoming, FAQ, visit us; a section with nothing real to
   show is absent (no empty heading, no placeholder, no gap).
3. **Given** the teachers section, **Then** it shows Padmja Dixit (English, Class 9 to 12 and college) and Malay Dixit
   (art, animation and game development).
4. **Given** the programs section, **Then** it shows five programs in two groups, "English" (School English, College
   English) and "Art, Animation and Game Development" (Sketching, painting and colour theory; Basic animation; Game
   development, full pipeline), each with its teacher, who it is for where the owner has confirmed it (Class 9 to 12,
   college) and an "Ask on WhatsApp" action; ages, timings and fees appear only once the owner has confirmed them.
5. **Given** the visit-us section, **Then** it shows the address, the opening hours (times only while the days are
   unconfirmed), a "WhatsApp us" button and directions to the institute.
6. **Given** a phone-sized screen anywhere on `/institute` or `/institute/gallery`, **Then** a round WhatsApp button
   floats above the tab bar without covering the tab bar or page content at the end of the page; it never appears on
   other pages.
7. **Given** `/hi/institute`, **Then** every section reads in Hindi (the Hindi texts are the owner-reviewed drafts),
   and the WhatsApp greeting is the Hindi one.
8. **Given** the Partner institute record has no WhatsApp number, **Then** every WhatsApp button and the floating
   button are absent rather than broken.

---

### User Story 2 - The page goes live made only of real facts, after the Owner's sign-off (Priority: P1)

Before this slice `/institute` is an empty draft and every link to it is hidden. The site's setup fills the page with
a default composition built only from the owner's facts (docs/07), in English and Hindi. The Owner reviews it on the
dev site at wrap-up and signs it off; production's setup then publishes it once, and the home band button, the
header/Menu link and the hero's secondary button appear by themselves. Later changes are made in the CMS.

**Why this priority**: without content, the page cannot go live; seeds must never invent claims.

**Independent Test**: run the site setup on a fresh database, check the page is live in both languages and the links
that 016 kept hidden now appear; edit or unpublish it in the CMS, run the setup again and check nothing changed.

**Acceptance Scenarios**:

1. **Given** a site whose `/institute` has never been published (fresh, or production still holding 016's empty
   draft), **When** the setup runs (dev and production), **Then** `/institute` is filled with the default composition
   and published in English, with its Hindi translation published too.
2. **Given** the page has been published once (by the setup or an Editor), **When** the setup runs again, **Then**
   the page is left untouched, even if an Editor has since unpublished it; a "reset to default composition" stays
   an explicit dev-only option (like the home page's).
3. **Given** the default composition, **Then** it contains no photo, logo, testimonial, result year, fee, timing,
   age or film the owner has not supplied, and no "coming soon" placeholder.
4. **Given** the page is published, **Then** the home band's "See Shreeji Tutorials", the hero's "Visit
   Shreeji Tutorials" and the header/Menu link appear within the site's normal publish refresh; unpublishing hides
   them again.

---

### User Story 3 - Galleries and films show the institute's work, with students' privacy protected (Priority: P2)

When the owner supplies photos and films, an Editor adds them: institute photos, student work (each piece labelled
with its program) and Malay Dixit's films. The page shows a gallery section with three tabs (Institute, Student work
with a program filter, Films by Malay Dixit). Films play only when tapped. "See full gallery" leads to
`/institute/gallery`, which holds the complete collections.

**Why this priority**: valuable proof of quality, but the owner has not sent photos yet; the page goes live
without it.

**Independent Test**: add sample photos (dev/CI only), student work in two programs and a film; check tabs, filter,
tap-to-play, the full gallery page and the consent rule.

**Acceptance Scenarios**:

1. **Given** only some collections have items, **Then** only those tabs show; with one collection there are no tabs,
   and with none the whole section (and the "See full gallery" link) is absent.
2. **Given** student work in several programs, **When** the Visitor picks a program in the filter, **Then** only that
   program's pieces show; "All" shows every piece; the filter works by keyboard and screen reader.
3. **Given** a film, **Then** the page shows its poster and title, and the video player or YouTube loads only after
   the Visitor taps play.
4. **Given** an Editor adds a photo marked as showing students, **When** they try to publish, **Then** publishing is
   refused until they confirm that a guardian's consent is recorded for it.
5. **Given** `/institute/gallery`, **Then** it shows every item of each collection (the `/institute` section shows a
   selection), has its own title and description, and works in both languages; it is hidden while `/institute` is
   unpublished.
6. **Given** a photo, **Then** it has alt text in both languages (fallback to English with the site's normal notice),
   loads in a modern format sized to the screen, and below-the-fold photos load lazily.

---

### User Story 4 - The visit-us section helps a parent reach the institute (Priority: P2)

At the end of the page a "Visit us" block (block 28, Contact & map) shows the address, opening hours, "WhatsApp us",
"Call" (when a phone number is set) and "Get directions", which opens the phone's maps app at the institute. The
page itself never loads a map.

**Why this priority**: the address alone is often not enough in a small town; a map or directions convert a parent
into a visit.

**Independent Test**: open the section, check that no map service is contacted, then check "Get directions" points
at the institute's location.

**Acceptance Scenarios**:

1. **Given** the section, **Then** address, hours and buttons come from the Partner institute record in the page's
   language; changing the record changes the page after the normal refresh, with no page edit.
2. **Given** the page loads, **Then** no map service is contacted at all (the directions link is an ordinary link).
3. **Given** the Visitor taps "Get directions", **Then** the phone's maps app (or Google Maps in a new tab on a
   computer) opens at the institute's location with directions available; no map is embedded in our page.
4. **Given** the record has no pin, **Then** "Get directions" opens a maps search for the address; with neither pin
   nor address it is absent.
5. **Given** the block is also usable on other CMS pages (e.g. `/contact`), **Then** it behaves the same there.

---

### User Story 5 - Search engines and shares present the institute correctly (Priority: P3)

When `/institute` is shared on WhatsApp or found on Google, it shows the institute's name, a description and a
preview image, and search engines understand it as a local educational organisation with an address, hours and
contact.

**Why this priority**: helps parents who search for tuition in Dungarpur; the sharing machinery exists (slice 008).

**Independent Test**: fetch the page's metadata and structured data in both languages; validate the structured data.

**Acceptance Scenarios**:

1. **Given** the published page, **Then** its metadata (title, description, canonical, hreflang only where both
   languages exist, preview image from the API) follows the site's rules.
2. **Given** the page, **Then** it carries structured data describing the institute (name, address, opening hours,
   contact, teachers) and one FAQ structured-data block from its FAQ section.
3. **Given** the page and `/institute/gallery` are published, **Then** both are in the sitemap; while unpublished,
   neither is.

---

### Edge Cases

- The Partner institute record lacks hours, address or phone: the matching lines and buttons are absent, never "—".
- The Hindi translation is missing or out of date: Hindi visitors get the English page with the site's existing
  fallback notice.
- The Owner removes a teacher or program: the remaining cards rebalance without empty slots.
- A gallery has one item: no carousel controls, no filter.
- Student work with no program label: shown under "All" only, never under a wrong program.
- A film whose video is unavailable (YouTube removed, library video failed): it is left out, not shown broken.
- The page is published before the logo arrives: the hero uses the text wordmark (as the home band does).
- On a computer, "Get directions" opens Google Maps in a new tab with a visible "opens in a new tab" hint.
- Phone in landscape or a very small screen (320 px): the floating WhatsApp button never hides a button or the tab bar.
- A Visitor with JavaScript off: every section, link and button still works; tabs fall back to stacked sections and
  the filter to showing all work.
- `/institute/gallery` is opened while `/institute` is a draft: not found.

## Requirements *(mandatory)*

### Functional Requirements

**Page and composition**

- **FR-001**: `/institute` (and `/hi/institute`) MUST render the institute page's sections in the order of docs/05:
  hero, achievements, teachers, programs, results and testimonials, galleries, upcoming, FAQ, visit us.
- **FR-002**: Any section with no real content MUST render nothing (no heading, no space, no placeholder).
- **FR-003**: The site setup (dev seeds and production setup alike) MUST fill the existing draft with a default
  composition in English plus a Hindi translation, using only the owner's facts recorded in docs/07, and publish both
  when the page has never been published; once it has been published (by anyone), the setup MUST leave it alone,
  including when an Editor has unpublished it. Only an explicit reset option (never used by the setup) puts it back to the default.
- **FR-004**: The hero MUST show "Our partner institute", the name (logo when supplied, otherwise the text wordmark),
  "Dungarpur, Rajasthan", what is taught, "New batches from April 2027", "WhatsApp us" and, when a phone number is
  set, "Call".
- **FR-005**: The achievements section MUST show 25 years of teaching, over 1,000 students and 100% results; a
  results-by-year timeline appears only when an Editor adds years.
- **FR-006**: The teachers section MUST show both teachers with their subjects; photos appear only when supplied.
- **FR-007**: The programs section MUST show the five programs of docs/07 in two groups, each with name, teacher,
  audience where confirmed and an "Ask on WhatsApp" action; unconfirmed details (ages, timings, fees) MUST NOT appear. These are
  editable CMS content, replaced by live program cards in slice 011.
- **FR-008**: The results-and-testimonials section MUST show only testimonials the owner supplied (with the person's
  permission); none means no section.
- **FR-009**: The upcoming section MUST announce the April 2027 batches; demo classes and workshops appear only when
  an Editor adds them.
- **FR-010**: The FAQ MUST contain only answers backed by docs/07 facts (what is taught, where, when batches start,
  how to enquire); questions with unconfirmed answers (fees, ages, days) are answered "Ask us on WhatsApp" or left
  out.
- **FR-011**: The page MUST NOT show donation blocks (the shared footer link stays).

- **FR-003a**: The site setup MUST upgrade the home page (en + hi) to the current default composition when no person
  has ever saved it, and MUST leave a home page a person saved untouched.

**Contact and WhatsApp**

- **FR-012**: Every address, hours, phone and WhatsApp shown on the page MUST come from the translated Partner
  institute record; WhatsApp links MUST be produced by the server, never assembled by the web.
- **FR-013**: A round floating WhatsApp button MUST appear above the phone tab bar on `/institute` and
  `/institute/gallery` only, MUST have an accessible name, and MUST be absent when there is no WhatsApp number.
- **FR-014**: The Contact & map block (#28) MUST show address, hours, WhatsApp, Call (when set) and a "Get
  directions" link (built by the server from the record's location) that opens the maps app; the page MUST NOT embed
  a map or load any map service, and the security policy gains no new origin. The block MUST be placeable on any CMS
  page.
- **FR-015**: The Partner institute record MUST gain an optional map pin (one place, synchronised across languages).
  "Get directions" points at the pin when set, otherwise at a maps search for the address; with neither it is absent.
- **FR-015a**: The site setup MUST set the Partner institute's phone to +91 94687 39118 where it is empty, and leave
  any value an Editor entered.

**Galleries and films**

- **FR-016**: Editors MUST be able to maintain three collections: Institute photos, Student work (each piece with an
  optional program label) and Films by Malay Dixit (library videos or YouTube).
- **FR-017**: The `/institute` gallery section MUST show one tab per non-empty collection (no tabs for one, nothing
  for none), a program filter on Student work when it spans two or more programs, and "See full gallery".
- **FR-018**: Films MUST load their player only after a tap; unavailable videos are left out.
- **FR-019**: `/institute/gallery` MUST exist as a page under `/institute`, show the complete collections with the
  same tabs and filter, and be hidden while `/institute` or itself is unpublished.
- **FR-020**: Each photo MUST have alt text; a photo marked as showing students MUST NOT be publishable until the
  Editor confirms a guardian's consent is recorded for it; the confirmation is kept with the photo.

**Quality, SEO, performance**

- **FR-021**: All page chrome strings (labels, filter, button names) MUST exist in English and Hindi.
- **FR-022**: Tabs, filter, "Get directions" and film play MUST work by keyboard and screen reader, and the page MUST pass
  the automated accessibility scan in en/hi × light/dark; without JavaScript all content stays reachable.
- **FR-023**: The page MUST use the shared component kit and design tokens only, and pass `/ui-review`.
- **FR-024**: Metadata, preview image, hreflang and sitemap entries MUST follow the site's sharing rules (slice 008);
  the page MUST carry institute structured data (educational organisation with address, hours, contact, teachers)
  and at most one FAQ structured-data block.
- **FR-025**: The slice MUST NOT add JavaScript to pages other than `/institute` and `/institute/gallery` beyond
  small shell-script handlers, and MUST keep the existing budgets (home JS, LCP, CLS) green in CI.

### Key Entities *(include if feature involves data)*

- **Institute page** (exists): the `/institute` CMS page; gains its default composition and may have one child, the
  gallery page.
- **Institute gallery page** (new): `/institute/gallery`, the full collections.
- **Partner institute** (exists, slice 016): translated contact record; gains a map location.
- **Gallery item** (extended): photo, caption, alt text, optional program label, "shows students" flag and the
  consent confirmation.
- **Film**: a library video or YouTube link shown in the Films collection (existing video records, no new storage).
- **Contact & map block (#28)** (new): presentation of the Partner institute record on a CMS page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a moderated check, first-time readers on a phone find the teachers, the programs, the address and
  the WhatsApp button in under 60 seconds, in English and in Hindi (owner check at wrap-up).
- **SC-002**: The first screen on a phone shows the name, location, what is taught and a WhatsApp button without
  scrolling.
- **SC-003**: `/institute` loads its largest content in ≤ 2.0 s and shifts layout ≤ 0.1 under the CI throttling; the
  home page's JavaScript budget is unchanged (≤ 150 KB).
- **SC-004**: Zero map requests ever, and zero video or other third-party requests before a Visitor taps play.
- **SC-005**: Zero automated accessibility violations on `/institute` and `/institute/gallery` in en/hi × light/dark.
- **SC-006**: The default composition contains zero claims absent from docs/07 (checked by a test listing its texts).
- **SC-007**: The page passes `/ui-review` and the owner signs it off (dev site, en + hi) before the slice merges,
  since merging makes it live.

## Assumptions

- Merging this slice makes the page live in production once the site setup runs there. Production's deploys do not
  run it today (plan research R9), so the wrap-up asks the server agent to run it after each deploy (coordination
  request R29) or once by hand. The Owner's sign-off at wrap-up is therefore the go-live decision.
- Owner facts are those in docs/07 (2026-11-27). Open owner questions (opening days, what "100% results" covers,
  ages and tools for the art courses, whether fees are public, the Hindi spelling of the name) do not block the
  slice: affected details stay hidden or are worded neutrally until answered.
- Student work is labelled by choosing one of the five programs (a fixed list with en/hi names, not linked records),
  since programs become records only in slice 011.
- Guardian consent itself is collected offline by the institute; the CMS records the Editor's confirmation, not the
  consent form (the consent records of slice 011 replace this later).
- The site's existing video library and YouTube playback (slice 004) serve the films; no new video pipeline.
- The phone number for "Call" is +91 94687 39118, the same as WhatsApp (owner, 2026-12-04). The setup fills it in
  the Partner institute record only where the phone is still empty (never overwriting an Editor's value), so "Call"
  also appears in the shared footer, as slice 016 designed.
- Blocks 26 (live program cards), 27 (enquiry form) and `/institute/programs/{p}` remain in slice 011.

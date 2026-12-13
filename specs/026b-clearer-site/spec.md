# Feature Specification: A clearer site, a menu in groups (Slice 026b)

**Feature Branch**: `026b-clearer-site` (this branch also carries the draft of 026e, the Scriptures section)

**Created**: 2026-12-13

**Status**: Approved (owner, 2026-12-13: "Start 026b"); plan and tasks ready, building waits for the owner's go ("stop just before implementation", same day)

**Input**: owner, 2026-12-13: "Our site have very bad ux and accessbility. We need to research on it and improve it. We also
include a scripture section and start with bhagwat geeta in it. Now out heafer starts flooding so we should start making
categories and expose relavent things under category. I want you to decide if we should use a subheader too?"

026b was kept for "the screens the owner finds hard" (`docs/08-slice-roadmap.md` § 026a). The owner's message names the
public site as a whole, so this is that step, for the public side. The Scriptures section itself is slice 026e
(`specs/026e-scriptures/spec.md`); this slice makes the menu room for it.

**Who uses it**: visitors and learners, mostly on phones (360 px), many not technical, some with weak eyes; Hindi must be as
good as English. Institute people reach their work through the same menus (026a).

**Not in this slice**: the Scriptures pages (026e); the institute's work screens (done in 026a; anything the owner still
finds hard there joins this slice as its own delivery once named); new content (courses, answers, articles are the
owner's to publish).

## What the review found (2026-12-13)

Walk of the live site (home, `/hi`, `/courses`, `/answers`, `/blog`) and of the code. Ranked by how many people it hurts.
Details and what was ruled out are in `research.md`.

1. **The main sections look empty, with no word of why.** `/courses` shows a sort box and "Apply filters" and then
   nothing: no course, no "first courses are coming" line (the catalog shows results only after a filter is applied, and
   the CMS intro above it is empty). `/answers` says "0 answers". The blog has one article ("Intro"). The header sends
   people first to these pages, so a first visit feels broken.
2. **The menu is a flat row that is already full.** Courses, Answers, Blog, Shreeji Tutorials, Donate: five of the six
   places the CMS allows. Scriptures would take the last one, and nothing groups related things (Courses and Answers are
   both learning; Blog and Scriptures are both reading; the institute's Register, Gallery and work area hide behind one
   link).
3. **Small letters where it matters most.** The phone tab bar labels are 11 px (Hindi matras are hard to read at that
   size); header links and the footer are 14 to 15 px; the theme switch is three 40 px icons with no words.
4. **Things that look like links but are not.** The footer's "Follow us" shows WhatsApp, Facebook and YouTube as plain words
   until the accounts are filled in the CMS. The blog's category chip reads "Religion1" (name and count run together, and
   the count has no word).
5. **Hindi wording is uneven.** The same feature is "जवाब" in the menu and "वीडियो उत्तर" in the preview text; blog
   categories stay in English on Hindi pages ("Religion"); some words are heavy for everyday readers ("सुव्यवस्थित",
   "निःशुल्क"); "नए बैच अप्रैल 2027 से" reads back to front.
6. **Comfort settings are scattered.** Text size exists only inside the lesson reader; the theme switch sits in the header
   though few people need it daily.

Already good and kept: skip link, `lang` on every page, a Devanagari font, AA contrast enforced by a test, reduced motion,
real buttons and links, 44 px targets in most places, the native `<dialog>` phone Menu.

## Decision: no site-wide subheader

**A second menu row is not added.** On phones, where most people are, the header shows no links at all (the tab bar and
Menu do the work), so a second row would only take about 48 px of a 640 px screen that already gives 64 px to the header and
64 px to the tab bar. On computers, four groups fit in one row in both languages. A row that repeats on every page also
adds a second place to look.

**Instead, a section bar where a section has pages of its own**: inside Shreeji Tutorials (About, Programs, Gallery,
Register, My Shreeji Tutorials) and inside Scriptures (the book, its chapters), a short row of links sits under the page
title, scrolls with the page, and wraps onto two lines on a phone instead of scrolling sideways (as 026a does).

## The menu in groups

| Group (English / Hindi) | Opens | Notes |
|---|---|---|
| **Learn** / **सीखें** | Courses · Learning paths · Answers (video answers) | Answers keeps one Hindi name: "जवाब" everywhere |
| **Read** / **पढ़ें** | Scriptures (Bhagavad Gita) · Blog | Scriptures appears when 026e is live |
| **Shreeji Tutorials** | About Shreeji Tutorials · Register (while open) · Gallery · My Shreeji Tutorials (signed in) | brand name stays in Latin letters (026c) |
| **Donate** / **सहयोग करें** | a plain link, at the end | unchanged place in the footer |

Search, language, and the picture menu (or Sign in) stay at the right. The theme switch moves into the Menu and the
picture menu, next to a new site-wide **Text size** setting.

**Phone tab bar**: Home · Courses · Scriptures · My Learning · Menu (Scriptures takes Answers' place once 026e is live;
Answers stays one tap away under Learn in the Menu and on the Courses page). Labels go from 11 px to at least 13 px.

**Phone Menu**: the same groups as headed lists (Learn, Read, Shreeji Tutorials, Support us), then "Settings": language, text
size, theme.

## User Scenarios & Testing *(mandatory)*

### User Story 1 · Find things by group (Priority: P1)
A visitor on a computer opens **Learn**, **Read** or **Shreeji Tutorials** and sees the pages inside it; on a phone the Menu
shows the same groups with headings.

**Acceptance Scenarios**:
1. **Given** a computer at 1024 px, **When** the visitor clicks or presses Enter on "Learn", **Then** a panel lists Courses,
   Learning paths and Answers; Esc or a click outside closes it and focus returns to "Learn".
2. **Given** the panel is open, **When** the visitor tabs, **Then** focus moves through its links in order and leaves the
   panel after the last one.
3. **Given** a Hindi page at 1024 px, **Then** the whole header fits on one line without cutting any word.
4. **Given** a phone, **When** the Menu opens, **Then** it shows the group headings and their links, then Settings.
5. **Given** the CMS menu lists Courses, Answers, Blog, Shreeji Tutorials and Donate, **Then** the header shows Learn,
   Read, Shreeji Tutorials and Donate.

### User Story 2 · No empty doors (Priority: P1)
A section with nothing published does not look broken.

**Acceptance Scenarios**:
1. **Given** no live course, **When** a visitor opens `/courses`, **Then** they read a short message that the first courses
   are coming, with links to what does exist (for example Shreeji Tutorials or the blog).
2. **Given** live courses, **When** a visitor opens `/courses` with no filter, **Then** they see the courses straight away.
3. **Given** answers, paths or blog with nothing published, **Then** its link stays out of the menus until something is
   published (the page itself still opens).

### User Story 3 · Readable for weak eyes (Priority: P1)
**Acceptance Scenarios**:
1. **Given** the phone tab bar, **Then** its labels are at least 13 px in both languages.
2. **Given** header links, group panels and the footer, **Then** their text is at least 16 px.
3. **Given** the Menu's Text size setting, **When** a reader picks Large, **Then** every page's text grows (not only lessons),
   the choice is kept in that browser, and no page scrolls sideways at 360 px.
4. **Given** text zoomed to 200 % in the browser, **Then** no content or control is lost (WCAG 1.4.4, 1.4.10).

### User Story 4 · Only real links (Priority: P2)
**Acceptance Scenarios**:
1. **Given** no social accounts in the CMS, **Then** the footer shows no "Follow us" list (no plain words that look like links).
2. **Given** a blog category chip, **Then** a screen reader hears "Religion, 1 article" (the count has a word).

### User Story 5 · Hindi as good as English (Priority: P2)
**Acceptance Scenarios**:
1. **Given** a Hindi page, **Then** every menu word and category name is Hindi (brand names excepted).
2. **Given** the owner's reading of the Hindi menu, home page and section pages on a phone, **Then** every word they mark
   is changed before the slice closes.

### Edge Cases
- A group with one link left (others not live) shows as a plain link, not a one-item panel.
- A link the CMS points to a draft page hides itself, as today.
- Keyboard users with no mouse: panels open on Enter or Space, never on hover alone.
- A screen reader hears each group as a button that says whether it is open (`aria-expanded`).
- The home page JS budget (150 KB) must hold: panels use the native popover the account menu already uses, no new library.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: The header MUST show the CMS links in groups: Learn (courses, learning paths, answers) and Read (scriptures,
  blog), the rest as plain links in CMS order. Groups are fixed in code; the CMS keeps choosing the links and their labels
  (no model change). A group with one link left shows as a plain link.
- **FR-002**: Group panels MUST open by click, Enter or Space, close by Esc, click outside or choosing a link, and return
  focus to their button.
- **FR-003**: The phone Menu MUST show the same groups with headings, then Settings (language, text size, theme).
- **FR-004**: No site-wide second menu row; sections with pages of their own (Shreeji Tutorials, Scriptures) MUST show a
  section bar under the page title that wraps on phones.
- **FR-005**: Sections with nothing published (learning paths, answers, blog) MUST stay out of the menus; their pages MUST
  say what is coming and offer links to what exists. Courses always stays (the site's core; its page explains itself).
- **FR-006**: `/courses` with no filter MUST list the live courses.
- **FR-007**: Tab bar labels at least 13 px; header, panels and footer text at least 16 px.
- **FR-008**: A site-wide Text size setting (Normal, Large, Larger) MUST apply before first paint on every page.
- **FR-009**: The footer MUST show social links only when they are set.
- **FR-010**: Counts on chips MUST carry a word for screen readers.
- **FR-011**: Every new or changed text MUST exist in English and Hindi, and blog categories MUST be translatable.

### Key Entities
- **Navigation menu** (existing, per language): items become either a link or a group (name, links).
- **Reader text size** (existing in lessons): becomes site-wide.

## Success Criteria *(mandatory)*

### Measurable Outcomes
- **SC-001**: Axe finds no serious or critical issue on home, courses, answers, blog, institute and the open menus, in both
  languages (E2E).
- **SC-002**: At 360 px nothing scrolls sideways, with text size Larger.
- **SC-003**: From any page a visitor reaches any section in at most 2 clicks or taps.
- **SC-004**: Home JS stays within 150 KB; LCP within 2.0 s; CLS within 0.1 (CI, as today).
- **SC-005**: The owner reads the Hindi menu and home page on a phone and has nothing left to mark.

## Assumptions
- Group names "Learn / सीखें" and "Read / पढ़ें" are short enough for both languages; the owner may rename them in the CMS.
- Donate stays a top link (it is a goal of the site), not inside a group.
- Learning paths show in Learn only once one is published (FR-005).

## Dependencies
- 026c (names under `/institute`), done. 026e adds Scriptures to Read and the tab bar.

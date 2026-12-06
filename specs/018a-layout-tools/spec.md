# Feature Specification: Layout tools for editors (Slice 018a)

**Feature Branch**: `018a-layout-tools`

**Created**: 2026-12-06

**Status**: Draft

**Input**: User description: "Slice 018a · Layout tools for editors. Owner, 2026-12-05: editors get more design freedom
inside the design system, for every page (the blog included), instead of a free-form page builder. Scope: Section block
(#38: themed band, set grid layouts of nested blocks), Saved block (#39: reusable snippet, edit once), button styles and
sizes for every link button, card styles for grid blocks; `/dev/blocks` and `/dev/ui` show every option. Acceptance: an
editor builds a new landing page from these blocks without code; AA contrast and the budgets hold; every option renders
in en/hi, light and dark. Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 018a,
`docs/06-cms-blocks.md` § Planned layout tools and § Shared block options, `docs/04-roles-permissions.md`)

## Clarifications

### Session 2026-12-06

- Q: Should a change to a saved block wait for a Reviewer, like page changes? → A: Yes, review like pages: Content
  Editors save drafts and submit; Reviewer, Admin or Super Admin publish (FR-014).
- Q: Should blog articles get the Section block? → A: Yes, kept inside the article's text column; its columns stack
  sooner there (FR-003, FR-028).
- Q: Which blocks can go inside a Section's columns? → A: Nearly all: every page block except page-level ones (Hero,
  Announcement, Continue learning), Section itself and Columns; wide blocks fit their column (FR-006). A Section in an
  article offers the article block set instead (follows from the article answer).
- Q: Should the slice add a standalone Button row block? → A: Yes, block #40: 1–3 buttons, aligned start, centre or
  end, on pages, in sections, in Columns and in articles (FR-019).

## User Scenarios & Testing *(mandatory)*

Actors: **Editor** (Content Editor: builds and edits pages, submits them for review), **Writer** (writes blog
articles), **Reviewer** (Reviewer, Admin or Super Admin: approves and publishes), **Reader** (a Visitor or a Learner,
often on a phone, reading English or Hindi, in light or dark), **Owner** (decides what the site says).

The principle throughout: editors **choose and arrange**; the design system decides the look. No free colours, fonts,
font sizes or spacing values exist anywhere in these tools.

### User Story 1 - An editor lays out a section as a grid (Priority: P1)

An editor building a page adds a **Section**: a full-width band with one of the site's themes (default, muted, brand,
accent, dark, gradient) and, if they want, a background photo. Inside it they pick a layout (one column, two halves,
two-thirds + one-third, one-third + two-thirds, three thirds, four quarters) and fill each column with blocks: a heading
and text on the left, an image or a feature list on the right, buttons below. They choose how the columns line up
vertically (top, centre, bottom). On a phone the columns stack in order.

**Why this priority**: this is the tool that lets a page look designed rather than a list of full-width blocks. Most of
a landing page is sections.

**Independent Test**: in the CMS, add a Section with each layout and each theme, place blocks in its columns, preview
and publish; open the page in en/hi, light/dark, on a phone and a desktop.

**Acceptance Scenarios**:

1. **Given** a page, **When** the editor adds a Section and picks the "⅔ + ⅓" layout, **Then** the editor form shows
   exactly two column areas, and the published page shows them side by side at two-thirds and one-third width on a
   desktop and stacked (first column first) on a phone.
2. **Given** a Section with the "brand" theme and a background photo, **When** the page renders, **Then** the photo
   fills the band behind a theme-coloured overlay, and every text and button inside meets AA contrast whatever the
   photo looks like (very light, very dark or busy).
3. **Given** a Section with vertical alignment "centre", **When** one column is taller than the other, **Then** the
   shorter column sits centred against it on a desktop.
4. **Given** a layout with N columns, **When** the editor saves with a different number of filled column areas than
   the layout has, **Then** extra areas are refused with a clear message (an empty column is allowed and leaves its
   space empty on a desktop, nothing on a phone).
5. **Given** the editor tries to put a Section inside a Section, **Then** it is not offered (sections don't nest).
6. **Given** a Section, **When** the page renders, **Then** it adds no JavaScript to the page and no layout shift as
   images load.

---

### User Story 2 - An editor styles buttons and cards from fixed choices (Priority: P1)

Wherever an editor places a button (hero, CTA banner, image + text, the new button row), they choose its **style**
(solid, outline, ghost, link), its **size** (small, medium, large) and, optionally, an **icon** from a short fixed list
(for example arrow, download, play, WhatsApp, phone). Wherever blocks show a grid of cards (feature grid, testimonials,
instructor spotlight grid, goal progress, supporters wall), they choose a **card style**: plain, outlined or elevated.
Existing pages keep exactly the look they have today until someone changes these choices.

**Why this priority**: buttons and cards are on every landing page; fixed choices give variety without breaking AA or
the design.

**Independent Test**: open an existing page before and after the change (no visual difference); then change a hero's
buttons to every style × size × icon and a feature grid to each card style; check en/hi, light/dark and keyboard focus.

**Acceptance Scenarios**:

1. **Given** existing content made before this slice, **When** the new version is deployed, **Then** every existing
   "primary" button renders as solid with the arrow icon, every "secondary" button as outline, both at their current
   size, and every grid block keeps its current card look (screenshots before and after match).
2. **Given** a button, **When** the editor picks any style, size and icon, **Then** the button meets AA contrast in
   every section theme, light and dark, keeps a visible keyboard focus ring and a touch target that meets WCAG 2.2 AA
   (at least 24 px; medium and large buttons are at least 44 px tall).
3. **Given** an icon chosen for a button, **Then** the icon is decorative (the label is the accessible name), and
   arrows turn the right way and sit after the label; other icons sit before it.
4. **Given** a grid block, **When** the editor picks "plain", "outlined" or "elevated", **Then** every card in that
   block takes that style; the style never changes the cards' content or order.
5. **Given** the button row block, **When** an editor places one to three buttons, **Then** they render in one row
   (wrapping on a phone), aligned left, centre or right as the editor chose.

---

### User Story 3 - An editor saves a block once and uses it on many pages (Priority: P2)

An editor composes a promotion once (for example the "Enrol at Shreeji Tutorials" banner or a donation call to action)
as a **Saved block**, and places it on many pages with a chooser. When the promotion changes, they edit the saved block
once, it goes through the same review as a page, and every page that uses it shows the new version within seconds. The
saved block has English and Hindi text like any page; Hindi readers see the Hindi version or, if there is none yet, the
English one.

**Why this priority**: removes repeated editing and keeps promotions consistent; it builds on Story 1 and 2.

**Independent Test**: create a saved block, place it on two pages and one article, publish; change its text and
publish the change; reload the three pages; translate it to Hindi and check `/hi/...`.

**Acceptance Scenarios**:

1. **Given** a saved block placed on three pages, **When** an approved change to it is published, **Then** all three
   pages show the new version within 10 seconds, without republishing the pages.
2. **Given** a saved block, **When** an editor opens it, **Then** they see the pages and articles that use it before
   changing or deleting it; deleting one that is in use asks for confirmation and names those pages.
3. **Given** a page that uses a saved block which is later deleted or never published, **When** the page renders,
   **Then** that spot shows nothing (no error, no empty frame), and the rest of the page renders normally.
4. **Given** a saved block with an English and a Hindi version, **When** a Hindi reader opens a page using it, **Then**
   they see the Hindi version; **Given** no Hindi version, **Then** they see the English version.
5. **Given** a Content Editor changes a saved block, **When** they save, **Then** the change does not reach the site
   until a Reviewer approves and publishes it (the same rule as pages).
6. **Given** a saved block, **Then** it cannot contain another saved block.

---

### User Story 4 - An editor builds a whole landing page without code (Priority: P2)

The editor creates a new campaign page (for example "Summer art classes") from the block library alone: a hero, three
or four sections in different layouts and themes, a feature grid with outlined cards, a testimonial wall, a saved
promotion and a closing CTA band; then they preview it on phone and desktop sizes and send it for review. Nobody
writes code, and the page meets the site's speed, accessibility and bilingual rules.

**Why this priority**: this is the slice's acceptance; it proves the tools together.

**Independent Test**: build the sample landing page in the CMS (the dev seed provides one as a reference), publish it in
en and hi, and run the automated accessibility and budget checks on it.

**Acceptance Scenarios**:

1. **Given** the block library, **When** an editor composes a landing page using sections in at least four layouts,
   three themes, a background photo, buttons in three styles, two card styles and one saved block, **Then** the page
   publishes and renders in en and hi, light and dark, with no accessibility violations found by the automated check.
2. **Given** the sample landing page, **Then** its first-load JavaScript is no larger than a page made of the same
   content without the new tools, and the home page budget is unchanged.

---

### User Story 5 - The team previews every option before using it (Priority: P3)

The Owner, editors and developers open the block gallery (`/dev/blocks`) and the component preview (`/dev/ui`) in
development and CI builds and see every new option: each Section layout, theme, alignment and background, each button
style × size × icon, each card style, and the saved block, in English and Hindi, light and dark.

**Why this priority**: it is how options are reviewed and how the automated accessibility check covers them.

**Independent Test**: open both preview pages in en/hi, light/dark; the automated accessibility run covers them.

**Acceptance Scenarios**:

1. **Given** a dev or CI build, **When** someone opens `/dev/blocks`, **Then** every Section layout, theme, vertical
   alignment and the background-photo variant appear, plus the button row and a saved block.
2. **Given** `/dev/ui`, **Then** every button style × size (with and without an icon) and every card style appear.
3. **Given** a production build, **Then** neither preview page exists.

### Edge Cases

- A Section with no blocks in any column renders nothing (no empty band), like other blocks with nothing to show.
- A column whose only block renders nothing (for example an article list while the blog is a draft) collapses on a phone
  and keeps its grid space on a desktop.
- A background photo that fails to load or is missing: the band shows the theme colour alone; text stays readable.
- A Section with a background photo but the "default" theme: the overlay uses the default theme's background, so text
  still meets AA.
- A Section inside a Columns block (#33), or Columns inside a Section: Columns is not offered inside a Section, and
  Section is not offered inside Columns.
- A saved block that holds a Section, placed in a Section column: not allowed (refused when the page is saved, with a
  message naming the saved block); if the saved block is changed into a Section later, that placement renders nothing
  and the saved block's "used on" list shows the page.
- A saved block that is a draft (never published): it can be chosen, and it renders on the site only once published;
  page previews show its latest draft.
- A Hindi page with a saved block that has only an English version: the English version shows (no fallback notice for
  a block).
- A Hindi label longer than the English one: buttons wrap their text rather than overflow; cards in a row keep equal
  heights.
- Four-quarter layout with a wide block (a course carousel or a gallery) in one quarter: the block fits its column
  (scrolls or wraps within it) instead of overflowing.
- A small button in a dense row on a phone: its target stays at least 24 px with spacing (WCAG 2.2 AA); editors are
  told in the help text that medium or large suits phones better.
- A link-style button next to body text: it stays distinguishable from a plain text link (underline style), and it is
  still announced as a link, not a button.
- Lessons and course "about" text: none of the new tools are offered there (they keep their printable subset).
- An article (blog) with a Section: the section stays within the article's text column (it never covers the table of
  contents), and its columns stack sooner because that column is narrow.

## Requirements *(mandatory)*

### Functional Requirements

**Section (#38)**

- **FR-001**: The block library MUST include a **Section** block: a band with the shared block options (theme,
  spacing, width, anchor, visible on) holding a grid of columns of nested blocks.
- **FR-002**: A Section's layout MUST be one of: 1 · ½ + ½ · ⅔ + ⅓ · ⅓ + ⅔ · ⅓ × 3 · ¼ × 4. The number of column areas
  equals the layout's column count; columns MAY be empty.
- **FR-003**: Columns MUST stack in order on phones and sit side by side from tablet width up. The layout responds to
  the width actually available (so a Section in a narrow place, such as an article column, stacks sooner), and four
  quarters show as two by two at intermediate widths.
- **FR-004**: A Section MUST offer vertical alignment of its columns: top (default), centre, bottom.
- **FR-005**: A Section MUST offer an optional background photo (with alt text or "decorative", as every image). The
  photo is covered by an overlay in the Section theme's own background colour, strong enough that every text and
  control in the Section meets WCAG 2.2 AA over any photo; the overlay strength is fixed by the design system, not by
  the editor.
- **FR-006**: A Section's columns MUST accept the page blocks except page-level ones (Hero, Announcement bar, Continue
  learning), Section itself, Columns (#33) and saved blocks that hold a Section; a Section in a blog article offers the
  article block set (minus Section) instead. Blocks inside a Section keep their
  anchor and visibility options; their theme, spacing and width do not apply (the Section decides those), as for blocks
  inside Columns today.
- **FR-007**: A Section with nothing to show (every column empty, or every block rendering nothing) MUST render nothing.
- **FR-008**: A Section MAY carry an optional heading and intro above its grid (eyebrow, title, subtitle, alignment),
  using the existing heading levels so the page outline stays correct.
- **FR-009**: Columns (#33) MUST keep working unchanged for existing content and stay available where it is today.

**Saved block (#39)**

- **FR-010**: Editors MUST be able to create a **Saved block**: a named, reusable record that holds exactly one
  library block (any block a page body allows except page-level ones and saved blocks), with an internal name for the
  chooser and a description of what it is for.
- **FR-011**: Pages (every page type whose body uses the page block library) and blog articles MUST be able to place a
  saved block with a chooser; the page shows the saved block's current published version.
- **FR-012**: Saved blocks MUST be translatable (English source, Hindi translation through the same translation flow as
  pages); readers see their language's version or, when it is missing, the English one.
- **FR-013**: Publishing, unpublishing or deleting a saved block MUST bring every page that uses it up to date within
  10 seconds, without republishing those pages (the existing site refresh rule).
- **FR-014**: Changes to saved blocks MUST follow the same review rule as pages: a Content Editor saves drafts and
  submits; Reviewer, Admin or Super Admin publish. Writers can place saved blocks in their articles (a draft one renders only once
  published) but cannot create or change saved blocks. Every change is recorded in the audit log with its revision history.
- **FR-015**: A saved block MUST show where it is used (pages and articles) when an editor opens it, and before it is
  deleted.
- **FR-016**: A placement whose saved block is missing, unpublished, or not allowed in that spot MUST render nothing,
  without affecting the rest of the page.

**Buttons**

- **FR-017**: Every button an editor places (hero buttons, CTA banner buttons, image + text button, button row) MUST
  offer style (solid · outline · ghost · link), size (S · M · L) and an optional icon from a fixed list
  (arrow right, external link, download, play, WhatsApp, phone, mail, map pin, calendar, heart, book).
- **FR-018**: Existing button choices MUST convert without visual change: "primary" → solid, large, arrow icon;
  "secondary" → outline, large, no icon. Where a block used another size before, that size is kept.
- **FR-019**: The library MUST include a **Button row** block (#40): one to three buttons with alignment (start,
  centre, end), usable in page bodies, Section columns, Columns and articles.
- **FR-020**: Every style × size × icon combination MUST meet AA contrast (text and non-text) in every theme, light and
  dark, have a visible focus indicator and a target size meeting WCAG 2.2 AA (≥ 24 × 24 px; M and L ≥ 44 px tall);
  icons are hidden from assistive technology; arrows sit after the label, other icons before it (both site languages
  are left-to-right).

**Cards**

- **FR-021**: Feature grid, testimonials (all variants), instructor spotlight (grid), goal progress and supporters wall
  MUST offer a card style: plain (no border, no shadow, content on the band), outlined (border, no shadow), elevated
  (border and soft shadow: today's look and the default).
- **FR-022**: Card styles MUST meet AA in every theme, light and dark; in "plain", card content still keeps its spacing
  and the grid its gaps so items stay distinguishable.

**Everywhere**

- **FR-023**: Every new option MUST be expressed only through the design tokens and the component kit: no colour,
  font, font size or spacing value is editable, and no new colour token is needed unless the plan proves one
  necessary and tested for AA.
- **FR-024**: The new blocks and options MUST render on the server with no client JavaScript and no inline script;
  the home page's first-load JavaScript MUST not grow.
- **FR-025**: The new blocks and options MUST be part of the published API description of page content, so other
  clients (the planned mobile app) can render them; unknown block types are skipped by older clients.
- **FR-026**: Every new editor-facing label and help text in the CMS MUST be clear to a non-technical editor; every
  reader-facing string (if any) MUST exist in English and Hindi.
- **FR-027**: `/dev/blocks` and `/dev/ui` (dev and CI builds only) MUST show every new option (US5), and the automated
  accessibility run MUST cover them in en/hi × light/dark.
- **FR-028**: Lessons and course "about" texts MUST NOT offer Section, Saved block or Button row; blog articles offer
  all three (Section contained in the article column).
- **FR-029**: A development seed MUST provide a sample landing page built only from library blocks (every Section
  layout, several themes, a background photo, every button style, every card style, one saved block), in en and hi,
  as the reference for US4 and for the automated checks; production never gets it.

### Key Entities

- **Section** (block #38): heading (optional), layout, vertical alignment, background image (optional), columns (each
  an ordered list of nested blocks), shared options.
- **Saved block** (snippet, block #39 is its placement): name, purpose note, the one block it holds, language,
  translation link to its other-language version, draft/published state, revisions, where-used list. A placement holds
  only the reference.
- **Button** (shared part): link (page, URL, WhatsApp or Call, as today), style, size, icon.
- **Button row** (block #40): one to three buttons, alignment, shared options.
- **Card style** (option on grid blocks): plain · outlined · elevated.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An editor builds and submits the reference landing page (US4 composition) in the CMS in under 30 minutes
  without developer help, on the first try (Owner walk-through at wrap-up, recorded in validation).
- **SC-002**: 100% of existing pages look the same after deployment: screenshot comparison of the home, `/institute`,
  `/donate`, `/about` and a blog article before and after shows no visual difference.
- **SC-003**: The automated accessibility check finds 0 violations on the sample landing page, `/dev/blocks` and
  `/dev/ui` in en/hi × light/dark; every button style × theme pair meets AA in the contrast test.
- **SC-004**: Budgets hold: home first-load JavaScript ≤ 150 KB and not larger than before this slice; CLS ≤ 0.1 and
  LCP ≤ 2.0 s (throttled) on the home page and on the sample landing page.
- **SC-005**: After a saved block's change is published, 100% of the pages using it show the change within 10 seconds.
- **SC-006**: A page body with sections, saved blocks and button rows is served by the API no slower than 1.2× the same
  content without them (measured on the sample landing page).

## Assumptions

- "Every page (the blog included)" means every page type whose body uses the page block library (standard pages, home,
  institute, donate, Q&A intro, subject and catalog intros) plus blog articles; the blog list pages' intro uses the page
  library already. Lessons and course "about" texts keep their subset.
- The saved block's review rule reuses the site's existing "Review before publishing" workflow; no new role is needed.
- Arrows never need mirroring: both site languages are left-to-right.
- The icon list is fixed in code; adding an icon is a small developer change, not an editor option.
- Columns (#33) is not removed or migrated into Section in this slice; editors may prefer Section for new content.
- The existing visual look is the default for every new option, so the only migration is converting existing button
  choices (FR-018).
- The "landing page template" mentioned in `docs/06-cms-blocks.md` (page templates the admin can clone) is served by the
  sample landing page in dev; a cloneable production template is out of scope.
- Out of scope: free colours, fonts or sizes; custom CSS; animations beyond those the kit has; per-column themes inside
  a Section; drag-and-drop page building beyond the CMS's own block editor; new reader-facing interactivity.

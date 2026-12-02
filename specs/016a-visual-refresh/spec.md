# Feature Specification: Site-wide Visual Refresh (Slice 016a)

**Feature Branch**: `016a-visual-refresh`

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "Slice 016a · Site-wide visual refresh (shadcn/ui). Owner, 2026-12-02: 'a good looking
website look for every page'. Scope: the visual foundation (type scale, spacing, radius, shadows, refined tokens for
light and dark); a shared component kit on our tokens (ADR-0015); applied to every public page: shell (header, tab bar,
Menu, footer), home and CMS blocks, catalog and cards, course, lesson and player chrome, paths, masterclasses, subjects,
Q&A, search, donate, auth and account pages, CMS standard pages, not-found and error pages. Out: the staff workspace,
new features or content, the `/institute` page (slice 017). Acceptance: every public route passes /ui-review in en and
hi, light and dark; CI holds the budgets (home JS, LCP, CLS) and AA contrast. Constraints: see constitution I–IX."
(see `docs/08-slice-roadmap.md` § 016a, `docs/adr/0015-public-ui-library.md`, `docs/05-information-architecture.md`
§ Visual language, § Global navigation, `.claude/skills/ui-review/SKILL.md`)

## Clarifications

### Session 2026-12-02

- Q: How far should the design move from today's colours (navy + saffron, Inter)? → A: Keep the brand and polish it:
  same identity and fonts, refined shades, type sizes, cards, shadows and whitespace.
- Q: When does the Owner review the design during the slice? → A: The Owner approves the design preview first; then
  after each page group (User Stories 2–6) the Owner gets screenshots and a link, and work continues unless they object.
- Q: What style are the empty-state pictures? → A: Simple, original line drawings in the site's navy and saffron, drawn
  in code so they follow light and dark mode; about 6–8 in total.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor / Learner:** anyone on the public site, signed in or not, mostly on a phone, reading English or Hindi.
- **Editor:** composes CMS pages from blocks; sees the new look in previews.
- **Owner:** judges whether the site "looks good" and approves the design direction before it is rolled out.

"Every public page" means every route under the site's public layout in both languages (see Scope below), not the
staff workspace (`/cms-admin/`, `/admin/`).

### User Story 1 - The Owner approves one design language before it reaches the pages (Priority: P1)

Before any page changes, the Owner opens a design preview (a page available in development and CI builds only) that
shows the whole design language in one place: colours, type sizes in English and Hindi, spacing, corner radius,
shadows, and every shared component (buttons, links, cards, badges, fields, alerts, tabs, tables, progress, skeletons,
empty states, dialogs and menus) in light and dark. The Owner can switch language and theme on that page and judge the
look. Pages are restyled only after the Owner approves it; their feedback changes the foundation, not page-by-page
styles.

After each later page group (User Stories 2–6) the Owner receives screenshots of its pages (phone and desktop, English
and Hindi, light and dark) and a link to try them; work continues to the next group unless the Owner objects, and their
changes are made before the slice is wrapped up.

**Why this priority**: "good looking" is a judgement only the Owner can make. Agreeing on one language first avoids
restyling 30 routes twice, and every later story builds on it.

**Independent Test**: open the preview in English and Hindi, light and dark, at phone and desktop widths; every
component appears in all its variants and states (hover, focus, disabled, error), and the contrast test passes for
every colour pair the kit uses.

**Acceptance Scenarios**:

1. **Given** the preview page, **When** the Owner switches between English and Hindi, **Then** every component shows
   text in that language with Devanagari that is neither clipped nor cramped.
2. **Given** the preview page, **When** the theme is dark, **Then** every component is legible and keeps the same
   hierarchy as in light.
3. **Given** a production build, **When** anyone requests the preview page, **Then** it does not exist (not found).
4. **Given** the Owner asks for a change (for example "warmer background", "bigger headings"), **When** it is made,
   **Then** it is made once in the foundation and the preview shows it on every component.

---

### User Story 2 - A Visitor lands on the home page and the site feels premium and consistent (Priority: P1)

A Visitor opens the home page on a phone. The header, the bottom tab bar, the Menu and the footer, and every CMS block
on the page (hero, course rows, the Shreeji Tutorials band, donation strip, FAQ, text and media blocks) share one look:
the same type scale, spacing rhythm, card shape, shadows and button styles. Moving to any other CMS page (About,
Contact, legal pages) keeps that look. The page loads as fast as today and nothing jumps while it loads.

**Why this priority**: the home page and the shell are what every Visitor sees first and on every page; they are also
where the speed budget is tightest.

**Independent Test**: with the default home composition, open `/` and `/hi` and two CMS standard pages at 360 px and
1280 px in light and dark, run `/ui-review` on each, and check the CI budgets.

**Acceptance Scenarios**:

1. **Given** the home page, **When** it loads on a mid-range phone over 4G, **Then** it downloads no more script than
   the current budget allows and the largest element shows within 2.0 s.
2. **Given** the block gallery (every CMS block with sample content), **When** compared side by side, **Then** cards,
   buttons, section headings and section spacing are the same component everywhere they appear.
3. **Given** a block section themed "brand" or "dark", **When** the site theme is light, **Then** the section stays
   legible with AA contrast and its buttons use the same shapes as elsewhere.
4. **Given** the phone layout, **When** the Visitor scrolls to the end of any page, **Then** the bottom tab bar never
   covers content or the footer.

---

### User Story 3 - A Learner browses, studies and tracks progress in the new look (Priority: P2)

A Learner browses the catalog, a subject page and the learning paths, opens a course landing page or a masterclass,
and studies a lesson: the course cards, filters, chapter list, lesson reader, the player's surrounding chrome (title,
tabs, notes, resources, navigation to the next lesson), progress rings and "Continue learning" all use the kit. My
Learning shows the same cards and progress styles.

**Why this priority**: these are the pages Learners spend the most time on, after the first impression.

**Independent Test**: open the catalog (with and without filters), a subject, `/paths` and one path, a course, a
masterclass, a lesson with video and one without, and `/me/learning`, in both languages and themes; run `/ui-review`.

**Acceptance Scenarios**:

1. **Given** a course card anywhere (catalog, home row, subject, path, My Learning, related lists), **When** compared,
   **Then** it is the same card component with the same cover ratio, title, meta line and progress display.
2. **Given** a lesson page on a phone, **When** the Learner scrolls the reader, **Then** the player stays in view as
   today and the reader's text size control still works.
3. **Given** a catalog filter with no matches, **When** the results update, **Then** a designed empty state explains
   it and offers to clear the filters.

---

### User Story 4 - A Visitor asks, searches and donates in the new look (Priority: P2)

A Visitor opens Answers and a Question page, searches from the header dialog and on the results page, opens Donate and
the "I donated" form: lists, the like and discussion areas, the search dialog and results, the UPI card and the form
use the kit's cards, fields, badges and buttons.

**Why this priority**: these pages carry the site's engagement and donations; they are visited less than the learning
pages.

**Independent Test**: open `/answers`, a Question with a discussion, the search dialog and `/search?q=…`, `/donate` on a
phone and on a computer, and `/donate/tell-us`, in both languages and themes; run `/ui-review`.

**Acceptance Scenarios**:

1. **Given** the search dialog, **When** opened from the header, **Then** it uses the kit's dialog style (full screen on
   phones) and keeps today's keyboard behaviour.
2. **Given** a Question below the like threshold, **When** displayed, **Then** no like number is shown (rule unchanged)
   in the new style.
3. **Given** the "I donated" form, **When** a field is invalid, **Then** the error uses the kit's field error style and
   is announced to screen readers.

---

### User Story 5 - A Learner signs in and manages their account in the new look (Priority: P3)

The sign-in, sign-up, verify, reset, callback and error pages, the account pages (profile, security with two-factor
setup, privacy, My questions) and "Suggest a question" use the kit's fields, buttons, alerts and panels, so forms look
the same everywhere.

**Why this priority**: forms are used less often than reading pages, but inconsistent forms are where a site looks
unfinished.

**Independent Test**: walk through sign-up, sign-in, password reset, two-factor setup and the privacy page in both
languages and themes; run `/ui-review` on each route.

**Acceptance Scenarios**:

1. **Given** any form on the site, **When** compared, **Then** labels, inputs, help text, errors and the submit button
   are the same components.
2. **Given** a security change that asks to re-authenticate, **When** the re-auth form shows, **Then** it is styled by
   the kit and the flow works as today.

---

### User Story 6 - Every page has designed loading, empty and error states (Priority: P3)

Wherever content loads after the page (discussions, progress, search results, account data), a skeleton in the shape
of the content shows first. Wherever a list can be empty (My Learning, My questions, search, catalog filters,
discussions), a designed empty state with a small illustration and a next step shows. The not-found and error pages use
the same look and offer a way back.

**Why this priority**: these states complete the "premium" feel but matter only after the main pages are done.

**Independent Test**: with a new account and an empty search, visit each list; force a not-found and a server error;
throttle the network and watch the loading states. Nothing shifts when the content replaces the skeleton.

**Acceptance Scenarios**:

1. **Given** a slow network, **When** a discussion or My Learning loads, **Then** a skeleton of the same size shows
   and the layout does not shift when content arrives.
2. **Given** a non-existent URL in Hindi, **When** opened, **Then** the not-found page is in Hindi, in the new look,
   with links to Home and Courses.

---

### Edge Cases

- A Hindi title or button label much longer than its English one: components wrap without clipping or overflowing at
  360 px; buttons grow in height, never cut text.
- A CMS page with a block theme ("brand", "dark") inside the dark site theme: each nested palette stays AA.
- Reduced motion: all transitions and skeleton shimmer stop.
- JavaScript disabled or still loading: static components (cards, buttons, links, fields, `<details>` sections) look
  finished; only enhanced behaviour waits.
- Windows high-contrast / forced colours: focus rings, borders of fields and buttons remain visible.
- A course without a cover image: the generated cover template appears in the same ratio, so cards keep their height.
- Very long content (a discussion with hundreds of comments, a course with many chapters): the restyle adds no work per
  item that makes these pages slower than today.
- The embedded player document (`/embed/video/…`) opened from a block: its frame styling matches; its controls behave
  as today.
- Text size control on the reader set to the largest size: the reader layout stays readable and nothing overlaps.

## Requirements *(mandatory)*

### Functional Requirements

**Foundation**

- **FR-001**: The site MUST have one visual foundation (colour roles for light and dark and for the "brand" and "dark"
  block themes; type scale for English and Hindi; spacing rhythm on an 8 px grid; corner radii; shadows; motion), kept
  in one place and used by every public page. No page or component may define its own colours, sizes or shadows.
- **FR-002**: The palette MUST keep the brand identity (deep ink navy base, warm saffron accent for calls to action,
  emerald for success and progress, neutral greys) and the fonts; the refresh polishes within them (shades, type sizes,
  card shapes, shadows, whitespace) and introduces no new brand colour; every text and control colour pair MUST
  meet WCAG 2.2 AA contrast in every theme, checked automatically.
- **FR-003**: Hindi text MUST use the Devanagari font with its own line height so that matras and conjuncts are never
  clipped, at every size of the type scale.

**Component kit**

- **FR-004**: The site MUST have one shared component kit covering at least: button (variants for primary, accent,
  outline, ghost, link; sizes; icon-only with a label), card, badge, alert/notice, field (label, input, select,
  textarea, checkbox, radio, switch, help text, error), tabs, table, progress bar, skeleton, empty state, separator,
  avatar, dialog, menu, tooltip or popover where needed.
- **FR-005**: Components that only display content MUST render as finished HTML from the server, so CMS blocks and the
  shell can use them without adding script to the page.
- **FR-006**: Components that need interaction beyond native HTML (dialog, menu) MUST load only on the pages that use
  them, and MUST NOT be used inside CMS blocks or the site shell, where native HTML or the existing shell enhancements
  are used instead.
- **FR-007**: Every interactive component MUST be operable by keyboard, show a visible focus indicator, have tap targets
  of at least 44 × 44 px on touch, and announce its state to screen readers.
- **FR-008**: The existing button component MUST be replaced by the kit's button without changing what any button does.
- **FR-009**: A design preview page (development and CI builds only) MUST show the foundation and every component in
  every variant and state, in both languages and both themes (User Story 1).

**Applying it to the pages**

- **FR-010**: The shell (header with its menus, language and theme toggles and account menu, the bottom tab bar, the
  phone Menu, the footer, announcements) MUST use the kit.
- **FR-011**: Every CMS block and the CMS page templates MUST use the kit, so the same content element (card, button,
  section heading, FAQ item) looks the same in every block.
- **FR-012**: The learning pages (catalog and filters, subjects, paths, course landing, masterclass, lesson reader and
  the chrome around the player, progress displays, My Learning) MUST use the kit, with one course-card component
  wherever a course card appears.
- **FR-013**: Q&A (`/answers`, Question pages, "Suggest a question", My questions), engagement (likes, discussions),
  search (dialog and results page), sharing bar and donations (`/donate`, `/donate/tell-us`, the UPI card, the
  supporters wall) MUST use the kit.
- **FR-014**: Authentication pages and account pages (profile, security, two-factor, privacy, re-authentication) MUST
  use the kit's fields, buttons, alerts and panels.
- **FR-015**: Every list that loads after the page MUST show a skeleton of the content's shape; every list that can be
  empty MUST show an empty state with a small line drawing in the site's colours (following the theme), a sentence and a next step;
  not-found and error pages MUST use the new look in the page's language with a way back.
- **FR-016**: The restyle MUST NOT change behaviour or rules: what is shown to whom, like thresholds, comment
  visibility, share links and their tracking parameters, progress rules, form validation, redirects and URLs stay as
  they are. Existing end-to-end tests MUST pass, updated only for changed markup, not changed behaviour.
- **FR-017**: All text added by the restyle (empty states, preview page labels, accessible labels) MUST exist in English
  and Hindi.
- **FR-018**: Light and dark themes and the reader's text size setting MUST keep working on every page, and the theme
  MUST apply before first paint as today (no flash).

**Budgets and guards**

- **FR-019**: The home page MUST stay within its script budget (153,600 B as measured by CI), and home and catalog
  MUST keep LCP ≤ 2.0 s with real throttling and CLS ≤ 0.1. No new site-wide provider may be added.
- **FR-020**: Automated guards MUST fail the build when a CMS block or the shell imports an interactive kit component,
  and when a page or component uses colours outside the foundation.
- **FR-021**: The staff workspace (Wagtail admin, Django admin) MUST NOT change.

### Key Entities

- **Design foundation**: the named colour roles (per theme and block theme), type scale, spacing steps, radii,
  shadows and motion durations every component draws from.
- **Kit component**: a reusable, named UI element with variants and states; either display-only (server-rendered,
  usable anywhere) or interactive (loaded only on pages that use it).
- **Page surface**: a public route or block that consumes kit components; its review result (pass/fail per checklist
  item, language and theme) is recorded in the slice's validation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The Owner approves the design preview before page work starts, receives a screenshot review after each
  page group (5 groups), and approves the finished site (signs off that every page "looks good") at wrap-up.
- **SC-002**: 100% of public routes (both languages, light and dark, at 360 px and 1280 px) pass the UI review
  checklist, recorded route by route in the validation file.
- **SC-003**: The home page's script stays within 153,600 B, and home and catalog show their main content within 2.0 s
  on a throttled mid-range phone with layout shift ≤ 0.1, in CI.
- **SC-004**: Every text and control colour pair in every theme meets AA contrast (automated test: 0 failures).
- **SC-005**: Each repeated UI element (course card, field, button, section heading, empty state) exists as exactly one
  component; a search for ad-hoc copies of the card and field styles outside the kit finds none.
- **SC-006**: All existing end-to-end and unit tests pass; no behaviour change is reported in review.
- **SC-007**: 0 automated accessibility violations (axe) on every public route in both themes.

## Scope

**In** (all under the public site, `/` and `/hi/...`): home and every CMS standard page (About, Contact, Goals, legal),
the block gallery, `/courses`, `/subjects/{s}`, `/paths`, `/paths/{p}`, `/courses/{c}`, `/masterclass/{c}`,
`/courses/{c}/{l}`, `/answers`, `/answers/{q}`, `/answers/ask`, `/search` and the search dialog, `/donate`,
`/donate/tell-us`, `/auth/login|signup|verify|reset|callback|error`, `/me`, `/me/learning`, `/me/questions`,
`/me/security`, `/me/privacy`, CMS preview, not-found and error pages, and the frame of `/embed/video/{token}`.

**Out**: the staff workspace; new features, pages or content; `/institute` and its gallery (slice 017 builds them on
this kit); the player's controls behaviour; the generated social preview cards; emails.

## Assumptions

- The brand palette, fonts (Inter + Noto Sans Devanagari) and visual language in
  `docs/05-information-architecture.md` stay; this slice refines shades, sizes and components within them rather than
  changing the brand.
- The component kit follows ADR-0015 (shadcn/ui copied into the repo on our tokens); the existing tokens file is the
  foundation and is extended, not replaced.
- Empty-state illustrations are 6–8 simple, original line drawings in the site's colours, drawn in code so they follow
  the theme (no stock assets, no image files, no external requests).
- The Owner reviews the design preview through the dev site or a temporary share tunnel; no production deploy is
  needed for approval.
- The 2026-12-02 home script measurement (152,824 B) leaves about 0.8 KB; the restyle is expected to keep or reduce
  home script by replacing ad-hoc markup, not add to it.
- Existing slice rules (ESLint route-local guards, `prefetch={false}` on shell and card links, no client components in
  blocks) remain in force.

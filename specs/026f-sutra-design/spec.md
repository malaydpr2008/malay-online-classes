# Feature Specification: Sutra, one compact premium look for the whole site and the admin (Slice 026f)

**Feature Branch**: `026f-sutra-design`

**Created**: 2026-12-16

**Status**: Approved and merged into main on 2026-12-16 (PR #60; docs and mockups only, nothing is built). Being refined
module by module, page by page, in [modules.md](modules.md); building waits for the owner's go.

**Input**: owner, 2026-12-16: "I want you to design a eye catching premium ui style for malay online classes. right now
things looks like taking a lot of space unnecessarily. we want to develop full ui plan for current website areas including
admin section. research some great ui styles and then draw our pages accordingly. we also have a preview system in admin
panel which will get migrated to new ui too. we want a ui style which manage space so well and universally adapted by every
feature and page with appealing blocks for editing."

**Mockups**: `mockups/index.html` (one self-contained page; open it in any browser, pick a screen, switch Phone or Desktop,
English or Hindi, light or dark, sans or serif headings). Every current area is drawn: public pages, learner pages, Shreeji
Tutorials (public page and work area), the Wagtail admin (dashboard, page editor, block picker, listings) and the admin
preview.

**Who uses it**: visitors and learners, mostly on phones (360 to 430 px), many more at home in Hindi than English, some with
weak eyes; Shreeji Tutorials staff doing daily work on a phone at the desk; the owner and editors building pages in the
Wagtail admin.

**Not in this slice**: new features or content; new routes; the Scriptures section itself (026e) and the grouped menu
itself (026b), which this slice draws in the new look; changes to colours that the AA contrast test guards (the core navy
and saffron stay).

## Open questions for the owner
1. **Headings**: answered by the owner, 2026-12-16: **serif headings** (Fraunces with Noto Serif Devanagari), loaded with
   `display: optional` so they never shift the page; body text stays Inter and Noto Sans Devanagari.
2. **026b and 026f together**: 026b rebuilds the header and Menu; 026f restyles them again. Proposal: build 026b's menu
   groups, text size and fixes **in the Sutra look** as the first part of 026f, so the header is rebuilt once. The owner
   merged the plan with this proposal in it (2026-12-16); it stands unless he changes it.
3. **Order with 027** (programs, coin book; due 2027-03-31): proposal: 026f phase 1 (tokens, shell, blocks, home, catalog)
   before 027, so 027's new screens are born in Sutra; phases 2 and 3 (learner and institute screens, admin) can run beside
   027. Merged with the plan on 2026-12-16; stands unless the owner changes it.

## The problem, measured (live site, 16 Dec 2026)

1. **The home page is about 3,180 px tall at 1366 px wide** for six things: a hero, four numbers, one blog card, the
   Shreeji Tutorials band, a donate strip and three questions. A visitor scrolls four screens to see it all.
2. **Space goes to padding, not content.** Blocks sit 56 to 112 px apart top and bottom (BlockFrame default `md` =
   40/56 px each side; `lg`/`xl` up to 112 px); the hero takes about 500 px for one sentence and two buttons; four numbers take
   about 200 px; content stops at 1152 px on wide screens.
3. **Lonely items.** One blog article sits in a four-card row with three empty places; FAQ is a narrow column in the middle.
4. **Phones.** The hero and the numbers fill the whole first screen; buttons stack full-width; on `/institute` the first
   screen is a hero and two buttons, and "Students and families" cards carry large inner padding.
5. **Inner pages repeat the home hero pattern** (tall title area, then content), so a course or verse starts below the fold
   on a phone.
6. **Admin**: Wagtail's own spacing (roomy), dashboard panels stacked one per row, StreamField blocks shown as long open
   forms; the editor sees few blocks at once and must scroll a lot to find the one to change.

## What changes (the Sutra style)

A sutra is a short thread that holds a lot. Same brand (navy ink, saffron, Inter and Noto Sans Devanagari), different use of
space:

- **One block shape, the tile**: a rounded panel (14 px corners, 1 px line, no heavy shadow) in a few tones (surface, soft,
  saffron, ink, subject tint). Every CMS block renders as one or more tiles.
- **A 12-column bento grid** (6 on tablets, 2 on phones). Each block picks a span: S (3), M (4), L (6), XL (8), Full (12).
  Blocks sit side by side instead of one band per block.
- **Tighter spacing on a 4 px scale**: 16 px between blocks on phones, 24 px on computers; a coloured band only where the tone
  changes.
- **Three density levels**: Comfortable (reading: lessons, articles, verses, the institute page), Compact (browsing: home,
  lists, learner pages; the default), Dense (work: institute work area, admin).
- **Reading text stays large** (body 17 px, Hindi 18 px, line 1.7; menus, panels and footer 16 px; tab labels 13 px minimum,
  as 026b asks); headlines get smaller (display 44 px, was 60).
- **Inner pages open with a title bar** (breadcrumb, title, actions and a wrapping section bar in one block), not a hero.
- **The admin wears the same look**: compact rows, the dashboard as a bento of panels, StreamField blocks as slim cards with
  a layout picture, a one-line summary and their Look settings folded away; the live preview beside the editor with phone,
  language and theme switches; `/cms-preview` gets a slim preview bar.

## User Scenarios & Testing *(mandatory)*

### User Story 1: a visitor sees more at once (Priority: P1)
A visitor on a phone opens the home page and, without scrolling, sees what the site is, how to start, and the Shreeji
Tutorials door; on a computer they see the hero, Continue learning, the verse of the day and the first row of courses.

**Acceptance Scenarios**:
1. **Given** the home page at 1366 × 768, **When** it loads, **Then** at least five distinct things are visible above the
   fold (today: two), and the page with today's content is at most 1,700 px tall (today about 3,180 px).
2. **Given** the home page at 390 × 844, **Then** the first screen shows the headline, the main button and at least the top
   of the next tile, and nothing scrolls sideways at 360 px with text size Larger.
3. **Given** any list block with one item (one article, one course), **Then** it renders as one wide tile, never one card in
   a row of empty places.

### User Story 2: every page follows one system (Priority: P1)
Every public page, learner page and Shreeji Tutorials screen uses the same tokens, tile, grid, title bar and density.

**Acceptance Scenarios**:
1. **Given** any inner page (course, lesson, verse, answers, blog, donate, sign in, My Learning, institute screens),
   **Then** it opens with the title bar, and its main content starts within the first 200 px below the header on a phone.
2. **Given** the institute work area on a phone, **Then** student and document tables show as two-line rows with labels,
   and on a computer as 40 px rows with a side rail.
3. **Given** dark theme, Hindi and text size Larger together, **Then** every drawn screen keeps AA contrast and no text is
   cut.

### User Story 3: an editor builds an appealing page from blocks (Priority: P1)
The owner opens the Home page in the admin, sees all its blocks as slim cards on one screen, changes the Shreeji band to
span XL with a saffron tone, and sees the phone preview update beside the form, in Hindi.

**Acceptance Scenarios**:
1. **Given** a page with 9 blocks, **When** the editor opens it on a 1366 px screen, **Then** all 9 block cards are visible
   without scrolling, each with its layout picture, name, one-line summary and Look chips.
2. **Given** any block, **Then** its Look settings (span, tone, spacing, emphasis) are in one folded group, the same in every
   block.
3. **Given** the block picker, **When** the editor types "donate" or "verse", **Then** the matching blocks show with a
   picture in the Sutra look and one line on what each is for.
4. **Given** the preview panel, **Then** the editor can switch phone, tablet or desktop, English or Hindi, light or dark,
   without leaving the editor.

### User Story 4: staff do the day's work quickly (Priority: P2)
A teacher opens My Shreeji Tutorials and sees today's batches, attendance state, registrations to decide and quick actions
on one screen.

**Acceptance Scenarios**:
1. **Given** the Today screen on a phone, **Then** attendance for each batch, the number of registrations to decide and the
   four quick actions are visible within two screens.
2. **Given** 30 students in a batch, **Then** the attendance list fits in two phone screens (40 px rows), and the target
   "30 students marked in under 30 s" (026) still holds.

### Edge Cases
- A block given span S on a phone: two S tiles pair in one row; anything larger takes the full width.
- Very long Hindi titles in a tile: wrap (balance), never cut; tiles grow, rows of tiles align to the tallest.
- A page made before 026f: existing blocks get the default Look (Full span, current tone, spacing S) and render correctly
  with no editor work.
- Old spacing values `lg` and `xl`: map to the new presets (40/64 and 64/96 px), not removed.
- Reduced motion, high contrast, 200 % zoom: no content lost; tiles stack.
- Wagtail upgrades: the admin look uses Wagtail's CSS variables and template blocks only, no copied core templates beyond
  those already overridden in `workspace/templates/wagtailadmin/`.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: The site MUST use one set of Sutra tokens (spacing scale, radii, tones, type scale, density) for every public,
  learner and Shreeji Tutorials screen; light and dark; AA contrast enforced by the existing test.
- **FR-002**: Every CMS block MUST render as tiles on the 12-column grid and offer the shared Look settings: span (S, M, L,
  XL, Full), tone (surface, soft, saffron, ink, subject tint), spacing (none, S, M, L) and emphasis (plain, outlined, raised),
  in one folded settings group; existing shared options (theme, spacing, width, anchor, visible on) MUST map onto these
  without data loss.
- **FR-003**: Section (#38) MUST gain a "bento" layout in which child blocks take their own spans.
- **FR-004**: Hero MUST gain a compact "split tile" variant (headline tile beside one or two smaller tiles) and become the
  default for new pages; Stats MUST gain a "strip" variant shown inside another tile.
- **FR-005**: Inner pages MUST use one title bar component (breadcrumb, title, actions, optional section bar); no page except
  Home and campaign pages uses a hero.
- **FR-006**: Three density levels (Comfortable, Compact, Dense) MUST be set per page type, not per block, as listed in
  `plan.md`.
- **FR-007**: Reading text MUST NOT get smaller than today: body at least 17 px (Hindi 18 px), menus, panels and footer at
  least 16 px, tab labels at least 13 px (026b FR-007); headlines MAY get smaller.
- **FR-008**: Touch targets MUST stay at least 44 px on phones and at least 24 px anywhere (WCAG 2.2 target size); dense
  screens use 36 px controls only on computers.
- **FR-009**: The Wagtail admin MUST adopt Sutra through `workspace.css`, branding and the already-overridden templates:
  compact listing rows (40 px), the dashboard as a grid of panels, StreamField block cards with layout pictures, summaries
  and Look chips, and the preview panel open beside the editor with device, language and theme switches.
- **FR-010**: `/cms-preview` and `/cms-preview/saved-block` MUST render drafts with the same Sutra components as the live
  site, plus a slim preview bar (draft notice, device, language, back to editor) in place of today's warning banner.
- **FR-011**: The block picker MUST show each block with a picture in the Sutra look (regenerated `block-previews`), one
  line on its purpose, grouped by job (Layout, Text and media, Learning, Institute and support), and find blocks by purpose
  words.
- **FR-012**: Pages made before 026f MUST render in Sutra without editor work (data migration or defaults only).

### Key Entities
- **Look settings** (per block): span, tone, spacing, emphasis. Replaces the visual part of today's shared options.
- **Density** (per page type): comfortable, compact, dense.

## Success Criteria *(mandatory)*
- **SC-001**: Home at 1366 px: at most 1,700 px tall with today's content (today about 3,180 px); at least five things above
  the fold.
- **SC-002**: Course, lesson, verse and institute pages on a 390 px phone: the main content (curriculum, video, verse,
  teachers) starts in the first screen.
- **SC-003**: CI budgets hold: home JS at most 150 KB (153,600 B), LCP at most 2.0 s, CLS at most 0.1, with the chosen
  heading font.
- **SC-004**: Every route passes `/ui-review` in en and hi, light and dark, at 360, 768 and 1366 px.
- **SC-005**: The owner builds a three-tile row (verse, Continue learning, donate) on a test page in the admin in under
  3 minutes without help.
- **SC-006**: In the admin, a 9-block page shows every block card on one 1366 × 768 screen.

## Assumptions
- The core colours stay (navy and saffron, existing light and dark sets); new subject tints and soft tones are added and
  pass the contrast test.
- Wagtail stays at 7.x or later with collapsible StructBlock settings (7.1) and settings layouts (7.3); the repo is on
  Wagtail 8.1, so both are available.
- shadcn/ui on our tokens stays the component base (ADR-0015); no new runtime UI library.
- Numbers on mockups for courses, students, receipts and dashboards are samples; the real ones come from the site.

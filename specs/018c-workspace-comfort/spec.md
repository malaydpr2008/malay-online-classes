# Feature Specification: Workspace comfort (Slice 018c)

**Feature Branch**: `018c-workspace-comfort`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "Slice 018c · Workspace comfort. Admin review 2026-12-06, split from 018b on the owner's
word: the larger staff-workspace frictions. Scope: 'Start from' templates for a new standard page (About, Contact,
Subject landing, Campaign/landing); search, and filters where they help, on every snippet list; a 'Hindi to update'
attention kind (Hindi pages whose English version was published after their last update); dashboard quick actions
(New article, New page, New course, Upload video, Add YouTube video), each shown only to people allowed to do it.
Out: automatic translation of the stale Hindi text. Acceptance: a new About page starts from its template; every
snippet list finds an item by name; editing and publishing an English page puts its Hindi version on the dashboard
until the Hindi is updated; a role sees only the quick actions it may use. Constraints: see constitution I–IX."
(see `docs/08-slice-roadmap.md` § 018c, `docs/05-information-architecture.md` § Staff workspace (everyday comfort),
`docs/06-cms-blocks.md` § Page templates)

**Owner decisions already made (2026-12-06):** the four page templates are About, Contact, Subject landing and
Campaign/landing (Home, Donate and Institute are single pages that already exist); "Hindi to update" is an attention
kind shown to Admins and Editors; quick actions are New article, New page, New course, Upload video, Add YouTube video.
Automatic translation of stale Hindi is out.

## Clarifications

### Session 2026-12-07

- Q: What takes a Hindi page off "Hindi to update"? → A: A newer Hindi version being published, or an Admin or
  Editor pressing "Up to date" when the English change needed no Hindi change; saving a Hindi draft does not
  (FR-012, FR-017).
- Q: Do English changes written by the YouTube sync put the Hindi lesson on the list? → A: No: only English changes
  published by a person count (FR-009).
- Q: Besides pages, what does "Hindi to update" track? → A: Pages and Saved blocks (both publish and have Hindi
  versions); menus, footers and testimonials keep no publish date and are left out (FR-013).

## User Scenarios & Testing *(mandatory)*

Actors: **Admin** (Super Admin or Admin; the Owner works as one), **Editor** (Content Editor: builds and edits
pages, courses and videos), **Reviewer** (reviews and publishes), **Writer** (blog articles only), **Learner /
Visitor** (never sees the workspace; nothing here changes the website).

The principle throughout, as in 018b: remove typing and guessing for staff, change no rule. Who may create, edit,
publish or see what stays exactly as it is today. Staff screens are in English.

### User Story 1 - A new page starts from a template (Priority: P1)

The Owner wants an About page. In the page tree they add a standard page under the English home and, next to the
title, choose **Start from: About**. When the form opens for editing after the first save (or when they keep editing
before saving), the body already holds the About composition: a hero, the story in text, what we believe, the
teachers, goals, what learners say and a closing call to action, each with placeholder text that says what to write.
They replace the text, add photos, remove what they don't need and publish. Doing the same under the Hindi home gives
the same composition with Hindi placeholder text. Contact, Subject landing and Campaign/landing work the same way.

**Why this priority**: building a page from an empty body is the slowest thing staff do in the admin; the templates
in the docs have existed since the start but staff can't use them.

**Independent Test**: as an Editor, create a standard page "About us" with Start from = About and save it as a
draft; the draft's body holds the About blocks in order, with English placeholders; repeat under the Hindi home and
get Hindi placeholders; edit an existing page and see no Start from choice.

**Acceptance Scenarios**:

1. **Given** an Editor adding a standard page, **When** they choose Start from = About and save a draft with only a
   title, **Then** the page's body holds the About composition in the page's language and the draft saves without
   errors.
2. **Given** the same form, **When** they leave Start from empty, **Then** the page starts empty, as today.
3. **Given** a person who already added blocks before choosing a template, **When** they save, **Then** their blocks
   are kept and the template is not applied (a template only fills an empty body).
4. **Given** an existing page, **When** it is edited, **Then** no Start from choice is shown.
5. **Given** each of the four templates, **When** a page made from it is published without changes, **Then** the
   website draws it without errors in both languages (placeholders show as plain text; blocks that need a choice,
   such as which subject's courses to list, show their empty state or are left out until chosen).

---

### User Story 2 - Every list in the workspace can be searched (Priority: P1)

An Editor looking for the "Mathematics" subject or the "exam-tips" tag types the name into the list's search box and
finds it, whatever the list: Subjects, Tags, Instructors, Learning paths, Testimonials, Announcements, Saved blocks,
Navigation menus, Blog categories, Authors, Videos, and the queues. Lists where narrowing helps also filter:
Announcements by when they show (showing now, scheduled, ended) and by level, Saved blocks by searching their purpose
too, translatable lists by language.

**Why this priority**: lists grow with every course and article; scrolling through pages of tags to find one is
daily friction, and only a few lists search today.

**Independent Test**: for every list registered in the workspace, create an item with a distinctive name, search for
part of it and see it found; on Announcements, filter "Scheduled" and see only announcements that start later.

**Acceptance Scenarios**:

1. **Given** any snippet list in the workspace, **When** a staff member types part of an item's name, **Then** the
   list shows that item (and no unrelated items), whatever its letter case, in English or Hindi.
2. **Given** the Announcements list, **When** filtered by "Showing now", "Scheduled" or "Ended", **Then** it shows
   only announcements whose show-between dates place them there at the current time.
3. **Given** the Saved blocks list, **When** a word of a block's purpose is searched ("footer"), **Then** it shows
   the saved blocks meant for that place.
4. **Given** a new snippet list added in a later slice without search, **When** the tests run, **Then** a test fails
   and names the list.

---

### User Story 3 - Hindi that fell behind shows on the dashboard (Priority: P2)

The Owner corrects the fees paragraph on the English institute page and publishes it. On the dashboard, "Needs your
attention" now shows **Hindi to update · 1**. The card opens a list of Hindi pages whose English version changed
after the Hindi one: each row names the page, when the English was published, when the Hindi was last updated, and
links to edit the Hindi version and to view the English. Once a newer Hindi version is published, the row and the
count go away. When the English change was only a typo or a new photo, the Owner presses **Up to date** on the row
instead, and it goes away too.

**Why this priority**: the site is bilingual (constitution IV), and today nothing tells anyone that a Hindi page now
says something different from its English one; but it is a reminder, not a blocker, so it follows the two everyday
frictions.

**Independent Test**: as an Admin, publish a change to an English page that has a Hindi version; the dashboard and
the menu show Hindi to update with count 1 and the list holds that Hindi page; update the Hindi version as defined in
FR-012; the count returns to 0.

**Acceptance Scenarios**:

1. **Given** an English page with a Hindi version updated after the English was last published, **When** an Admin
   opens the dashboard, **Then** no Hindi to update card is shown (nothing waits).
2. **Given** the English page is edited and published, **When** an Admin or an Editor opens the dashboard, **Then**
   Hindi to update shows a count that includes this page, and its list links to the Hindi version's editor.
3. **Given** a newer Hindi version is then published, or an Admin presses Up to date on its row (FR-012), **When**
   the dashboard is opened again, **Then** the page is no longer counted or listed; a Hindi draft saved without
   publishing leaves it listed.
4. **Given** a Hindi Saved block whose English version was published later, **When** an Editor opens the list,
   **Then** it is listed with a link to its editor, like a page.
5. **Given** the YouTube sync changes an English lesson's title or order, **When** the dashboard is opened, **Then**
   nothing is added to Hindi to update (only changes published by people count).
6. **Given** an English page with no Hindi version, or a Hindi-only article, **When** either is published, **Then**
   nothing is added to Hindi to update.
7. **Given** a Writer or a Reviewer, **When** they open the dashboard, **Then** they see no Hindi to update card, and
   the list refuses them.

---

### User Story 4 - Quick actions on the dashboard (Priority: P2)

The Owner opens the dashboard and, under the heading, sees a row of quick actions: **New article**, **New page**,
**New course**, **Upload video**, **Add YouTube video**. Each opens the right form in one click (the article form
under the blog of the chosen language, a new standard page under the English home, a new course under the English
courses section, the video upload page, the YouTube form). A Writer sees only New article; a Reviewer sees only what
their permissions allow; nobody sees an action whose form would refuse them.

**Why this priority**: it saves clicks on the most common starts, but each target is already reachable from the menu.

**Independent Test**: sign in as each staff role and compare the quick actions shown with the forms that role may
open; follow each shown action and land on its form; request a hidden action's address directly and be refused as
today.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they open the dashboard, **Then** all five quick actions show, and each opens its form.
2. **Given** a Writer, **When** they open the dashboard, **Then** only New article shows.
3. **Given** any role, **When** the dashboard is drawn, **Then** an action shows if and only if the person passes the
   same permission check as the form it opens.
4. **Given** a section a quick action needs does not exist yet (no courses section, no blog of that language),
   **When** the dashboard is drawn, **Then** that action is not shown rather than leading to an error. A blog that
   is still a draft keeps New article (writers prepare articles before launch, as the Blog menu already allows).

---

### Edge Cases

- **Template on a page type other than standard:** Start from is offered only on new standard pages (articles keep
  their own templates; legal, home, course and lesson pages get none).
- **Template under the Hindi home vs translation:** a Hindi page created by translating an English page copies the
  English blocks (wagtail translation), never a template.
- **Hindi to update and pages never published in English:** only English pages that are live count; a page whose
  English was unpublished drops out.
- **Hindi to update and a Hindi page that was never published (a draft translation):** its "last update" is when it
  was created; it is counted if a person published the English after that.
- **Up to date, then English changes again:** a later English publish by a person lists the Hindi page again.
- **Many pages at once:** a large English change (e.g. many lessons published) lists every lagging Hindi page; the
  dashboard still opens without delay (SC-004).
- **Moved or deleted pages:** a deleted Hindi or English page drops out of the list; moving a page changes nothing.
- **Changes made by the YouTube sync** to English lessons (titles, descriptions, order) don't count: only English
  changes published by a person do (owner, 2026-12-07).
- **Search with Devanagari text** in translatable lists finds Hindi items by their Hindi name.
- **Search in very short lists:** Navigation menus search by their key for consistency. Footers are the one list
  without search: there is one per language and nothing to search by (the guard test names this exception).

## Requirements *(mandatory)*

### Functional Requirements

**Page templates (US1)**

- **FR-001**: A new standard page MUST offer a "Start from" choice: Empty page (default), About, Contact, Subject
  landing, Campaign/landing. The choice is offered only when creating, never when editing.
- **FR-002**: Choosing a template MUST fill an empty body, on the first save, with that template's composition in the
  language of the page being created (English or Hindi placeholders); a body that already has blocks is never
  changed. Nothing about the template is stored on the page.
- **FR-003**: Every template MUST save as a draft without validation errors and, published unchanged, render on the
  website in both languages without errors.
- **FR-004**: Templates MUST use only blocks a standard page already offers, with placeholder text that says what to
  write. The four compositions (block order, starting variants):
  - **About:** Hero · Rich text (our story) · Feature grid (what we believe) · Instructor spotlight · Timeline/Goals ·
    Testimonials · CTA banner.
  - **Contact:** Heading + intro · Contact & map · FAQ · CTA banner.
  - **Subject landing:** Hero · Course carousel (starts with the newest courses; its heading asks the editor to
    choose the subject) · Learning-path showcase (empty until chosen) · Q&A highlights · FAQ · CTA banner.
  - **Campaign/landing:** Hero · Section (1-1: two text columns; the editor adds a picture) · Feature grid · Stats ·
    Testimonials · FAQ · Button row.
  Blocks that would need a choice or a photo before saving start in a form that needs none (research R2).
- **FR-005**: The template texts MUST exist in English and Hindi; a test MUST check every template has both and that
  every block type used belongs to the standard page's block set.

**List search and filters (US2)**

- **FR-006**: Every snippet list in the workspace MUST offer search by the item's name (or its main text where it
  has no name: an announcement's message, a testimonial's person and quote), case-insensitive, matching any part of
  the name.
- **FR-007**: Lists MUST add filters where they help: Announcements by when they show (Showing now / Scheduled /
  Ended) and level; Saved blocks searched by name and purpose (purpose is free text); every translatable list
  by language.
- **FR-008**: A test MUST fail when any snippet list registered in the workspace has no search.

**Hindi to update (US3)**

- **FR-009**: An item counts as **Hindi to update** when it has an English version and a Hindi version linked as
  translations of each other, the English version is live, and a **person** last published the English after the
  Hindi version's last update (FR-012). Publishes made by the YouTube sync or other automatic jobs don't count.
- **FR-010**: Hindi to update MUST be an attention kind in the workspace's one registry (dashboard card, menu count),
  shown to Admins and Editors only, counting only the Hindi pages that person may edit.
- **FR-011**: Its card MUST open a list of the waiting Hindi pages and Saved blocks, newest English change first: page title, page
  type, when the English was published, when the Hindi was last updated, a link to edit the Hindi version and a
  link to the English version. The list is refused to people who may not see the kind.
- **FR-012**: The Hindi version's **last update** is the later of: its last publish (its creation, if never
  published) and the last time someone marked it Up to date (FR-017). Saving a Hindi draft does not count.
- **FR-013**: Covered: every page type that can have a Hindi version (standard, legal, home, institute, donate,
  courses, chapters, lessons, Questions, blog and articles) and Saved blocks. Menus, footers, testimonials and other
  snippets without publishing are not covered. Nothing is translated automatically.

**Quick actions (US4)**

- **FR-014**: The dashboard MUST show a row of quick actions under its heading, before "Getting started": New article
  (English and Hindi), New page, New course, Upload video, Add YouTube video.
- **FR-015**: Each action MUST show only to people who pass the same permission check as the form it opens: adding
  an article under that language's blog; adding a page under the English home; adding a course under the English
  courses section; adding a video (both video actions).
- **FR-016**: An action whose target does not exist (no blog, no English home, no courses section) MUST be hidden.
  Hidden actions change nothing about access: their forms refuse exactly as today.

- **FR-017**: Each row MUST offer **Up to date** to people who may edit that Hindi item: it records who marked it and
  when (in the audit log), and takes the row off the list until a person publishes the English again. It changes
  no content.

**Throughout**

- **FR-018**: No rule changes: permissions, workflows, publishing, the website and its API stay as they are. The
  public website ships no new code (budgets untouched).

### Key Entities

- **Page template:** a named starting composition for a standard page (key, label, blocks with placeholder text in
  English and Hindi). Not stored; copied into a new page's body.
- **Hindi to update item:** derived, never stored: a Hindi page or Saved block, its English source, the time a
  person last published the English and the Hindi's last update time.
- **Up to date mark:** which Hindi item, who marked it and when; the latest mark per item is what counts.
- **Quick action:** label, target form, permission check (derived from the existing ones), shown or hidden per person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An Editor creates an About page with every section in place in under 1 minute (one choice instead of
  adding seven blocks by hand).
- **SC-002**: 100% of the workspace's snippet lists find an item by part of its name (checked by a test over every
  registered list).
- **SC-003**: After an English page with a Hindi version is published, the Hindi version appears on Hindi to update
  at the next dashboard load, and disappears at the next load after a newer Hindi version is published or it is
  marked Up to date.
- **SC-004**: With 2,000 pages having Hindi versions and 200 of them behind, the dashboard and the Hindi to update
  list each open in under 1 second, and the new attention kind adds at most a few database queries to the dashboard
  (one per kind of item: pages, Saved blocks), whatever the number of pages.
- **SC-005**: For each of the six staff roles, the quick actions shown equal exactly the forms that role may open
  (checked by a test per role).
- **SC-006**: Home JS, LCP and CLS budgets are unchanged (the slice adds no code to the public website).

## Assumptions

- "Editors" means the Content Editor role; "Admins" means Super Admin and Admin (as in slice 015's report pages).
- "Linked as translations" means the pages share a translation key (how the site already links en/hi pages).
- New page and New course create in English; the Hindi versions come by translation as today. New article offers both
  languages because articles may be written in either (slice 018).
- Search on the queues that already filter (Comments to review, Suggested questions, Donations) is added only where
  missing; their existing filters stay.
- Instructors have no admin access yet (slice 015), so they see no quick actions; that changes only when the owner
  grants it.
- Staff screens stay English-only; template placeholder texts are bilingual because they become page content.

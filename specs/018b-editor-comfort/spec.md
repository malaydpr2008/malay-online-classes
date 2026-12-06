# Feature Specification: Editor comfort (Slice 018b)

**Feature Branch**: `018b-editor-comfort`

**Created**: 2026-12-06

**Status**: Draft

**Input**: User description: "Slice 018b · Editor comfort. Owner, 2026-12-06 (working from the Admin account): no way
into the admin from the site; no help when choosing a block; no Hindi authors or categories when writing a Hindi
article. Scope: staff-only 'Admin workspace' item in the avatar menu and an 'Edit this page' link on every CMS-managed
page; a description and an example screenshot for every block in the picker, a command that retakes the screenshots, a
test that every block has both; a description for every page type; Hindi (other-language) copies of snippets created on
save, plus a backfill run on deploy; slugs transliterated from Hindi titles; snippet slugs filled from names.
Acceptance: an Admin opens the workspace and a page's editor from the site in one click, a Learner sees neither link;
every block in the picker and every page type in 'Add child page' explains itself, and every block shows a picture; an
author and a category created in English are choosable at once in a new Hindi article, on production after deploy too;
a Hindi-titled article saves without typing a slug; home JS, LCP and CLS budgets hold. Constraints: see constitution
I–IX." (see `docs/08-slice-roadmap.md` § 018b, `docs/05-information-architecture.md` § Staff workspace,
`docs/06-cms-blocks.md` § Help in the block picker, `docs/03-domain-model.md` § Hindi copies of snippets,
`docs/04-roles-permissions.md` § Implementation notes)

**Owner decisions already made (2026-12-06):** a menu item **and** an "Edit this page" link (not the menu item alone);
**real screenshots** of each block as the website draws it (not a rough sample drawn by the admin); **automatic Hindi
copies** of snippets (not letting Hindi pages choose English snippets). The owner split the admin-comfort work in two:
the larger workspace items (page templates, list search, "Hindi to update", dashboard quick actions) are slice 018c.

## Clarifications

### Session 2026-12-06

- Q: Should "Edit this page" show to every staff member who can open the admin, or only on pages that person may
  edit? → A: Only on pages that person may edit (a Writer sees it on their own articles, not on courses); the check is
  made for signed-in staff only, so pages stay cached and unchanged for everyone else (FR-003, FR-004).
- Q: Where on the page should "Edit this page" appear? → A: A small pill floating at the bottom-left corner, above the
  tab bar on phones; it never moves the layout and never covers the WhatsApp button (bottom right) (FR-005).
- Q: Should new testimonials also get their Hindi copy automatically? → A: Yes: seven kinds get automatic copies
  (Author, Blog category, Tag, Subject, Instructor, Learning path, Testimonial) (FR-007, FR-009).

## User Scenarios & Testing *(mandatory)*

Actors: **Staff member** (anyone who may open the admin workspace: Super Admin, Admin, Content Editor, Reviewer,
Writer), **Admin** (the Owner works as one), **Editor** (builds and edits pages), **Writer** (writes blog articles, in
English or Hindi), **Learner / Visitor** (reads the site; never sees any of this).

The principle throughout: remove typing and guessing for staff, change no rule. Who may open the admin, edit a page,
publish or see a report stays exactly as it is today.

### User Story 1 - Staff reach the admin and a page's editor from the site (Priority: P1)

The Owner, signed in, is reading a page on the website and notices a typo. From the avatar menu they choose **Admin
workspace** and land on the admin dashboard. Back on the page, they instead use the small **Edit this page** link
shown on the page itself, which opens that page's editor directly, in the language they were reading (the Hindi page's
editor when reading `/hi/...`). No address is typed. A Learner or a Visitor reading the same page sees neither the menu
item nor the link.

**Why this priority**: it is the Owner's first complaint and the most frequent friction: every session in the admin
starts by typing an address from memory.

**Independent Test**: sign in as an Admin, open a course page and a blog article in English and Hindi, and reach the
dashboard and each page's editor in one click; sign in as a Learner and confirm neither link is present; sign out and
confirm the same.

**Acceptance Scenarios**:

1. **Given** a signed-in Admin on any page of the site, **When** they open the avatar menu, **Then** it shows
   "Admin workspace" and choosing it opens the admin dashboard.
2. **Given** a signed-in Admin reading a CMS-managed page (a standard page, the home page, a course (its chapters
   are edited from it: they have no page of their own on the site) or a lesson, a Question, the blog, an article, the institute page or gallery, Donate), **When** the page has loaded,
   **Then** an "Edit this page" link is visible and opens that page's editor in the admin.
3. **Given** an Admin reading `/hi/...` of a page that has a Hindi version, **When** they use "Edit this page",
   **Then** the Hindi version's editor opens; **Given** a Hindi URL showing the English page as a fallback, **Then** the
   English page's editor opens.
4. **Given** a Learner, a Student or a Visitor, **When** they view any page, **Then** neither the menu item nor the edit
   link is shown, and nothing in the page reveals that they exist beyond what the public page already contains.
5. **Given** a staff member whose role can't open the admin workspace (for example the institute roles that have no
   admin access yet), **When** they view a page, **Then** neither link is shown.
6. **Given** a staff member who has not completed the second sign-in step this session, **When** they follow either
   link, **Then** the admin asks for it exactly as it does today.
7. **Given** a staff member who may open the admin but may not edit this page (a Writer on a course page), **When** the
   page has loaded, **Then** no "Edit this page" link is shown; on their own article it is.
8. **Given** the home page, **When** it is measured, **Then** its JavaScript budget, LCP and CLS still hold, and the
   avatar menu still causes no layout shift.

---

### User Story 2 - Hindi pages can choose every author, category and tag (Priority: P1)

A Writer creates a new author "Malay Dixit" and a new category "Art" in the admin, in English, then starts a new
Hindi-only article. The author and the category are already in the Hindi article's choices; they show the English
name until someone translates it. The same holds for new tags, subjects, instructors, learning paths and testimonials,
and in both directions (one created in Hindi gets its English copy). After the next deploy to production, every
existing author, category and the rest that had no copy in the other language has one.

**Why this priority**: today a Hindi article can't be finished: its author list is empty, and the author is
required.

**Independent Test**: create an author and a category in English, open a new Hindi article, and choose them; run the
backfill on data that has English-only snippets and confirm each gets exactly one Hindi copy; run it again and confirm
nothing changes.

**Acceptance Scenarios**:

1. **Given** a new Author, Category, Tag, Subject, Instructor, Learning path or Testimonial saved in English, **When**
   the save completes, **Then** a Hindi copy with the same text exists and is offered wherever a Hindi page or block
   chooses that kind of item.
2. **Given** one created in Hindi first, **When** it is saved, **Then** an English copy exists the same way.
3. **Given** an item that already has its copy in the other language, **When** either version is edited and saved,
   **Then** the other version's text is not overwritten.
4. **Given** existing items without a copy, **When** the site setup runs (every production deploy runs it), **Then**
   each gets exactly one copy; running it again creates nothing more.
5. **Given** a Hindi copy that still carries the English text, **When** the public site shows it, **Then** it is shown
   as it is today for an untranslated item (no error, no empty name).

---

### User Story 3 - Each block in the picker shows what it is and what it looks like (Priority: P2)

An Editor adding a block to a page opens the "+" picker. Hovering (or moving the keyboard focus to) a block, they see
one plain sentence saying what it is for and a picture of that block exactly as the website draws it. They choose
with confidence instead of adding blocks to find out. The same help appears in every picker: page bodies, Section
columns, Columns, articles and lessons. The side Preview panel keeps showing the whole page live, as now.

**Why this priority**: there are about forty blocks with short names; editors learn them by trial and error today.
It is the Owner's second request, but it does not block any work.

**Independent Test**: open the picker in a page, a Section column, an article and a lesson; every block offered shows
a sentence and a picture; a test lists every block and fails when one lacks either.

**Acceptance Scenarios**:

1. **Given** any block picker, **When** an editor hovers or focuses a block, **Then** a one-sentence description and an
   example picture of that block are shown.
2. **Given** the example pictures, **When** they are compared with the website, **Then** each shows the block as the
   website draws it (English, light theme, desktop width), not a sketch.
3. **Given** a developer adds or changes a block, **When** they run the one refresh command on the CI stack, **Then** the
   pictures are retaken for every block; **Given** a block without a description or a picture, **Then** the test suite
   fails and names it.
4. **Given** the pictures, **When** a public page is loaded, **Then** none of them is downloaded (they belong to the
   admin only).

---

### User Story 4 - Slugs fill themselves, Hindi titles included (Priority: P2)

A Writer starts a Hindi-only article titled "पढ़ने की आदत कैसे बनाएँ" and saves a draft without touching the slug: it
becomes `padhne-ki-aadat-kaise-banaen` (a readable spelling in English letters). They can still change it. The same
happens for Hindi titles of pages, courses, chapters, lessons and Questions. In the snippets (Author, Category, Tag,
Subject, Learning path), typing a name fills the slug while it is still empty, as page titles already do.

**Why this priority**: today every Hindi title ends in an error asking for a slug, and every new snippet needs one typed
by hand; it is friction on every Hindi item but has a workaround.

**Independent Test**: create items with Hindi, English and mixed titles and empty slugs; each saves with a readable
English-letter slug; a typed slug is never replaced.

**Acceptance Scenarios**:

1. **Given** a new item whose title is in Hindi and whose slug is empty (or the Devanagari slug the admin proposes),
   **When** it is saved, **Then** the slug becomes a readable English-letter spelling of the title, and the save does
   not fail for want of a slug.
2. **Given** a mixed title ("Python के लिए शुरुआत"), **Then** English words are kept and Hindi words are spelled out
   (`python-ke-liye-shuruaat`).
3. **Given** a slug the writer typed, **When** the item is saved, **Then** it is kept as typed (the existing rules still
   reject a typed Devanagari slug with today's message).
4. **Given** a generated slug already taken where slugs must be unique, **Then** a free variant is chosen (a number is
   added) rather than an error.
5. **Given** a published item whose title changes later, **Then** its slug does not change by itself (URLs stay
   stable).
6. **Given** a new snippet with an empty slug, **When** a name is typed, **Then** the slug fills from the name (Hindi
   names spelled out the same way); **Given** an existing snippet, **Then** renaming it leaves its slug alone.

---

### User Story 5 - Every page type says what it is for (Priority: P3)

An Editor chooses "Add child page" under the home page and sees each page type with one sentence: "Standard page:
About, Contact, any free page built from blocks", "Legal page: terms and privacy, with a version and date", and so on.

**Why this priority**: a small, quick win that completes "every choice explains itself"; few new pages are created.

**Independent Test**: open "Add child page" under each parent that offers a choice; every type shows its sentence; a
test fails when a page type has none.

**Acceptance Scenarios**:

1. **Given** "Add child page" anywhere, **When** the type list is shown, **Then** every type has a one-sentence
   description.
2. **Given** a new page type is added later without a description, **Then** the test suite fails and names it.

### Edge Cases

- A page served under `/hi/...` that falls back to English: "Edit this page" opens the English page (scenario 1.3).
- Pages not managed in the admin (search, catalog filters, account pages, sign-in, list pages such as
  `/blog/page/2` or `/blog/category/...`) show no edit link; the blog's own list pages link to the blog page's editor
  only on `/blog` itself.
- A staff member signed in on a page served from cache: the links appear once the page knows who is signed in, without
  moving the layout.
- A page deleted after the cached copy was made: the edit link leads to the admin's own "not found"; no harm.
- A snippet deleted in one language: its copy in the other language stays until deleted too (the same as today for any
  translated item); items still in use stay protected as today.
- Two staff members save the same new snippet at once, or the backfill runs during a save: still exactly one copy per
  language.
- A Hindi title made only of characters that can't be spelled out (emoji, symbols): the writer is asked for a slug as
  today.
- A slug generated for an article must also pass the article rules (reserved words, uniqueness across languages); a
  number is added when needed.
- Blocks offered only inside other blocks (Section columns, Columns, lesson-only blocks) are covered by the same
  description and picture rule; the hidden Saved-block placement and internal child items (a list item inside a block)
  are not separate choices and need neither.

## Requirements *(mandatory)*

### Functional Requirements

**Way into the admin (US1)**

- **FR-001**: The site's check of who is signed in MUST also tell whether that person may open the admin workspace.
  It MUST say nothing more about their roles or permissions, and nothing new for visitors.
- **FR-002**: The avatar menu MUST show an "Admin workspace" item, opening the admin dashboard, only to people who may
  open the admin workspace (FR-001). Labels exist in English and Hindi.
- **FR-003**: Every page the website shows on its own that is managed in the admin (home, standard and legal pages,
  Donate, courses index, course (and its masterclass view), lesson, Answers, Question, blog, article, institute page, institute gallery) MUST show a small "Edit this page"
  link, opening that page's editor, to those of them who may edit that page (the admin's own page permissions decide), in the language version being shown (the English page when the Hindi URL
  falls back).
- **FR-004**: Neither link MAY be included for anyone else, and public pages MUST stay cached for everyone (they carry
  at most the page's own identifier, which reveals nothing new). The "may edit this page" check is asked only by
  signed-in people who may open the admin, and answers only yes or no for that one page.
- **FR-005**: The links MUST NOT add to the JavaScript every page downloads, nor shift the layout when they appear.
  "Edit this page" is a small pill floating at the bottom-left corner (above the tab bar on phones), clear of the
  WhatsApp button and of page controls, readable in both themes and both languages, reachable by keyboard.
- **FR-006**: The links are shortcuts only: the admin's sign-in, second-step and page permission rules MUST stay the
  only gate.

**Hindi copies of snippets (US2)**

- **FR-007**: Saving a new Author, Blog category, Tag, Subject, Instructor, Learning path or Testimonial in one language
  MUST create its missing copy in the other language, with the same text and the same shared settings, in the same save.
- **FR-008**: An existing copy MUST never be overwritten by this; settings that are already shared between languages
  keep working as today.
- **FR-009**: A setup step, run by every production deploy and runnable by hand, MUST create the missing copies of all
  existing items of those kinds, exactly once (running it again changes nothing), and report how many it created.
- **FR-010**: The copies MUST be choosable wherever a page or block of that language chooses that kind (the Hindi
  article's author and category, the Article list, Course listing, Instructor spotlight and Testimonials blocks).

**Block picker help (US3)**

- **FR-011**: Every block offered in any picker (page, Section column, Columns, article, lesson) MUST carry a
  one-sentence, plain-words description, shown on hover and keyboard focus.
- **FR-012**: Every such block MUST show an example picture of itself as the website draws it (English, light theme,
  desktop width), taken from the block gallery's example.
- **FR-013**: One command MUST retake every picture on the CI-like stack; the pictures are stored with the admin's
  files and are never loaded by public pages.
- **FR-014**: An automated test MUST fail, naming the block, when a block lacks a description or a picture; the
  "new block" checklist MUST include both.
- **FR-015**: The side Preview panel's whole-page live preview MUST keep working as today.

**Slugs (US4)**

- **FR-016**: When an item with a slug (article, standard or legal page, course, chapter, lesson, Question) is saved
  with an empty slug, or with the Devanagari slug the admin proposed from a Hindi title, the slug MUST be set to a
  readable English-letter spelling of the title; English words in the title are kept.
- **FR-017**: A slug the writer typed MUST be kept; the existing English-letters rule and its message still apply to
  typed slugs.
- **FR-018**: A generated slug MUST respect each item's existing uniqueness and reserved-word rules, adding a number
  when needed instead of failing.
- **FR-019**: Generation happens only while the slug is empty or admin-proposed; an item's slug never changes by
  itself after it was set.
- **FR-020**: New Author, Blog category, Tag, Subject and Learning path items MUST fill an empty slug from the name
  (spelled out the same way for Hindi names); renaming an existing item MUST NOT change its slug.

**Page types (US5)**

- **FR-021**: Every page type MUST carry a one-sentence description shown in "Add child page"; an automated test MUST
  fail when one lacks it.

### Key Entities

- **Signed-in summary**: what the site's header learns about the visitor: today name, email and avatar; now also "may
  open the admin workspace" (yes/no).
- **Translatable snippet**: Author, Blog category, Tag, Subject, Instructor, Learning path, Testimonial; one item per
  language, joined by a shared key; this slice guarantees both languages always exist.
- **Block help**: per block, a description sentence and an example picture (a file kept with the admin's files).
- **Page type description**: per page type, one sentence.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From any CMS-managed page, an Admin reaches the admin dashboard, or that page's editor, in **one click**
  (no address typed), in English and Hindi.
- **SC-002**: For Learners, Students, Visitors and staff without admin access, **0** pages show either link (checked
  on every route group of the browser tests).
- **SC-003**: Home page JavaScript stays within its **150 KB** budget, with **no increase** from this slice; CLS stays
  ≤ **0.1** and LCP ≤ **2.0 s** on the CI measurement.
- **SC-004**: **100 %** of blocks offered in pickers and **100 %** of page types have a description, and 100 % of those
  blocks have a picture (enforced by tests).
- **SC-005**: An author and a category created in English can be chosen in a new Hindi article **immediately** (no
  extra step); after a production deploy, **0** items of the seven kinds lack a copy in the other language.
- **SC-006**: A Hindi-titled article, page, course, lesson or Question saves as a draft with **no slug typed**, and its
  slug is readable to a Hindi speaker in English letters (checked against a list of sample titles).
- **SC-007**: No public page downloads any block picture (0 requests for them on the CI measurement).

## Assumptions

- "May open the admin workspace" is the admin's own access permission, not merely being staff: institute roles that
  are staff but have no admin access yet (Front Desk, Accountant, Teacher, Instructor) see neither link.
- The admin's interface stays in English: block and page type descriptions are written in English only. The website
  labels ("Admin workspace", "Edit this page") exist in English and Hindi.
- Testimonials are included with the six kinds of the brief (Owner, clarification): the Testimonials block chooses them
  on Hindi pages the same way. Saved blocks are not (they already fall back to English, slice 018a); announcements, menus and the
  footer are not chosen from pages and keep their current behaviour.
- The transliteration follows common Hindi-in-English-letters spelling (as people type Hindi on phones), not a
  scholarly scheme; the sample list of titles in the tests is the reference.
- The pictures are retaken by a developer when blocks change (part of the "new block" and wrap-up routines); they are
  not generated on the production server.
- Production gets the copies through the existing site setup that every deploy runs; no manual step for the Owner.

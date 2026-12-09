# Feature Specification: No lost content (Slice 018d)

**Feature Branch**: `018d-no-lost-content`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Slice 018d · No lost content. Owner, 2026-12-08: 'We can not afford to lose content for
this dual language issue.' Rule: wherever one language is missing, the other stands in, both ways (Hindi missing →
English; English missing → Hindi), on pages, lists, rows, feeds, sitemaps and search, with the language notice or
badge. Scope: (1) Hindi-only (or English-only) content of every page kind gets an address and shows in both languages
with the notice; a guard test fails for any public read that drops the other language. (2) Live preview for every page
type, each drawn with its real page layout; 'expired' stays for genuinely old links, with a different message for
anything else. Acceptance: a Hindi-only page, course and Question are reachable at /hi/... and /... (fallback notice);
every page type's admin preview panel shows the draft; no public read loses content for language (guard test).
Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 018d, `docs/05-information-architecture.md`
§ Languages)

**Owner decisions already made (2026-12-07/08):** fallback runs both ways for every content kind (pages, lists, rows,
feeds, sitemaps, search), always with the language notice or badge; the Hindi blog stays published and English
articles appear in it; previews must work for every page type.

**Background.** The blog already follows the rule (an article may be English only, Hindi only or both; lists show one
row per article in the reader's language when it exists, otherwise the other version with a badge; the other
language's address shows it with a notice; hreflang only where both exist). Pages and courses that exist in English
only already show in Hindi with the notice. The gap is the other direction: content created **only in Hindi** outside
the blog has no address at all, and its section pages, lists, search and sitemaps never include it. A probe on the dev
server (2026-12-08) confirmed: a page published only under the Hindi home, a course/chapter/lesson created only in
Hindi, and a Question created only in Hindi are all "not found" in both languages. Production held no Hindi-only content
on 2026-12-08, so nothing is lost yet.

## Clarifications

### Session 2026-12-08

- Q: Does a lesson added only to the Hindi version of a bilingual course show for English readers? → A: Yes: listed in
  its place with a "हिंदी" badge, opens in Hindi with the notice, and counts in the course totals and progress (US1
  scenario 6, FR-006, FR-007).
- Q: What happens when a one-language item's address equals a different item's address? → A: The admin refuses the
  slug at save with a message naming the clash; no automatic suffix (FR-004).
- Q: What does the preview of a draft chapter show? → A: Its course page, with the chapter's draft title, description
  and lesson list in place (FR-013).

## User Scenarios & Testing *(mandatory)*

Actors: **Visitor / Learner** (reads the site in English or Hindi), **Editor** (Content Editor, Admin: creates pages,
courses and Questions, sometimes in Hindi first), **Writer / Reviewer** (blog), **Owner** (works as an Admin).

### User Story 1 - A Hindi-only page or course is public in both languages (Priority: P1)

An Editor writes a new page, course (with its chapters and lessons) or masterclass directly in Hindi and publishes it,
with no English version yet. Hindi readers find it at its Hindi address; English readers find it at the same address
without `/hi`, shown in Hindi with a notice that it is available only in Hindi. It appears everywhere its kind is
listed (catalog, subject pages, learning paths, home rows, "Continue learning", search, sitemaps), with a language
badge where it is shown in the other language. When the English version is added later, English readers see English at
the same address and the notice disappears.

**Why this priority**: this is the content-loss bug the owner named; courses and pages are the site's main content.

**Independent Test**: publish a Hindi-only standard page and a Hindi-only course; open `/hi/{page}`, `/{page}`,
`/hi/courses/{course}`, `/courses/{course}` and one lesson in both languages; see each in the catalog, its subject
page, search results and the sitemap.

**Acceptance Scenarios**:

1. **Given** a standard page published only under the Hindi home, **When** a Visitor opens `/hi/{slug}`, **Then** the
   page shows in Hindi with no notice; **When** they open `/{slug}`, **Then** the same page shows in Hindi with the
   notice "This page is available only in Hindi" (in English) and the page's language marked as Hindi.
2. **Given** a course created and published only in Hindi (one live chapter, one live lesson), **When** an English
   Visitor opens the catalog, **Then** the course card appears with a "हिंदी" badge; opening it shows the course, its
   chapters and lessons in Hindi with the notice; the lesson plays and progress is saved for a signed-in Learner.
3. **Given** the same course, **When** a Hindi Visitor opens `/hi/courses`, **Then** the course appears like any other
   Hindi course, with no badge.
4. **Given** the Hindi-only course is later translated into English and the English version published, **When** an
   English Visitor opens the same address, **Then** they see English with no notice; likes, comments, progress and
   bookmarks made before stay with it.
5. **Given** a Hindi-only page or course, **When** its address is requested, **Then** the alternate-language link
   (hreflang) lists only Hindi, and the canonical address is the Hindi one.
6. **Given** a course that exists in both languages whose Hindi version has a lesson that the English version lacks,
   **When** an English reader opens the course, **Then** that lesson is listed in its place with a "हिंदी" badge and
   opens in Hindi with the notice (see FR-006).

---

### User Story 2 - A Hindi-only Question is public in both languages (Priority: P1)

An Editor (or the instructor's workflow) publishes a Question written only in Hindi, with its video. It shows on
`/hi/answers` and `/answers` (with a badge in English), at `/hi/answers/{slug}` and `/answers/{slug}` (with the notice
in English), in search, similar questions, the Q&A highlights block, the sitemap, and can be liked and discussed.

**Why this priority**: same loss, different kind; Questions are often answered in Hindi first.

**Independent Test**: publish a Hindi-only Question with a playable video; open both addresses and both Answers lists,
search for its words in both languages, like it and comment on it.

**Acceptance Scenarios**:

1. **Given** a Hindi-only Question with a playable video, **When** an English Visitor opens `/answers`, **Then** it is
   listed with a "हिंदी" badge, and `/answers/{slug}` shows it in Hindi with the notice.
2. **Given** the same Question, **When** a Visitor searches for a word of its Hindi title from either language, **Then**
   it appears in the results (with the badge in English).
3. **Given** the Question's video becomes unplayable, **When** anyone opens it, **Then** it is hidden in both languages
   (the existing public rule still holds).

---

### User Story 3 - Editors preview every page type (Priority: P1)

An Editor working on a draft lesson, chapter, course, courses section, masterclass, article, Answers section or Question
opens the admin's preview panel and sees the draft drawn with that page type's real layout on the website, as they
already can for home, standard, legal, blog index, institute, gallery and donate pages. A genuinely old preview link
still says the preview has expired; any other failure says so plainly and differently.

**Why this priority**: editors cannot check what they publish today; Hindi-first content makes previewing more
important, because there is no English page to compare with.

**Independent Test**: for each page type in the admin, edit a draft, open the preview panel, and see the draft's own
title and body in the page's real layout with the preview banner; then open a preview link older than its lifetime and
see the "expired" message.

**Acceptance Scenarios**:

1. **Given** a draft lesson (video or text), **When** the Editor opens the preview panel, **Then** the lesson page shows
   the draft title, body and video facade, the course navigation around it, and the preview banner.
2. **Given** a draft course or masterclass, chapter, courses section, article, Answers section or Question, **When** the
   Editor previews it, **Then** its own page layout shows the draft (a chapter previews as its course page with that
   chapter's draft content in place).
3. **Given** a never-saved new page of any type, **When** the Editor previews it, **Then** the draft shows (it has no
   address yet; nothing breaks).
4. **Given** a preview link older than its lifetime, **When** it is opened, **Then** "This preview has expired" shows,
   as today.
5. **Given** a preview that cannot be drawn for any other reason, **When** it is opened, **Then** a different message
   ("This preview couldn't be shown") appears, with a hint to save the draft and try again, and the cause is logged
   for staff.
6. **Given** any preview, **Then** it is never cached, never indexed, shows no likes count, comment form, progress or
   share bar that would write anything, and writes no view, like, progress or share event.

---

### User Story 4 - No public read can drop a language again (Priority: P2)

A developer adding a new list, row, feed or section later cannot quietly read English only: an automated guard fails
when any public read leaves out content that exists in only one language.

**Why this priority**: the bug came back once already (the blog); the owner wants it impossible, not just fixed.

**Independent Test**: run the guard; it creates one-language content of every kind in both directions and asks every
public read (pages, lists, rows, feeds, sitemaps, search, cards, engagement targets, progress) for it in both
languages; then deliberately break one read and see the guard fail.

**Acceptance Scenarios**:

1. **Given** one English-only and one Hindi-only item of every page kind, **When** the guard runs, **Then** each public
   read returns both items for both languages, with the right "shown language" and fallback flag.
2. **Given** a new public read added to the registry without the fallback, **When** tests run, **Then** the guard fails
   naming the read and the missing language.
3. **Given** a public read that is not registered with the guard, **When** tests run, **Then** a check fails until it
   is registered or listed as an explained exception.

---

### Edge Cases

- **Address clash**: a Hindi-only item whose slug equals a different English item's address in the same place
  (e.g. two different courses both `drawing-basics`). The English item keeps the address; the Editor is told at save
  time that the slug is taken and must choose another (FR-004).
- **Hindi-only page under an English-only parent**: a Hindi page placed under the Hindi version of a page whose English
  version exists. Its address is the parent's address plus its own slug; it is public only while every ancestor in its
  own tree is live (the existing "live page under an unpublished page is not public" rule, applied in its own
  language).
- **Hindi-only item later translated**: the English version keeps the Hindi slug (the translation tools copy it); if an
  Editor changes the English slug, the old address redirects (ADR-0008 rule).
- **Both versions exist, one unpublished**: the live one stands in for the other, both ways (already true for Hindi
  missing; now also English unpublished → Hindi shown in English with the notice).
- **Course totals**: lesson count and minutes count every public lesson of the course whatever its language, once per
  lesson (FR-007).
- **Masterclass in Hindi only**: lives at `/masterclass/{slug}` and `/hi/masterclass/{slug}` like any masterclass.
- **Hindi section page missing**: the Hindi courses section or Answers section is a draft or absent; Hindi lists still
  show every public course or Question (the English section stands in), as the blog does after PR #27. Items created
  only in Hindi under that draft section stay hidden until it is published (their own section is part of their public
  rule, like an article's blog).
- **English version unpublished, Hindi live**: the Hindi version becomes the lead; English readers see it at the same
  address with the notice until the English is published again.
- **Engagement on a one-language item**: likes and comments attach to the item (one target per item, whichever language
  it was created in); when the other version appears they stay attached (they are keyed by the item, not the language).
- **Old preview links of non-page types** (saved blocks): keep today's behaviour.
- **Production**: no Hindi-only content existed on 2026-12-08; no data change is needed on deploy.

## Requirements *(mandatory)*

### Functional Requirements

**One-language content gets an address (US1, US2)**

- **FR-001**: Every page kind (home sections, standard, legal, institute pages, donate, courses section, course,
  masterclass, chapter, lesson, Answers section, Question; article already) MUST be public when its own version is live
  under live ancestors of its own language, whether or not a version exists in the other language.
- **FR-002**: An item's address MUST be the same in both languages apart from the `/hi` prefix. When the English
  version exists and is public, the address is built from the English tree (today's rule, unchanged). Otherwise it is
  built from the item's own (Hindi) tree: its parent's address plus its own Latin slug.
- **FR-003**: Opening an item at the other language's address MUST show the existing version with the language notice
  (in the reader's language, naming the language shown) and mark the content's language for assistive technology;
  hreflang MUST list only languages that exist; the canonical address MUST be the shown version's.
- **FR-004**: Saving a one-language item whose address would equal another item's address MUST be refused in the admin
  with a clear message naming the clash; at read time the English-tree item wins.
- **FR-005**: When the English version of a once-Hindi-only item is published later, readers MUST see it at the same
  address (or be redirected if its slug changed) and every like, comment, bookmark and progress record MUST stay with
  the item.

**Lists, rows and totals (US1, US2)**

- **FR-006**: Every list and row of an item kind MUST hold one entry per item (not per language version): the reader's
  language version when public, otherwise the other version with a language badge (`हिंदी` / `English`). This covers
  the catalog (and its filters and paging), subject pages, learning paths, home rows and blocks (course listing,
  Q&A highlights, instructor spotlight, testimonials' course links, article list already), "Continue learning" and My
  Learning, the course page's chapter and lesson lists, a lesson's previous/next, related items, similar questions,
  the Answers list and the staff reports that count public lessons. Subjects and learning paths follow the same rule
  themselves: one created only in Hindi (or only in English) is listed once in the catalog filters, the subject and
  path lists and the home rows, and its own page answers in both languages with the notice; its name is shown in the
  language that exists.
- **FR-007**: Course totals (lessons, minutes) and course progress MUST count every public lesson of the course once,
  whatever its language.
- **FR-008**: The language badge and notice MUST use the existing components and wording, in both languages, with no
  new strings beyond what a kind lacks today.

**Search, sitemaps, cards, engagement, progress (US1, US2)**

- **FR-009**: Search (global, catalog `q`, Answers `q`) MUST find one-language items from either language, shown once,
  with the badge when in the other language; the public rules keep deciding visibility.
- **FR-010**: Sitemaps MUST list every public item once, at the addresses of the languages it exists in (a Hindi-only
  item at `/hi/...` only), with hreflang alternates only for languages that exist, as the blog does. A fallback
  address is canonical to the existing version's address.
- **FR-011**: Preview cards (social images and metadata) MUST be drawn for one-language items from the version that
  exists.
- **FR-012**: Likes, comments, bookmarks, progress and "share" events MUST accept one-language items as targets, with
  the same public rules, privacy rules and counts as today.

**Preview for every page type (US3)**

- **FR-013**: The admin's preview MUST draw a draft of every page type with that type's public layout: courses section,
  course, masterclass, chapter (shown in its course page), lesson, Answers section, Question and article, in addition
  to the types that preview today.
- **FR-014**: A preview MUST show the preview banner, MUST NOT be cached or indexed, and MUST NOT show or perform any
  writing action (likes, comments, progress, bookmarks, share events, view counts).
- **FR-015**: An expired or tampered preview link MUST show "This preview has expired"; any other failure MUST show a
  distinct "This preview couldn't be shown" message (en/hi) and log the cause for staff, without exposing details to
  the reader.
- **FR-016**: Preview MUST work for a never-saved page and for a draft whose parents are drafts.

**Guard (US4)**

- **FR-017**: An automated guard MUST create English-only and Hindi-only items of every page kind that can exist in one
  language, plus subjects, learning paths and shares, and assert that every registered public read returns each item
  for both languages with the correct shown language and fallback flag. Single pages that site setup always creates in
  both languages (home, institute, gallery, donate, blog index) are listed as explained exceptions; a new page type
  must have fixtures or an explained exception.
- **FR-018**: A check MUST fail when a public read exists that is not registered with the guard and not listed as an
  explained exception.

**Unchanged rules (all stories)**

- **FR-019**: The existing public rules MUST hold in both languages: live item, live ancestors, playable video, not left
  its playlist; a Question needs a playable video; a blog article needs its own blog live.
- **FR-020**: No public response may expose more about people than today (comment names via the short public name).

### Key Entities

- **Item**: one piece of content (a page, course, chapter, lesson, Question, article) identified across languages; it
  has one or two **language versions**.
- **Lead version**: the version whose tree defines the item's address: the English version when it is public,
  otherwise the version that exists.
- **Shown version**: what a reader of a given language sees: their language's version when public, otherwise the lead
  version, marked as a fallback.
- **Public read**: any server answer that lists or shows content to Visitors (page, list, row, feed, sitemap, search,
  card, engagement target, progress); each is registered with the guard.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of one-language items of every page kind (both directions) are reachable at both language addresses
  and appear in every list, search and sitemap of their kind (guard test, E2E for page, course and Question).
- **SC-002**: 100% of page types open a working admin preview of a draft (14 types today: home, standard, legal, blog
  index, article, institute, gallery, donate, courses section, course (incl. masterclass), chapter, lesson, Answers
  section, Question; plus any added later: a test enumerates page types).
- **SC-003**: Adding a public read without the fallback fails the test suite (demonstrated once by breaking a read).
- **SC-004**: Visitors see no slower pages: catalog, course, lesson, Answers and home API answers stay within 10% of
  their slice 018c timings at the seeded volume, and the home JS, LCP and CLS budgets hold.
  *Amended 2026-12-09 (owner):* the API part was measured over +10% (about 4–33 ms more per read on the dev VM:
  checking both languages for every item is the cost of FR-001) and accepted; the home JS, LCP and CLS budgets
  still hold. Numbers in `validation.md` § Timings; faster reads can be a later slice.
- **SC-005**: An Editor can preview a draft lesson in under 3 seconds from opening the preview panel on the dev stack.

## Assumptions

- Slugs are Latin (018b's rule), so a Hindi-only item's address is readable and stable.
- The notice and badge components and wording already exist (blog, courses, CMS pages); new strings are added only for
  kinds that lack them and for the new "preview couldn't be shown" message, in English and Hindi.
- A chapter has no page of its own (lesson URLs skip the chapter); its preview shows its course page.
- Item identity across languages is the translation key already used for progress, likes and bookmarks, so no data
  migration is needed; production has no Hindi-only content to move.
- Snippets fall back one way only today: an untranslated English subject, tag, instructor or learning path shows in
  English to Hindi readers, but the public lists of subjects and learning paths read English records only (checked
  2026-12-08), so one created only in Hindi is lost. That gap is in scope (FR-006). Tags and instructors are not
  listed on their own and appear only through the items that use them.
- Previews of saved blocks keep their own route and behaviour (slice 018a).
- Out of scope: automatic translation; changing who may publish; a "language" filter on lists.

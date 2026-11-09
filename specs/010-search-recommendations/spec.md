# Feature Specification: Search & Recommendations (Slice 010)

**Feature Branch**: `010-search-recommendations`

**Created**: 2026-11-09

**Status**: Draft

**Input**: User description: "Slice 010 · Search & recommendations. Scope: FTS + trigram index, embedding worker (multilingual-e5-small), related content, similar questions while typing, command-palette global search. Acceptance: typo queries and Hindi queries return relevant results in < 300 ms (p95). Constraints: see constitution I–IX." (see `docs/08-slice-roadmap.md` § 010, `docs/02-course-structure.md` §§ 3, 4, 7, 8, `docs/03-domain-model.md` (EMBEDDING), `docs/05-information-architecture.md` (header, command palette))

## Clarifications

### Session 2026-11-09

- Q: How hard should search try to match Hindi typed in Latin letters ("bijli ka niyam")? → A: Meaning match only; no transliteration in this slice. Hinglish queries are measured in the judged set (reported, not gated) to decide later.
- Q: Should global search also return CMS information pages (About, Goals, Donate, legal)? → A: No. Learning content only: courses, lessons, Questions, learning paths.
- Q: Should the server keep an anonymous count of zero-result searches? → A: Not now. No query is stored in this slice; a privacy-safe report belongs with slice 015.
- Q: Where is the search entry on phones? → A: A search icon in the mobile header opening a full-screen panel; the bottom tab bar stays unchanged.

## User Scenarios & Testing *(mandatory)*

Actors:
- **Visitor:** anyone not signed in. Searches, browses, sees related content.
- **Learner:** any signed-in user. Everything a Visitor does, plus suggesting questions (`/answers/ask`, slice 007).
- **Editor / Publisher:** staff who write and publish courses, lessons and Questions in `/cms-admin/`, and choose manual related courses.

Terms:
- **Searchable item:** a public course (any format: series, masterclass, text), a public lesson, a public Question
  (`/answers/{question}`) or a public learning path. "Public" means exactly what the existing public rules say: a live
  course with a live chapter and lesson, a lesson that is visible (not unavailable on YouTube, not left its playlist), a
  live Question with a playable video. Nothing else ever appears in a result, a suggestion or a related list.
- **Word match:** the item contains the typed words (or close spellings of them).
- **Meaning match:** the item is about the same thing as the query even when it shares no words with it, including across
  English and Hindi.

### User Story 1 - Global search from any page (Priority: P1)

On any page, a Visitor presses the search icon in the header (or `/` on a keyboard). A search panel opens over the page.
They type "algebra" and, while typing, see grouped results: Courses, Lessons, Answers, Paths, each with a title, a
short context line (course name for a lesson, subject for a Question) and a type icon. Arrow keys and Enter, or a tap,
open a result. "See all results" opens a full results page with a shareable address.

**Why this priority**: it is the single entry point to everything on the site and the roadmap's headline feature.

**Independent Test**: on the home page, a lesson page and `/answers`, open search by click, by `/` and on a phone; type
English, Hindi and misspelled queries; open a result with the keyboard only and with touch; open "See all results" and
share its address.

**Acceptance Scenarios**:

1. **Given** any public page, **When** the Visitor clicks the search icon or presses `/` outside a text field, **Then** the
   search panel opens with focus in the input; Escape or the close button closes it and returns focus to the icon.
2. **Given** the panel is open, **When** the Visitor types at least 2 characters, **Then** grouped results appear and update
   as they type, without the page reloading, and stale answers never overwrite newer ones.
3. **Given** results, **When** the Visitor uses ↑/↓ and Enter, **Then** the highlighted result opens; a screen reader announces
   the number of results and the active option.
4. **Given** the Hindi site, **When** a Visitor searches, **Then** the panel, groups and messages are in Hindi, and results
   link to the Hindi pages (or to the English page with the existing fallback notice when no Hindi version exists).
5. **Given** a query with no results, **When** the panel shows it, **Then** it says so and offers links to browse courses and
   answers; it never shows an error for an empty result.
6. **Given** JavaScript is unavailable or still loading, **When** the Visitor uses the search icon, **Then** it leads to the full
   results page with a plain search form, which works on its own.
7. **Given** a page that a Visitor loads without ever opening search, **Then** the search panel's code is not downloaded.
8. **Given** the panel has been used, **When** it is reopened, **Then** it lists up to 5 recent searches kept only on that device,
   with a way to clear them.

---

### User Story 2 - Typos and Hindi still find the right thing (Priority: P1)

A Visitor types "algbra", "pythn loops" or "त्रिकोणमिति" (trigonometry in Hindi). They still get the relevant course,
lesson or answer near the top. A Hindi query also finds relevant English-only content, because meaning matches work
across the two languages.

**Why this priority**: it is the slice's acceptance criterion; many learners type on phones, in Hindi, and make typos.

**Independent Test**: run a fixed, judged set of queries (English, Devanagari Hindi, misspelled, phrased as questions)
against the seeded library and check that the expected item is in the top results, within the time limit.

**Acceptance Scenarios**:

1. **Given** a query with one or two wrong letters in a word of 4 or more letters, **When** searched, **Then** items containing
   the correctly spelled word are found.
2. **Given** a Hindi (Devanagari) query, **When** searched, **Then** items with that Hindi text are found by word match, and
   items about the same topic that exist only in English are found by meaning match.
3. **Given** a query phrased as a question ("how do I solve quadratic equations"), **When** searched, **Then** items about that
   topic rank high even if they don't contain every word.
4. **Given** an item whose title contains the query words, **When** ranked against items that only mention them in body text
   or transcript, **Then** the title match ranks higher.
5. **Given** the meaning-matching part is unavailable or slow, **When** someone searches, **Then** word and typo results still
   return within the time limit, and nobody sees an error.
6. **Given** the library at the target size (see SC-002), **When** searches run, **Then** 95% return in under 300 ms at the server.

---

### User Story 3 - Search inside the catalog and the answers list (Priority: P1)

On `/courses`, the Visitor types into a search bar; the grid narrows to matching courses instantly and still respects the
chosen subject, format, level, language and duration filters. The search words go into the address, so the filtered view
can be shared on WhatsApp. `/answers` gets the same typo-tolerant and meaning-aware search in place of today's word-only
search.

**Why this priority**: the catalog search was promised in slice 003 and deferred here; `/answers` search was explicitly
deferred from slice 007.

**Independent Test**: on `/courses` combine a misspelled query with a subject filter and a sort, reload the address in a new
browser and get the same view; repeat on `/answers` with a Hindi query.

**Acceptance Scenarios**:

1. **Given** `/courses`, **When** the Visitor types a query, **Then** the course grid shows only matching public courses,
   combined with any active filters, and the address carries the query.
2. **Given** a query is active, **When** no sort is chosen, **Then** results are ordered by relevance; choosing another sort
   keeps the same matches in that order.
3. **Given** a shared address with a query and filters, **When** opened, **Then** the same results appear (also without
   JavaScript, via the server-rendered page).
4. **Given** `/answers`, **When** searched, **Then** results follow the same typo and meaning rules as global search,
   and chips and "Most liked" still combine with the query as they do today.
5. **Given** the catalog page without a query, **Then** its first-load speed and size are unchanged from before this slice.

---

### User Story 4 - Similar answered questions while typing a suggestion (Priority: P2)

A Learner on `/answers/ask` types "what is the difference between speed and velocity". Before sending, they see up to 5
already-answered Questions about the same thing, each linking to its answer. If one answers them, they don't need to send
a duplicate.

**Why this priority**: it reduces duplicate suggestions in the staff queue; useful but not on the acceptance path.

**Independent Test**: with seeded Questions, type a question that paraphrases an existing one (in English and in Hindi)
and see it suggested; type an unrelated question and see no suggestions.

**Acceptance Scenarios**:

1. **Given** the Learner has typed at least 3 words in the question title or text, **When** they pause typing, **Then** up to 5
   similar answered Questions appear under the field, ranked by similarity.
2. **Given** nothing similar enough exists, **When** they type, **Then** no suggestion box appears (no "0 results" noise).
3. **Given** a suggestion, **When** the Learner opens it, **Then** it opens in a new tab so the draft is kept.
4. **Given** suggestions appear, **Then** sending the suggestion is still allowed, and the daily limit of 3 is unchanged.

---

### User Story 5 - Related content that keeps learners going (Priority: P2)

On a course landing page, "Related courses" lists courses chosen by an Editor first and fills the remaining places with
the most similar public courses. On a Question page, "Related questions" uses topic matches first and fills the remaining
places with the most similar answered Questions. On a lesson page, a short "Answers about this topic" list shows the most
similar Questions.

**Why this priority**: it adds discovery without a new page; manual choices already exist, so this is an enrichment.

**Independent Test**: for a course with 1 manual related course and no others, see the list filled to its size with similar
courses; for a Question with no shared topics, see similar Questions; for a lesson whose topic has an answered Question,
see it listed.

**Acceptance Scenarios**:

1. **Given** a course with manual related courses, **When** its page renders, **Then** those come first in the Editor's order,
   followed by similar public courses, never the course itself, never duplicates, up to 4 in total.
2. **Given** a Question, **When** its page renders, **Then** related Questions follow today's topic rule first and are filled by
   similar Questions up to the existing count.
3. **Given** a lesson with a similar enough Question, **When** its page renders, **Then** up to 3 such Questions are listed; none
   are listed when none are similar enough.
4. **Given** related lists, **Then** they are part of the cached public page (no extra request after load) and refresh when the
   page is next rebuilt after content changes.

---

### User Story 6 - New and changed content becomes findable on its own (Priority: P1)

A Publisher publishes a new lesson. Within minutes it can be found by word, typo and meaning, in both languages, with no
manual step. When content is unpublished, hidden (YouTube unavailable, left playlist) or deleted, it disappears from
search, suggestions and related lists. Staff can see whether the search index is up to date and rebuild it.

**Why this priority**: without this, search silently goes stale; the docs require indexing on publish.

**Independent Test**: publish, edit, unpublish and delete a lesson and a Question and search after each step; mark a synced
video unavailable and search again; run the full rebuild on an empty index.

**Acceptance Scenarios**:

1. **Given** a newly published or edited item, **When** published, **Then** word and typo matches find it at once, and meaning
   matches within 5 minutes.
2. **Given** an item stops being public for any reason, **When** anyone searches, **Then** it never appears in any result, even
   before its index entry is cleaned up.
3. **Given** a Hindi translation is published, **When** searched in Hindi, **Then** its Hindi text is found.
4. **Given** staff run the rebuild command, **Then** the whole index is recreated, and search keeps answering (word match at
   least) while it runs.
5. **Given** the background worker was down, **When** it returns, **Then** missed items are indexed without staff action.

---

### Edge Cases

- One-character or empty queries: no search runs; the panel shows recent searches or browse links.
- Very long queries (over 200 characters) are cut to 200; queries made of punctuation or emoji only return nothing, without an error.
- Mixed scripts ("python में loops") are searched as typed; Hindi typed in Latin letters ("bijli ka niyam") relies on meaning match only (see Clarifications).
- Numbers and symbols that matter ("c++", "class 10", "x^2"): searched as typed, not stripped to nothing.
- A query matching hundreds of lessons: the panel shows the top few per group; the full page pages through the rest.
- Rapid typing and slow networks: only the latest query's results are shown; requests for earlier text are dropped.
- Abuse: automated clients hammering search are rate-limited per client without affecting normal typing speed.
- A course with the same title in English and Hindi appears once (one item, shown in the reader's language), not twice.
- Content whose meaning match is not computed yet still appears through word match.
- A Learner's draft text on `/answers/ask` is never stored or logged by the similar-questions feature.

## Requirements *(mandatory)*

### Functional Requirements

**Search behaviour**
- **FR-001**: The system MUST offer one search over courses, lessons, Questions and learning paths, returning only public items (per the existing public rules) in the reader's language, with the existing Hindi→English fallback.
- **FR-002**: Search MUST combine word matching (title, short description and about text, lesson body and transcript, Question text and written answer, subject and tag names) with typo tolerance and meaning matching across English and Hindi.
- **FR-003**: Ranking MUST favour title matches over body matches, exact words over near spellings, and MUST blend meaning matches so that an item that both contains the words and is about the topic ranks first.
- **FR-004**: Search MUST keep working (word and typo results) when meaning matching is unavailable, within the same time limit.
- **FR-005**: Each searchable item MUST appear once per result list regardless of how many languages it exists in.
- **FR-006**: Results MUST carry what a result row needs: type, title, context line, address in the reader's language, and a thumbnail where the item has one; never private data.
- **FR-007**: Search requests MUST be rate-limited per client at a level that normal typing never reaches.

**Global search panel**
- **FR-008**: The header MUST show a search control on every public page (desktop and mobile) that opens the search panel; `/` MUST open it when focus is not in a text field. On phones the panel fills the screen; the bottom tab bar is unchanged.
- **FR-009**: The panel MUST group results by type (Courses, Lessons, Answers, Paths), show at most 5 per group, and offer "See all results".
- **FR-010**: The panel MUST be fully keyboard and screen-reader operable (combobox/listbox pattern, focus trapped while open, focus returned on close) and meet WCAG 2.2 AA.
- **FR-011**: The panel's code MUST load only when a visitor first opens search (or shows intent, e.g. hovering or focusing the control); pages MUST NOT ship it in their first load.
- **FR-012**: A full results page MUST exist with a shareable address, a plain form that works without JavaScript, all item types with type filters, and paging. It MUST be excluded from search engine indexing.
- **FR-013**: Recent searches MUST be stored only on the visitor's device (at most 5) and be clearable; nothing about a visitor's searches is stored on the server against them (apart from short-lived rate-limit counters).

**Catalog and answers**
- **FR-014**: `/courses` MUST have a search bar whose query combines with all existing filters and sorts, is kept in the address, and renders on the server for a shared address.
- **FR-015**: With a query and no explicit sort, catalog results MUST be ordered by relevance.
- **FR-016**: `/answers` search MUST use the same search behaviour (FR-002–FR-004) and keep its existing chips, sorts and "Load more".

**Similar questions**
- **FR-017**: `/answers/ask` MUST show up to 5 answered Questions similar to what the Learner has typed (once at least 3 words are typed), only above a similarity threshold the backend decides, linking to each answer in a new tab.
- **FR-018**: Text sent to find similar questions MUST NOT be stored or logged.

**Related content**
- **FR-019**: A course's related courses MUST be the Editor's manual choices first, then the most similar public courses, up to 4, excluding itself and duplicates.
- **FR-020**: A Question's related Questions MUST keep the existing topic rule first and fill remaining places with the most similar public Questions.
- **FR-021**: A lesson page MUST show up to 3 similar public Questions when any pass the similarity threshold, and nothing otherwise.
- **FR-022**: Related lists MUST be part of the cached public page payload; similarity thresholds and list sizes MUST be decided by the backend.

**Indexing**
- **FR-023**: Publishing, editing, unpublishing, moving, deleting or hiding content MUST update the search index automatically: word data immediately, meaning data within 5 minutes.
- **FR-024**: Reads MUST re-apply the public rules at query time, so a stale index entry can never leak non-public content.
- **FR-025**: Staff MUST have a command to rebuild the whole index and a way to see how many items are indexed, pending and failed; search MUST keep answering during a rebuild.
- **FR-026**: Meaning data MUST be computed on the project's own servers; no search text or content is sent to an outside service.
- **FR-027**: Items missed while the background worker was down MUST be indexed automatically when it returns.

**Platform**
- **FR-028**: All new UI strings MUST exist in English and Hindi.
- **FR-029**: Every capability MUST be exposed through the documented public API so the future mobile app can use the same search, suggestions and related lists.
- **FR-030**: Any new running service or added memory/CPU on the production server MUST be stated and justified, and requested from the server agent through the coordination file before it can go live.

### Key Entities

- **Search document:** one entry per searchable item and language: item type and identity (shared across languages), language, the searchable text split into weighted parts (title, summary, body/transcript, subject/tags), and when it was last updated. Used for word and typo matching.
- **Embedding:** one meaning vector per item and language (the `EMBEDDING` table in `docs/03-domain-model.md`): item identity, language, vector, the version of the text and model it was computed from, and when. Used for meaning matching, similar questions and related content.
- **Index status (derived):** counts of indexed, pending and failed items, shown to staff.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a fixed, judged set of at least 40 queries (English, Hindi in Devanagari, misspelled, phrased as questions), the expected item is among the top 5 results for at least 90% of queries in each category.
- **SC-002**: With a library of 500 courses, 5,000 lessons and 1,000 Questions in both languages, 95% of searches complete in under 300 ms at the server, including 10 searches running at the same time.
- **SC-003**: Search keeps returning word and typo results within the same limit when meaning matching is switched off.
- **SC-004**: The home page's first-load size and speed stay within the existing budgets (≤ 150 KB JS, LCP < 2.0 s, CLS ≤ 0.1); the catalog's LCP stays under 2.0 s with and without a query.
- **SC-005**: On a mid-range phone over 4G, opening search for the first time shows the input ready to type within 1 second, and results appear within 0.5 seconds of the visitor pausing.
- **SC-006**: A newly published item is findable by word immediately and by meaning within 5 minutes in 100% of test runs; an unpublished item never appears afterwards.
- **SC-007**: A paraphrased duplicate of an existing answered Question (English or Hindi) is suggested on `/answers/ask` in at least 80% of a fixed test set, and an unrelated question shows no suggestion in at least 90%.
- **SC-008**: The search panel and results page pass automated accessibility checks with zero serious issues and can be used with keyboard only.

## Assumptions

- **Searchable types** are courses (all formats), lessons, Questions and learning paths. CMS information pages (About, Goals, legal, donate) and subjects are not result items in this slice; subject and tag names only help matching.
- **Transcripts** are searched (word match) when a lesson has one; meaning data uses title, summary and the start of the text, not whole transcripts.
- **Hindi typed in Latin letters** ("Hinglish") is matched only as far as meaning matching naturally handles it; no dedicated transliteration in this slice. The judged set includes a Hinglish category whose score is recorded in `validation.md` but does not gate SC-001.
- **The full results page** is part of this slice (it is the no-JavaScript path of the search icon and the "See all results" target), at `/search?q=…` under both languages.
- **Search queries are not logged** for analytics in this slice; a privacy-safe count of zero-result queries belongs with the analytics slice (015).
- **Thresholds** (typo distance, similarity cut-offs, list sizes) are backend settings tuned against the judged query set and recorded in `validation.md`.
- **Model**: meaning data uses a small multilingual model (the roadmap names multilingual-e5-small, 384 dimensions) run on our own hardware; the plan justifies its memory and CPU cost (constitution VII) and whether it runs in an existing service.
- **Library size for timing** (SC-002) is generated test data, not real content.
- Learning paths are found by title and description only.

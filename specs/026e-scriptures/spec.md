# Feature Specification: Scriptures, starting with the Bhagavad Gita (Slice 026e)

**Feature Branch**: drafted on `026b-clearer-site`; built on `026e-scriptures`

**Created**: 2026-12-13

**Status**: Draft, waiting for the owner's yes and answers to the open questions below (nothing is built yet)

**Input**: owner, 2026-12-13: "We also include a scripture section and start with bhagwat geeta in it." (same message as
026b).

**Who uses it**: readers of all ages, many on phones and many more at home in Hindi than English; older readers with weak
eyes; students who want one verse at a time; people who share a verse on WhatsApp or Telegram.

**Not in this slice**: other scriptures (the section is built to hold more, each its own step later); recitation audio (a
place for it is kept, recordings come later); commentaries by named teachers; word-by-word meanings (later step); courses
about the Gita (they stay courses and can link to verses).

## Open questions for the owner
1. **Who writes the Hindi and English meanings?** No verse-by-verse Hindi translation was found that is free to reuse
   (`research.md` R3). Proposal: plain meanings written for this site, drafted chapter by chapter and read by the owner or
   a teacher before each chapter goes live.
2. **Hindi name of the section**: "धर्मग्रंथ" (proposed) or another word.
3. **Audio**: later, recorded by the owner or a reciter who gives permission (proposed), or not at all.
4. **Order**: build 026b (menu) first, then 026e, both before 027 (due 2027-03-31)?

## What a reader sees

```
/scriptures                       धर्मग्रंथ / Scriptures: the books (Bhagavad Gita first), each a card
/scriptures/bhagavad-gita         The Gita: a short introduction, "Continue where you left off", the 18 chapters
                                  (number, Sanskrit name, Hindi and English name, verse count)
/scriptures/bhagavad-gita/2       Chapter 2: a short summary, then every verse (first line + one-line meaning), jump to verse
/scriptures/bhagavad-gita/2/47    One verse: Sanskrit large, Roman letters (shown or hidden), meaning in the reader's
                                  language first then the other, previous / next verse, share, "Read the chapter"
```
Every address also exists under `/hi/...`. The section bar (026b FR-004) shows: The Gita · Chapters · About this text.

## User Scenarios & Testing *(mandatory)*

### User Story 1 · Read a verse (Priority: P1)
**Acceptance Scenarios**:
1. **Given** `/hi/scriptures/bhagavad-gita/2/47`, **Then** the reader sees the Sanskrit verse in Devanagari at least 22 px
   with line height 1.8, the Hindi meaning, then the English meaning, and "पिछला श्लोक / अगला श्लोक".
2. **Given** the same verse in English, **Then** the English meaning comes first.
3. **Given** the last verse of a chapter, **When** the reader taps Next, **Then** the first verse of the next chapter opens.
4. **Given** a phone at 360 px with text size Larger, **Then** nothing scrolls sideways (long Sanskrit lines wrap at the
   half-verse mark).
5. **Given** a screen reader, **Then** the Sanskrit is marked `lang="sa"`, the Roman lines `lang="sa-Latn"`, and each
   meaning carries its own `lang`.

### User Story 2 · Find a verse (Priority: P1)
**Acceptance Scenarios**:
1. **Given** site search, **When** someone types "2.47", "karmanye vadhikaraste", "कर्मण्येवाधिकारस्ते" or "कर्म",
   **Then** verse 2.47 is among the first results, as kind "Verse".
2. **Given** a chapter page, **When** the reader types a verse number in "Go to verse", **Then** that verse opens.

### User Story 3 · Keep my place (Priority: P2)
**Acceptance Scenarios**:
1. **Given** a reader opened 4.7 last, **When** they open the Gita page, **Then** "Continue: chapter 4, verse 7" is the first
   button (kept in that browser; for a signed-in reader also in their account).

### User Story 4 · Share a verse (Priority: P2)
**Acceptance Scenarios**:
1. **Given** a verse page, **When** it is shared, **Then** WhatsApp and Telegram show a card with the verse reference, the
   first line in Devanagari and the meaning in that language (preview card API, kind `verse`).

### User Story 5 · Editors check before it goes live (Priority: P1)
**Acceptance Scenarios**:
1. **Given** the import of the Sanskrit text, **Then** every verse starts as Draft with its source and licence recorded.
2. **Given** an editor in the CMS, **When** they mark a chapter Reviewed after reading it against a printed edition, **Then**
   that chapter and its verses go live; draft chapters show "This chapter is being checked" to readers.
3. **Given** a meaning in only one language, **Then** the verse shows that meaning with the usual notice (ADR-0017).

### Edge Cases
- Numbering follows the common 700-verse edition (chapter 13 has 34 verses); a verse some editions add at 13.0 is shown as
  a note on chapter 13, not given a number.
- Avagraha (ऽ), dandas (। ॥) and verse numbers in Devanagari digits must render with the site's Devanagari font.
- Long compounds must not overflow: allow breaks only at the space and half-verse marks.
- An old link to a verse number that does not exist answers 404 with a link to the chapter.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: A Scriptures index, a page per scripture and a page per chapter, editable in the CMS with intros in both
  languages.
- **FR-002**: Verses stored once each (Sanskrit is one text for both languages) with: chapter, number, Sanskrit, Roman
  transliteration (generated from the Sanskrit), Hindi meaning, English meaning, optional audio, source, licence, status.
- **FR-003**: Verse pages at `/scriptures/{book}/{chapter}/{verse}`, chapter pages list all their verses.
- **FR-004**: Verses join site search (new kind `verse`), searchable by reference, Devanagari, Roman letters and meanings.
- **FR-005**: Verses join the sitemaps and preview cards.
- **FR-006**: Only Reviewed chapters are public.
- **FR-007**: Every text written for this site carries the site's credit; every imported text names its source and licence
  on an "About this text" page.
- **FR-008**: Reading place kept per browser, and per account when signed in.
- **FR-009**: Read group and phone tab bar link to Scriptures once one chapter is live (026b).

### Key Entities
- **Scripture** (a CMS page): name in both languages, introduction, About this text.
- **Chapter** (a CMS page under it): number, Sanskrit name, names and summary in both languages.
- **Verse** (a data record, not a page): see FR-002.

## Success Criteria *(mandatory)*

### Measurable Outcomes
- **SC-001**: All 700 verses imported, and the count per chapter matches the printed edition.
- **SC-002**: A verse page loads with LCP within 2.0 s on the CI phone profile and adds no JS to the home page.
- **SC-003**: Axe finds no serious issue on the index, a chapter and a verse, in both languages.
- **SC-004**: The four searches in US2 return the verse in the top 3.
- **SC-005**: Chapter 1 and 2 reviewed by the owner or a teacher before launch.

## Assumptions
- The Sanskrit text is ancient and free of copyright; the digital copy comes from a source dedicated to the public domain and
  is checked against a printed edition (`research.md` R2).
- Meanings are written for this site (question 1), so the site owns them.
- Pages follow the existing courses pattern (CMS page tree, Next.js routes, cache tag `cms`).

## Dependencies
- 026b (Read group, section bar, site-wide text size).

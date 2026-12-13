# Research: Scriptures, Bhagavad Gita (026e)

Checked 2026-12-13. Licences named here are what each source states; re-check before import.

## R1 · Structure
- **Pages vs records.** 700 verses as Wagtail pages in two languages would mean 1,400 pages and the Sanskrit copied into both
  trees by wagtail-localize. Chosen: Scripture and Chapter as CMS pages (translatable intros, page chooser, preview), Verse as
  a plain record under the chapter with both meanings side by side, edited from the chapter in the CMS. The web serves
  verse addresses from the chapter's route.
- **Numbering.** The common 700-verse edition (Gita Press numbering).

## R2 · The Sanskrit text
- The text itself is ancient: no copyright. Only a modern edition's own choices (readings, layout) could be.
- **Digital source: `github.com/gita/gita`** (JSON of the verses), listed with the **Unlicense** (public-domain dedication).
  Take the Devanagari verse text only; its translations and commentaries are by named authors and are not taken.
- A package that made the same choice (`hindu-devotional-texts`, `SOURCES.md`) notes the text was not checked against a
  printed edition. So: import as Draft, a person checks each chapter against a printed edition before it goes live.
- Roman letters: generated from the Devanagari by a script converter (IAST), a mechanical step, nothing to licence.

## R3 · Meanings (translations)
- **Hindi**: no public-domain, verse-by-verse Hindi translation was found. Gita Press, ISKCON (BBT) and the Gita Supersite
  translations are under copyright. → Write plain Hindi meanings for this site.
- **English, public domain** (free to reuse in India; the first three also in the US):
  - Annie Besant, 1895 (Wikisource, verse by verse; old English, "thou").
  - Kashinath Trimbak Telang, 1882, Sacred Books of the East vol. 8 (prose, close to the Sanskrit).
  - Edwin Arnold, "The Song Celestial", 1885 (Project Gutenberg; a poem, not verse by verse).
  - Shri Purohit Swami, 1935 (author died 1941; public domain in India).
- → Proposed: plain English meanings written for this site (old English is hard for learners), with one classic public-domain
  translation shown as an optional line with its credit, if the owner wants it.
- **Not usable**: `vedicscriptures/bhagavad-gita-data` is labelled GPL-3.0 but collects translations by living or recent
  authors; the label can't grant rights the compiler didn't have.

## R4 · Audio
Recitations online are mostly under copyright. A field for audio per verse is kept; recordings by the owner or a reciter who
gives written permission come later.

## R5 · Search
- New kind `verse` in `search.engine` (like `article`, slice 018).
- Index: reference ("2.47", "2:47"), Devanagari, Roman with and without marks (karmanye / karmaṇye), both meanings.
- Devanagari search needs the same normalisation the site already uses for Hindi (nukta, chandrabindu); Sanskrit sandhi
  means a word may sit inside a compound, so match on parts (trigram) as well as words.

## Sources
- https://github.com/gita/gita (Unlicense, per https://awesome.ecosyste.ms/projects/github.com%2Fgita%2Fgita)
- https://unpkg.com/hindu-devotional-texts@0.7.0/src/scriptures/SOURCES.md
- https://en.wikisource.org/wiki/Bhagavad-Gita_(Besant_4th)
- https://archive.sacred-texts.com/hin/sbe08/sbe0800.htm
- https://www.gutenberg.org/ebooks/2388
- https://www.github.com/vedicscriptures/bhagavad-gita-data

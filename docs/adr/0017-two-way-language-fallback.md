# ADR-0017 · Content in one language is public in both (two-way fallback)
- **Status:** Accepted · 2026-12-08 (Owner; slice 018d, research R1–R4, R6). Extends ADR-0016 from articles to every
  page kind.

## Context
Until slice 018d the site followed the English page tree: the English page was the source, a Hindi page only a
translation, and every public read started from English. A page, course, lesson or Question written only in Hindi
was therefore missing for every reader, and English-only items were found only through the English fallback. The
Owner (2026-12-08): "We can not afford to lose content for this dual language issue." Articles already worked both
ways (ADR-0016).

## Decision
- **One rule for every kind** (`core.languages`): an item is the set of its versions (one `translation_key`). Public
  lists hold **one row per item**, the *lead*: the English version when it is public, otherwise the version that
  exists (`lead()`, an anti-join, so the public rule of each kind still applies to every candidate). A reader gets
  their own language's version when it is live, otherwise the other one with `fallback: true`; every payload says
  which language it shows (`content_locale`).
- **Own tree:** a version is public only under live parents of its own language (a Hindi course under the live Hindi
  courses section). A draft Hindi section hides its Hindi-only items without hiding English ones.
- **Addresses** (`core.addresses`): an item's address is its lead's slug path, the same in both languages
  (`/x` and `/hi/x`). Two *different* items may not share an address across the two trees: page forms refuse the
  slug (`core.slugs.SlugFromTitleMixin`, "Another page already uses this address"); the item's own other-language
  version may share it. When an English version is published later under another slug, a redirect keeps the old
  address.
- **Mixed course trees** (`courses.public.course_trees`): a course's chapters and lessons are the union of its live
  versions; an item that exists in one version only is listed in its place (after the item that precedes it in its
  own version). Totals are computed over the union.
- **Engagement and progress point at the item's anchor**, its first-created version (`core.languages.anchors`), so
  nothing moves when the other language arrives; deleting the anchor moves the rows to the next-oldest version.
  Articles keep their "original" rule (ADR-0016).
- **The web shows the language**: a notice on a page shown in the other language, a small badge on cards and
  curriculum rows, `lang` on the shown content, hreflang only where both versions exist.
- **A guard** (`core.public_reads`, `core/tests/test_no_lost_content.py`) runs every registered public read for an
  English-only and a Hindi-only item of its kind, in both reader languages, and fails when either is missing.

## Alternatives
- *Keep English as the source and translate Hindi-first content into English drafts automatically*: rejected, a
  draft is not public, and machine English for a Hindi-first teacher is not what the Owner asked for.
- *Key engagement and progress by `translation_key` (a migration)*: rejected for this slice; the anchor gives the
  same stability without moving rows, and existing data already points at its English page.
- *A generic "own tree live" ancestor query for every kind*: not needed; each kind's public rule names its section.

## Consequences
- Every public read must go through the kind's public module (`courses.public`, `qa.public`, `blog.public`,
  `cms.paths`/`core.addresses`); a new read is registered in `core.public_reads` with its URL names, or the guard's
  URL walk fails.
- Lists of many items stay one query per model (`serve`, `anchors`, `course_trees`).
- Seeds (`seed_courses --hindi-only`, `seed_qa --hindi-only`) publish one-language samples for development and CI.

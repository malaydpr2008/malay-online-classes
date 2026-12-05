# ADR-0016 · Blog articles may exist in one language only
- **Status:** Accepted · 2026-12-05 (Owner; slice 018, research R2).

## Context
Every other content type follows the English page tree: the English page is the source, Hindi is a translation, and
a missing Hindi version falls back to English with a notice (slice 002). For the blog the Owner decided
(2026-12-05) that an article may be written **in English only, in Hindi only, or in both**: several writers are
Hindi-first, and forcing an English source would stop Hindi-only writing.

## Decision
- Articles live in each language's page tree under that language's `BlogIndexPage`. A one-language article is created
  directly in its language; a bilingual article is a source page plus a translation in either direction (shared
  `translation_key`).
- An article's identity is its `translation_key`. Its engagement target (likes, discussion) is its **original** live
  version, not "the English page".
- A slug names one article across both blogs (form check). `/blog/{x}` and `/hi/blog/{x}` always mean the same
  article; when the reader's language has no version, the other version is shown with a notice and its canonical URL.
- Every list shows every live article once: in the reader's language when it exists, otherwise in its original
  language with a language badge. hreflang only lists live versions.
- Only the blog follows this rule. Pages, courses, lessons, Questions and snippets keep the English-tree rule.

## Consequences
- `blog.public` holds its own symmetric `localized` logic (`listed(language)`, `original()`); the English-only helpers
  in `cms.paths` and `courses.public` are not reused for articles.
- Search indexes each live language version; an English query does not find a Hindi-only article's text (lexical per
  language), but meaning matches may.
- The sitemap and feeds list versions per language; the feed of a language contains only that language's versions.

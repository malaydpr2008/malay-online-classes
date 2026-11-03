# Contract: Blocks added in slice 003

Same rules as `specs/002-cms-core-home/contracts/blocks.md`: one backend module in `apps/api/cms/blocks/`, one
server component in `apps/web/src/blocks/`, JSON Schema generated into OpenAPI, shared options (`theme`,
`spacing`, `width`, `anchor_id`, `visible_on`) on every block, gallery fixtures in `blocks/fixtures.ts`, text
translatable. **No client components** (002 R16): interactivity is inline progressive-enhancement scripts.
Scaffold each with `/new-cms-block`.

| # | Type key | Streams | Fields | API value (beyond shared options) |
|---|---|---|---|---|
| 17 | `code` | page, lesson, tabs, columns | `language` (choice, ~20 + `text`), `filename`?, `code` (Text), `highlight_lines`? (`"3,5-7"`) | `{ language, filename, lines: [[{ c, t }]], highlight: number[] }` (R9). `c` ∈ token classes `k,s,c,n,o,f,v,t,p,x` (keyword, string, comment, number, operator, function, variable, type, punctuation, other) |
| 18 | `math` | page, lesson, tabs, columns | `latex` (Text), `caption`? | `{ latex, caption }`; web renders MathML on the server (R12). Inline: `\( … \)` in rich text (as built; no Draftail entity) |
| 19 | `table` | page, lesson, tabs, columns | `caption`?, `header_row` (bool, default true), `first_col_header` (bool), `striped` (bool), `rows` (text: one row per line, cells separated by `|`; ≤ 12 columns × 100 rows. As built: wagtail-localize cannot translate `TypedTableBlock` cells) | `{ caption, header_row, first_col_header, striped, rows: string[][] }` |
| 21 | `tabs` | page, lesson | `tabs`: 2–6 × `{ title, body: simple stream }` (rich text, callout, code, math, table, image, quote, downloads) | `{ tabs: [{ id, title, body: Block[] }] }` (R10) |
| 22 | `downloads` | page, lesson, tabs, columns | `heading`?, `items`: 1–20 × `{ document, label? }` | `{ heading, items: DocumentRef[] }` (non-public documents are dropped; empty → block omitted) |
| 6 | `course_carousel` | page only | `heading`?, `source` (`featured`·`subject`·`tag`·`manual`·`newest`), `subject`?, `tag`?, `courses`? (manual, ≤ 12), `limit` (3–12, default 8), `card_size` (`s`·`m`·`l`), `see_all` (bool) | `{ heading, card_size, cards: CourseCard[], see_all_href: string \| null }` resolved by the API (R14) |
| 7 | `path_showcase` | page only | `heading`?, `variant` (`stepper`·`cards`), `paths` (1–6 LearningPath) | `{ heading, variant, paths: (PathCard & { courses: CourseCard[] })[] }` |

Validation (`clean()`):
- `code.highlight_lines` must parse and stay within the line count.
- `course_carousel`: `subject` required for `source=subject`, `tag` for `tag`, `courses` for `manual`.
- `tabs`: 2–6 tabs, unique titles.

Lesson stream (FR-026) = rich text, callout, code, math, table, tabs, image (`figure`: image + caption), video
embed, quote, downloads, accordion. Course carousel API values also carry `subject`/`tag` (slugs or null) and
`courses` (slugs, manual source). Page streams (Home, Standard, CoursesIndex intro, Subject intro) = the 002 library + all blocks above.

Accessibility notes:
- Code: `<pre tabindex="0">` with `aria-label` "{filename or language} code"; highlighted lines use a background
  token *and* a left border (not colour only). Copy button: "Copy code" → "Copied" via `aria-live="polite"`.
- Table: `<table>` inside `<div role="region" aria-label={caption} tabindex="0">` for horizontal scroll; `<th scope>`.
- Tabs: WAI-ARIA tabs after upgrade; without JS, each panel is a section with an `<h3>`.
- Math: MathML `<math>` with `alttext` = LaTeX source.
- Carousel: `<ul>` of cards in a scroll-snap row, prev/next as links to card anchors; reduced motion removes
  smooth scrolling.

New i18n keys: `blocks.code.{copy,copied,codeLabel}`, `blocks.math.error`, `blocks.table.scrollHint`,
`blocks.downloads.{download,size}`, `blocks.carousel.{previous,next,seeAll}`, `blocks.paths.{steps,startPath}`.

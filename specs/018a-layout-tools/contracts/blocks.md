# Contract: blocks (Slice 018a)

API values of page-body blocks as they appear in `/api/v1/cms/*`, `/api/v1/blog/*` and previews. Generated into
OpenAPI from `apps/api/cms/blocks/*` (`just gen-client`); this file states the rules the schema can't.

## `section` (#38) — `SectionBlock` (pages, saved blocks) · `ArticleSectionBlock` (articles)
```jsonc
{
  "type": "section", "id": "…",
  "value": {
    "heading": { "eyebrow": "", "title": "Learn to draw", "subtitle": "", "align": "start" } | null, // null when all empty
    "layout": "1" | "1-1" | "2-1" | "1-2" | "1-1-1" | "1-1-1-1",
    "align": "start" | "center" | "end",
    "background": Image | null,
    "columns": [ { "blocks": [ /* nested blocks, saved blocks already resolved */ ] } ], // exactly layout's count
    "options": CommonOptions
  }
}
```
- The API pads `columns` to the layout's count with `{ "blocks": [] }`, so clients never count.
- A Section whose columns are all empty is **left out** of the stream.
- Nested blocks carry `options`; clients apply only `anchor_id` and `visible_on` to them.

**Web (`blocks/Section.tsx`, server):** `BlockFrame` draws the band (theme, spacing, width, anchor, visibility); with a
background it adds `relative isolate overflow-hidden`, the `Picture` (`absolute inset-0 -z-10 object-cover`,
`priority` only when `index === 0`) and the overlay (`bg-bg` at `--section-overlay`). Inside: optional heading
(`SectionHeading`), then `<div class="@container"><div class="grid gap-8 {layout} {align}">` with one `min-w-0`
child per column rendering `BlockStream nested`. Layout classes (container widths, R6):

| layout | classes |
|---|---|
| `1` | `grid-cols-1` |
| `1-1` | `@2xl:grid-cols-2` |
| `2-1` | `@2xl:grid-cols-[2fr_1fr]` |
| `1-2` | `@2xl:grid-cols-[1fr_2fr]` |
| `1-1-1` | `@3xl:grid-cols-3` |
| `1-1-1-1` | `@2xl:grid-cols-2 @5xl:grid-cols-4` |

Align: `items-start` · `items-center` · `items-end`. An empty column renders an empty `div` (keeps its grid cell; takes
no height when stacked). CSS (`globals.css`): a Section whose grid has no rendered child collapses like other empty
blocks.

## `saved_block` (#39)
No API shape: each placement is replaced by the block its saved block holds, in the request language (live Hindi →
live English → nothing; previews use latest revisions), keeping the placement's `id`. Not resolvable → omitted.

## `button_row` (#40) — `ButtonRowBlock`
```jsonc
{ "type": "button_row", "id": "…", "value": { "buttons": [Cta, …1–3], "align": "start" | "center" | "end", "options": CommonOptions } }
```
Buttons whose link resolves to nothing are left out; a row with no buttons is left out.
**Web (`blocks/ButtonRow.tsx`, server):** `flex flex-wrap gap-3` + `justify-start|center|end`, each `CtaButton`.

## `Cta` (shared button), changed
```jsonc
{ "link": Link, "style": "solid" | "outline" | "ghost" | "link", "size": "sm" | "md" | "lg",
  "icon": null | "arrow-right" | "external-link" | "download" | "play" | "whatsapp" | "phone" | "mail" | "map-pin" | "calendar" | "heart" | "book-open" }
```
Legacy stored values are mapped before serialisation (data-model.md), so clients only ever see the new values.
**Web (`components/cms/CmsLink.tsx` `CtaButton`):** `buttonClasses({variant: {solid: "accent", outline: "outline",
ghost: "ghost", link: "link"}[style], size})`; icon from `blocks/icons.ts` `BUTTON_ICONS`, `aria-hidden`, `size-5`
(`size-4` for `sm`); `arrow-right` and `external-link` after the label, others before. A legacy `primary` button
renders byte-identical markup to today's (Vitest snapshot from `main`).

## `card_style` on grid blocks
`"card_style": "plain" | "outlined" | "elevated"` on `FeatureGridBlock`, `TestimonialsBlock`,
`InstructorSpotlightBlock`, `GoalProgressBlock`, `SupportersWallBlock`. Web: `cardClasses({variant: {plain: "plain",
outlined: "outlined", elevated: "default"}[card_style], …})`. `elevated` renders today's markup exactly.

## Kit (`components/ui/card.tsx`)
`CardVariant` gains `outlined` (`border border-border bg-surface`) and `plain` (`bg-transparent`). `/dev/ui` shows every
card variant and every button variant × size, with and without an icon.

## Where each block is allowed
| Block | Page body | Article body | Section column | Columns (#33) | Saved block | Lesson / about |
|---|---|---|---|---|---|---|
| `section` | ✅ | ✅ (article variant) | ✗ | ✗ | ✅ | ✗ |
| `saved_block` | ✅ | ✅ | ✅ (not one holding a Section) | ✗ | ✗ | ✗ |
| `button_row` | ✅ | ✅ | ✅ | ✅ | ✅ | ✗ |

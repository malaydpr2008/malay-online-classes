# Research: Layout tools for editors (Slice 018a)

Decisions taken while planning. Each names what was chosen, why, and what was rejected.

## R1 · A saved block is resolved by the API and reaches clients as the block it holds
- **Decision:** the placement block `saved_block` (a snippet chooser) never reaches a client. The streams that allow it
  (`PageBodyBlock`, `ArticleBodyBlock`, the Section column streams) replace each placement, in their API
  representation, with the saved block's resolved child `{type, id, value}`; the placement's own `id` is kept so React
  keys stay stable. A placement that resolves to nothing (deleted, never published, not allowed in that spot) is left
  out (FR-016).
- **Why:** the web, the CMS preview and the future mobile app render a saved promo exactly like the same block placed
  inline: no new component, no extra request, no client code (FR-024, constitution I). "One StreamField block = one
  React component" still holds: the placement has no look of its own; the block it holds has its component.
- **Rejected:** a `saved_block` value carrying the inner block (a web component that re-enters `BlockStream`; one
  more OpenAPI union to keep in step, and every client must know the wrapper); fetching saved blocks from the web by
  id (extra request per page, caching per snippet).

## R2 · `SavedBlock` is a translatable snippet with drafts, a workflow and revisions
- **Decision:** `cms.SavedBlock(WorkflowMixin, DraftStateMixin, LockableMixin, RevisionMixin, PreviewableMixin,
  TranslatableMixin, models.Model)`: `name`, `purpose`, `content` = `StreamField(SavedContentBlock, min_num=1,
  max_num=1)`. The existing "Review before publishing" workflow is assigned to its content type
  (`WorkflowContentType`) by a data migration and asserted again by `setup_site` (as the blog does for its pages).
  Translation uses wagtail-localize's snippet translation, proven on `LearningPath` (translatable + draft state).
- **Permissions** (data migration, `docs/04-roles-permissions.md`): Admin all; Content Editor add, change, view (submits
  for review: no `publish`); Reviewer change, publish, view; Writer view only (needed by the chooser); Super Admin all.
- **Where used:** Wagtail's reference index records `SnippetChooserBlock` values inside StreamFields, which gives the
  snippet's "Usage" view and the delete confirmation listing the pages (FR-015) with no custom code. A test proves the
  index sees placements in pages, articles and Section columns.
- **Audit:** Wagtail logs create/edit/submit/publish/unpublish/delete for snippets with `RevisionMixin` (FR-014).
- **Why:** one edit reaches many pages, so it gets the same review as a page (clarification 2026-12-06).
- **Rejected:** a plain snippet that goes live on save (bypasses review); a page type holding the promo (pages have
  URLs, tree positions and SEO the promo must not have).

## R3 · Language and state of a placement
- **Decision:** a placement stores the English source's pk (choosers list the default locale). The API resolves the
  placement's `translation_key` in the request language: the **live** Hindi version if it exists, else the live English
  version, else nothing. In a preview request (a context variable set by `cms.views` preview endpoints) it uses each
  version's latest revision instead, so a Reviewer previewing a page sees draft promo changes (spec edge case).
  Resolution is batched per stream: one query for every placement on the page (R10).
- **Rejected:** relying on wagtail-localize to rewrite chooser ids in translated pages (it does for synchronised
  snippet fields, but the English-fallback rule and the preview rule still need the resolver; one rule in one place).

## R4 · Site refresh after a saved block changes
- **Decision:** `cms.signals` schedules the existing revalidation on Wagtail's `published` and `unpublished` signals for
  `SavedBlock` and on its `post_delete`. Every CMS read carries the `cms` tag, so all pages using it refetch (FR-013,
  SC-005) without tracking which ones.
- **Rejected:** per-page revalidation through the reference index (more moving parts; the tag purge already meets the
  10 s rule and is what nav, footer and testimonials use).

## R5 · Nesting rules
- **Decision:** depth is bounded by construction. `SavedContentBlock` (what a saved block may hold) is the page library
  minus page-level blocks (Hero, Announcement, Continue learning) and minus `saved_block`. `SectionContentBlock` (a
  Section column) is the page library minus page-level blocks, `section` and `columns`, plus `saved_block`.
  `ArticleSectionContentBlock` is the article set minus `section`, plus `saved_block`. A placement inside a Section
  whose saved block holds a Section is refused by the Section's `clean()` (message names the saved block) and dropped by
  the resolver at render time (the saved block may change after the page was saved).
- **Why:** sections don't nest, saved blocks don't contain saved blocks, and nothing loops (FR-006, FR-010, US3-6).
- **Rejected:** a depth counter at render time only (an editor would publish something that silently disappears).

## R6 · Section layout: CSS grid with container queries
- **Decision:** the Section's inner wrapper is a size container (`@container`, Tailwind v4 built-in); the grid's column
  template switches on the container width, not the viewport: below 40 rem one column; from 40 rem ½+½, ⅔+⅓, ⅓+⅔
  and ¼×4 (as 2×2) side by side; ⅓×3 from 48 rem; ¼×4 as four from 64 rem. Vertical alignment maps to `items-start |
  items-center | items-end`. Columns use `min-w-0` so carousels and tables scroll inside their column.
- **Why:** the same block stacks sooner inside the narrow article column and inside a `narrow` width (FR-003, article
  clarification) with zero JavaScript; container queries are supported by every browser the site targets.
- **Rejected:** viewport breakpoints (a Section in an article would squeeze four quarters into 720 px); a layout per
  page type.

## R7 · Background photo: theme overlay at a fixed strength proven by the contrast test
- **Decision:** the photo is a `<Picture>` absolutely positioned behind the content (`object-cover`, `sizes="100vw"`),
  covered by an overlay in the Section theme's own background token at a fixed opacity `--section-overlay` (one value
  in `tokens.css`). `tokens-contrast.test.ts` gains a case per theme × light/dark: text, muted text, link, the solid
  and outline button colours and the focus ring must reach AA against the overlay blended over pure black **and** pure
  white (worst cases for any photo). The opacity is the smallest value that passes, rounded up (expected 0.88–0.92).
  The photo is lazy unless the Section is the page's first block (then `priority`, as the Hero), so it never becomes a
  late LCP element; its box is the Section's own box, so nothing shifts while it loads (CLS).
- **Why:** AA holds for any photo with no editor control (FR-005, SC-003).
- **Rejected:** an editor-chosen overlay strength (breaks AA); text shadows (not a contrast guarantee).

## R8 · Buttons: one `Cta` shape with style, size and icon; legacy values normalised on read
- **Decision:** `CtaBlock` (component `Cta`) becomes `{link, style: solid|outline|ghost|link, size: sm|md|lg, icon:
  <name>|null}`; defaults solid, `lg`, no icon. `CtaBlock.to_python`/`bulk_to_python` map stored legacy values:
  `primary` → solid + `lg` + `arrow-right`; `secondary` → outline + `lg` + none. Because every read (pages, revisions,
  translation sources, previews, the editor form) goes through `to_python`, no StreamField data migration is needed and
  nothing changes visually (FR-018). Saving a page writes the new values. `seed_cms`/`institute.content` write new values.
- **Icons:** a fixed list `BUTTON_ICONS` in `cms/blocks/common.py` (arrow-right, external-link, download, play,
  whatsapp, phone, mail, map-pin, calendar, heart, book-open), mapped to Lucide components in
  `blocks/icons.ts` (WhatsApp → `MessageCircle`, already used by the institute); a unit test keeps both lists equal
  (as `FEATURE_ICONS`). Arrows (`arrow-right`, `external-link`) sit after the label, others before; icons are
  `aria-hidden`.
- **Kit mapping:** solid → `accent`, outline → `outline`, ghost → `ghost`, link → `link` in `buttonClasses()`; sizes
  map 1:1 (`sm` 36 px, `md` 44 px, `lg` 48 px). `CtaButton` gains `size` from the value. A themed band already scopes
  the tokens, so each style adapts to brand, dark and gradient without new classes.
- **Rejected:** a StreamField data migration (touches every revision and translation source for a rename; the read
  shim is smaller and safer); keeping `primary/secondary` and adding fields (two vocabularies for one choice).

## R9 · Card styles through `cardClasses()`
- **Decision:** `cardClasses()` gains variants `outlined` (border, surface, no shadow) and `plain` (no border, no
  background, no shadow; padding kept by the caller); today's `default` is the editor's **elevated** (and stays the
  kit default). A shared `CardStyleBlock` choice (`card_style`: plain · outlined · elevated, default elevated) joins
  Feature grid, Testimonials, Instructor spotlight, Goal progress and Supporters wall; their components pass it through
  a small map. Instructor spotlight `single` ignores it (it is not a grid).
- **Rejected:** per-card styles (inconsistent rows); new shadow tokens (existing `shadow-sm`/`shadow-md` suffice).

## R10 · API cost of saved blocks
- **Decision:** the stream representation collects every placement id on the page (including inside Section columns)
  first, loads the needed `SavedBlock` rows and their translations in one query keyed by `translation_key` and
  locale, then substitutes. A pytest query-count test holds the count constant from 1 to 10 placements; SC-006 is
  timed on the sample landing page (validation.md).
- **Rejected:** a per-placement `get()` (N queries); caching saved blocks separately (the page response is already
  cached by ISR and purged by tag).

## R11 · Section in articles
- **Decision:** `ArticleSectionBlock` (API component `ArticleSectionBlock`, stream type name `section` in both streams)
  differs from `SectionBlock` only in its column content (R5). The article page's body column is the container, so the
  band stays in the text column and its grid stacks sooner (R6). The web `Section` component handles both shapes.
- **Rejected:** a full-bleed band breaking out of the article column (it would cover the desktop table of contents).

## R12 · Button row (#40)
- **Decision:** library block `button_row`: `buttons` = 1–3 `CtaBlock(optional=False)`, `align` start · center · end,
  shared options. Allowed in page bodies, article bodies, Section columns, Columns (#33) columns and saved blocks.
  Rendered as a wrapping flex row with the kit gap; on phones buttons keep their size and wrap.

## R13 · Saved block preview
- **Decision:** `SavedBlock.serve_preview()` stores the unsaved block JSON from the admin form in the cache under a
  random token (10 minutes, like page previews' max age) and returns a small redirect page to the web route
  `/{locale}/cms-preview/saved-block?token=…`, which reads `GET /api/v1/cms/saved-block-preview/?token=` (no-store) and
  renders the block with `BlockStream` inside the normal site shell, so Reviewers see it in the real design, light or
  dark. The endpoint is staff-only by token (like `cms_preview`), never cached.
- **Rejected:** a Django template preview (would not look like the site); no preview (Reviewers would approve blind).

## R14 · Reference page and checks
- **Decision:** `seed_cms --layout-sample` (dev/CI only, `core.seeding.refuse_in_production`, idempotent) publishes a
  saved block "Sample promo" (en + hi) and a `StandardPage` `/landing-sample` (en + hi) built only from library blocks:
  hero, every Section layout, themes default/muted/brand/accent/dark/gradient, one background photo, every button
  style and size, every card style, the button row, the saved block. The CI stack runs it next to `--gallery-sample`.
  The route joins `e2e/helpers/routes.ts` (group `layout`) so axe runs it en/hi × light/dark, and a gating Lighthouse
  leg `landing` checks LCP/CLS (SC-004).
- **Visual non-regression (SC-002):** Vitest renders every block that had buttons or cards with legacy fixture values
  and asserts the markup is identical to the pre-slice markup (snapshots taken on `main` in the first task);
  `just ui-shots home-shell institute donate blog` before/after are compared at wrap-up and recorded in validation.md.
- **Rejected:** pixel baselines in CI (fonts and rendering differ between machines; the markup check is exact).

## R15 · No new reader-facing strings, no new dependency
- **Decision:** every new reader-facing text is editor content. The only new message keys are labels on the saved
  block preview route (`cms.savedPreview.*`, en + hi). `/dev/blocks` and `/dev/ui` labels stay English (dev only, as
  today). No npm or Python dependency is added.

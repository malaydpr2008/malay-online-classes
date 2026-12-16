# Implementation Plan: Sutra design (Slice 026f)

**Branch**: `026f-sutra-design` | **Date**: 2026-12-16 | **Spec**: [spec.md](./spec.md) | **Mockups**: [mockups/index.html](./mockups/index.html)

**Status**: Draft design plan for the owner's review. Tasks (`tasks.md`) are written after the owner's yes and answers.

## Summary
One style, "Sutra", for every public, learner, Shreeji Tutorials and admin screen: the same brand colours and fonts, a
4 px spacing scale, one tile shape on a 12-column bento grid, three density levels, a title bar for inner pages, and the
same look in the Wagtail admin and its preview. The space saving comes from spacing and layout; reading text stays large.

## Technical context
- Web: Next.js 16 App Router, Tailwind v4 tokens in `apps/web/src/styles/tokens.css`, shadcn-style components in
  `apps/web/src/components/ui/` (ADR-0015), next-intl en/hi, next-themes.
- API and admin: Django 5.2, Wagtail 8.1 headless, StreamField blocks in `apps/api/cms/blocks/`, admin look in
  `apps/api/workspace/static/workspace/workspace.css` and `workspace/templates/wagtailadmin/`.
- Budgets (CI): home JS at most 153,600 B, LCP at most 2.0 s, CLS at most 0.1; AA contrast test
  `tests/unit/tokens-contrast.test.ts`.

## 1. Tokens (`tokens.css`)

### Spacing (4 px base)
`--space-0..12`: 0, 2, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 96 px.

| Use | Phone | Computer |
| --- | --- | --- |
| Page side padding | 16 | 24 |
| Gap between tiles (`--gap`, compact) | 16 | 24 (comfortable 24/24, dense 12/12) |
| Padding inside a tile (`--pad`) | 16 | 16 (comfortable 24, dense 12) |
| Section spacing presets (block "spacing") | none 0 · S 16 · M 24 · L 40 | none 0 · S 24 · M 40 · L 64 |
| Content width | 100 % | up to 1280 px (was 1152); prose 68ch |

Old BlockFrame values map: `sm`→S, `md`→S (new default), `lg`→M, `xl`→L.

### Grid
12 columns at 960 px and up, 6 at 640 to 959 px, 2 below 640 px, using container queries so a block inside a narrow column
behaves like a phone block. Spans: S 3, M 4, L 6, XL 8, Full 12 (tablet: S 2, M/L 3, XL/Full 6; phone: S 1, others 2).

### Shape and depth
Tile radius 14 px (was 16), control radius 10 px, chips fully round; 1 px line `--line`; shadows only on hover, menus and
dialogs.

### Colour
Core navy `#0B1B3F` and saffron `#F59E0B`, light and dark sets unchanged. Added: `--paper` (warm off-white page),
`--surface-2`, `--saffron-soft`, status softs (success, warning, danger, info) and six subject tints (Maths, English, Art,
Computers, Science, Hindi), each in light and dark, added to the contrast test with their text colours.
Rules: at most one ink tile and one saffron tile per screen height; tints only for course covers, subject icons and
program cards.

### Type
| Token | Phone | Computer | Notes |
| --- | --- | --- | --- |
| display | 30/36 | 44/48 | Home and campaign heroes only (was up to 60) |
| h1 (page title) | 24/30 | 30/36 | title bar |
| h2 (section) | 19/26 | 21/28 | |
| h3 (tile title) | 17/24 | 17/24 | |
| body | 17/27 | 17/27 | Hindi 18/31 (line 1.7) |
| nav, panels, footer | 16 | 16 | 026b FR-007 |
| small | 14 | 14 | Hindi 15 |
| label (tab bar, chips) | 13 | 13 | minimum anywhere |
Headings: Fraunces + Noto Serif Devanagari (owner, 2026-12-16), `display: optional`, not preloaded on routes that do
not show a display heading; body: Inter + Noto Sans Devanagari. Hindi headings line-height 1.45, no negative letter spacing.
The 026b Text size setting (Normal, Large, Larger) scales the root size; every value above is in rem.

### Density
`[data-density]` on the page wrapper sets `--pad`, `--gap`, `--row` and `--ctl`:

| Level | Row | Control (computer / phone) | Pages |
| --- | --- | --- | --- |
| Comfortable | 56 | 40 / 44 | lesson, article, verse and chapter, Shreeji Tutorials public page, sign-up |
| Compact (default) | 48 | 40 / 44 | home, catalog, course, answers, blog list, search, donate, My Learning, profile pages |
| Dense | 40 | 36 / 44 | institute work area, `/dev` pages, the Wagtail admin |

## 2. Components (`components/ui/`)
New or reshaped, all server-renderable unless noted:
- `Tile` (tone, emphasis, padding by density), `BentoGrid` and `Span` (container-query grid).
- `TitleBar` (breadcrumb, title, actions, optional `SectionBar` with wrapping tabs; replaces page heroes).
- `StatStrip` (numbers in one line, inside a tile).
- `Chip`, `Segmented` (two to four options, used for view, filters, settings).
- `DataList` (rows with icon, two lines, trailing meta) and `DataTable` (40 px rows; becomes labelled two-line rows under
  640 px).
- `AppShell` (side rail at 960 px and up, section bar on phones) for the institute work area.
- `SiteHeader` (56 px computer, 52 px phone; 026b groups with drop-down panels; search pill; language; account) and
  `TabBar` (60 px, labels 13 px). Group panels are a route-local client island, as today's Menu.
- Existing `Button`, `Card`, `Input`, `Dialog` keep their APIs; sizes follow `--ctl`.

## 3. CMS blocks (`cms/blocks/`, `components/blocks/`)
- **Look settings**: one `LookBlock` StructBlock in every block, `collapsed=True` (Wagtail 7.1) inside a settings layout
  (7.3): span, tone, spacing, emphasis. Today's `theme`, `spacing`, `width` move into it with a data migration
  (`theme`→tone; `width` narrow/default/wide→span L/Full/Full with prose width). `anchor_id` and `visible_on` stay.
- **BlockFrame** becomes `BlockTile`: renders the tile, its span and spacing; full-bleed bands only for tone changes.
- **Section #38**: new layout `bento`; children use their own span.
- **Hero #1**: variant `split` (default for new pages): display headline tile XL + one or two side tiles from child blocks
  (Continue learning, a verse, a notice). Variant `centred` kept.
- **Stats #5**: variant `strip`.
- **Lists** (Course carousel #6, Article list #37, Program cards #26, Testimonials #10): grid by span; one item renders as a
  wide tile; "See all" in the heading row.
- **New block (small)**: "Verse" (shows a Scriptures verse by reference) when 026e lands; drawn in the mockup.
- **Summaries**: `label_format` on every block so collapsed cards read "Hero · split tile · Learn anything…".
- **Block picker**: groups Layout, Text and media, Learning, Institute and support; `BLOCK_HELP` lines rewritten for
  purpose words; `just block-shots` regenerates `block-previews/*.jpg` in Sutra.

## 4. Screens (each drawn in the mockup)

Each module is being refined page by page in [modules.md](modules.md); that file wins where the two differ.

| Area | Screen | Main change |
| --- | --- | --- |
| Public | Home | bento: split hero with stat strip, Continue learning, verse, courses, Shreeji tile, blog, FAQ, donate |
| Site frame | Header and Learn panel, Search, Your menu, Phone menu sheet, Footer | 026b groups as panels with a next-step tile; grouped search with empty state; your menu with settings and staff links; footer with real switches ([modules.md §1](modules.md#1-site-frame)) |
| Public | Courses catalog | chips filter row, grid or list view, no empty first screen |
| Public | Course | title bar; curriculum beside a Continue tile and teacher tile |
| Public | Lesson | video first, outline rail (sheet on phone), prose 68ch, one control bar |
| Public | Scriptures verse (026e) | section bar of chapters, verse tile, both meanings side by side |
| Public | Answers, Blog, Donate, Sign in | title bar + compact lists or two tiles side by side |
| Learner | My Learning | Continue tile, week strip, in-progress rows with bars, saved |
| Shreeji Tutorials | Public page | story in two screens: tile with numbers, family door, teachers, programs, visit-us tile |
| Shreeji Tutorials | Work: Today, Students, Documents (and the other work screens) | app shell, dense rows, toolbars, phone rows with labels |
| Admin | Dashboard | quick actions row, waiting counts, KPI tiles, Hindi to update, recent edits table |
| Admin | Page editor | slim block cards with layout pictures, Look chips, preview panel beside it |
| Admin | Block picker | grouped picture grid with purpose search |
| Admin | Listings | 40 px rows, filters bar, status chips |
| Admin | Preview `/cms-preview` | same components + preview bar |

Screens not drawn one by one (profile pages, paths, masterclass, search, auth sub-pages, institute registrations, people,
details, history, courses, batches, form, registration and apply pages) reuse these patterns: title bar + tiles for
reading pages, app shell + DataTable/DataList for work pages, a centred form tile for single forms.

## 5. Admin (`workspace`)
- `workspace.css`: Wagtail CSS variables for the Sutra palette (already navy), radius 10/14, compact listing row height
  40 px, header 52 px, panels as tiles; dark mode follows Wagtail's own.
- Dashboard (`home.html`, `panels/*.html`): CSS grid of panels using the same spans (quick actions Full; waiting counts S;
  KPIs XL; Hindi to update S; recent edits Full).
- StreamField cards: CSS on Wagtail's block header (icon, label, summary), layout picture from the block's preview image as a
  thumbnail, Look chips from the settings group's summary.
- Preview panel: opened by default on page types with blocks, at phone width; the headless preview URL takes `device`,
  `lang` and `theme` parameters so the switches work inside the panel.
- No copied core Wagtail templates beyond the ones already overridden; everything else through CSS and hooks.

## 6. Preview (`/cms-preview`)
`cms-preview/page.tsx` already renders drafts with the live components (`CmsPageView`, `CourseView`, `LessonView`,
`ArticleView` and others), so they get Sutra with the site. Change only the banner: a sticky `PreviewBar` (draft notice,
device, language, theme, back to editor), which also reads `device`, `lang` and `theme` from the URL. `saved-block`
preview renders the block alone in a phone-width tile.

## 7. Phases
1. **Foundation** (before 027 if the owner agrees): tokens, Tile, BentoGrid, TitleBar, SiteHeader and TabBar with 026b's
   groups and text size, BlockTile and Look settings with the data migration, Hero split, Stats strip, Home, Catalog,
   Course. `/dev/ui` and `/dev/blocks` show every option.
2. **Every other public and learner screen**, then the Shreeji Tutorials public page and the work area (AppShell,
   DataTable, DataList).
3. **Admin and preview**: workspace.css density, dashboard grid, block cards, block picker pictures, preview bar and panel
   switches.
Each phase ships on its own PR, passes `/ui-review` in en/hi, light/dark, at 360/768/1366 px, and holds the budgets.

## 8. Risks
- **Busy pages**: guarded by the tone rules (one ink, one saffron per screen height) and defaults (most blocks span Full
  with tone surface until an editor changes them).
- **CLS from fonts**: `display: optional`, metric-matched fallbacks; measure on home before turning serif on.
- **JS budget**: grid and tiles are CSS only; group panels reuse the existing Menu island.
- **Data migration of block options**: dry run on a copy of production content; old values keep rendering until migrated.
- **Wagtail upgrades**: CSS on documented variables and classes only.

## 9. Constitution and docs to update when built
`docs/05-information-architecture.md` § Visual language (replace "generous whitespace" with Sutra), `docs/06-cms-blocks.md`
(Look settings, Section bento, Hero split, Stats strip), an ADR for "Sutra design system" and the Look settings migration.

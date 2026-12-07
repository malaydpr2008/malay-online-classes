# 06 · CMS Block Library

Content is built from **StreamField blocks** in Wagtail. Each block has exactly one React
component in `apps/web/src/blocks/<BlockName>.tsx`, registered in `blocks/registry.ts`. Use the
`new-cms-block` skill to scaffold all the pieces at once.

## Status (slice 018a)
Built: **38 Section**, **39 Saved block**, **40 Button row**, button styles and card styles (see "Layout tools" below).
Editors choose and arrange; the tokens decide the look. Existing pages keep their look: stored `primary` buttons read as
solid / large / arrow, `secondary` as outline / large; grid blocks default to the `elevated` (current) card. Contract:
`specs/018a-layout-tools/contracts/blocks.md`.

## Status (slice 017)
Built: **28 Contact & map** (`contact_map`: the Partner institute's address, hours, WhatsApp, Call and "Get directions";
**no embedded map**: directions open Google Maps, owner 2026-12-04) and new **36 Institute gallery**
(`institute_gallery`: tabs for institute photos, student work with a CSS-only program filter, and films that load on
tap, read from the live `/institute/gallery` page; renders nothing until that page is live with items). `LinkBlock`
gains a fourth target, **Call the partner institute** (`tel:` from the record). Feature grid gains `heading_level`
(`h3` for a group inside a section; cards one level below). Gallery photos showing students need a ticked "guardian's
consent is recorded" before they save. Contract: `specs/017-institute-page/contracts/blocks.md`.

## Status (slice 016a)
Blocks are built from the component kit (`apps/web/src/components/ui/`, ADR-0015): block headings use
`SectionHeading` (one size scale; heading rows with "See all" use its `action`), cards use `cardClasses()`, buttons
`buttonClasses()`. Blocks stay server-only: never import `ui/client/*` (ESLint). Colours only from tokens
(`ui-tokens-guard.test.ts`).

## Status (slice 016)
`LinkBlock` has a third target, **WhatsApp chat with the partner institute** (exactly one of page, URL, WhatsApp):
the API resolves it to the Partner institute's `wa.me` link in the request language, or drops it without a number.
CTA banners leave hidden buttons out of their API value. The default home places the Shreeji Tutorials **band**: four
consecutive `accent` sections (3 Heading, 5 Stats, 9 Instructor spotlight `chosen`, 23 CTA banner `simple`) with
spacing `sm`/`none`/`none`/`sm`; unspaced accent sections get an even gap and blocks with nothing to show take no
space (globals.css). Path showcase may be empty. Composition: `specs/016-public-redesign-home/contracts/home-composition.md`.

## Status (slice 009)
Built: 24 UPI donation card (`full` | `compact`), 25 Impact / goal progress, 9 Instructor spotlight (`single` | `grid`),
30 Logo / partner strip and new block 35 Supporters wall (`specs/009-donations-goals-about/contracts/blocks.md`). The UPI
link, iOS app links, amount links and goal percentages come from the API; the QR is drawn on the web server (`uqr`); the
shell script's `upi` handler swaps in the iOS app buttons. Block 11 (Timeline / Goals) was already complete. Pages only.

## Status (slice 007)
Block 8 (Q&A highlights) is built: "latest" or chosen Questions, 3–6 cards resolved by the API, page streams only (not
lessons), a server component with no client code. The default home composition has it after the feature grid; it
renders nothing until a Question is published.

## Status (slice 004)
Block 14 (Video embed) gained a "From the video library" source next to YouTube links; library videos play our
player inside `/embed/video/{token}` after a press (`specs/004-video-pipeline/contracts/blocks.md`). Hero
`video-bg` stays deferred (home LCP/JS budgets).

## Status (slice 003)
Slice 003 added blocks 6, 7, 17, 18, 19, 21, 22 and an "Image" block (lesson subset)
(`specs/003-course-catalog/contracts/blocks.md`). Table rows are translatable text (one row per line, cells
separated by `|`); inline maths in rich text is written `\( … \)`; course carousel and path showcase are
resolved by the API and allowed on pages, not in lessons.

## Status (slice 002)
Built: blocks 1–5, 10–16, 20, 23, 29, 32, 33 (backend `apps/api/cms/blocks/`, web `apps/web/src/blocks/`,
contract `specs/002-cms-core-home/contracts/blocks.md`). Deferred: Hero `video-bg` and uploaded-video
embeds (slice 004); blocks 6–9, 24–28, 30, 31 arrive with their slices. All blocks render on the server
with no client JavaScript: the lightbox uses native popovers, the video facade a tiny inline script. Gallery: `/dev/blocks` (dev/CI builds).

## Shared block options (every block)
| Option | Values |
|---|---|
| `theme` | `default` · `muted` · `brand` (navy) · `accent` (saffron tint) · `dark` · `gradient` |
| `spacing` | `none` · `sm` · `md` · `lg` · `xl` (top/bottom) |
| `width` | `narrow` (prose) · `default` · `wide` · `full-bleed` |
| `anchor_id` | optional, for in-page links |
| `visible_on` | `all` · `desktop` · `mobile` |

Text inside blocks is translatable (wagtail-localize). Images use Wagtail renditions (AVIF/WebP)
and **require alt text**.

## Help in the block picker (slice 018b, built; owner, 2026-12-06)
Editors choosing a block from the "+" picker see what it is and what it looks like before adding it.
- **Description:** every block (the catalogue, layout tools, lesson and article blocks) has a one-line sentence in
  `BLOCK_HELP` (`apps/api/cms/blocks/help.py`, one file the Owner can reword): what it is for, in plain words.
  Every body stream applies it to its children; Wagtail shows it with the preview in the picker.
- **Example picture:** hovering or focusing a block shows a **screenshot of that block as the website draws it**
  (light theme, desktop width, English), taken from its `/dev/blocks` example. The block's `preview_template`
  only shows that picture; Wagtail can't draw our blocks itself (they are React components). Screenshots live
  under the API's static files (`cms/static/cms/block-previews/{type}.jpg`, about 640 px wide), one per block,
  retaken by `just shots-up` (dev VM) then `just block-shots` (host); `cms/tests/test_picker_help.py` fails if a
  block has no sentence or no picture.
- **Seeing it in place:** the editor's side **Preview** panel keeps showing the whole page live, as now.
- New blocks get both through `new-cms-block`.

## Catalogue
| # | Block | Variants | Typical use |
|---|---|---|---|
| 1 | **Hero** | `centered` · `split-image` · `gradient-mesh` · `video-bg` (muted, poster first) | Top of home and landing pages |
| 2 | **Rich text** | prose with headings, lists, links, inline math | Articles, policy pages |
| 3 | **Heading + intro** | eyebrow, title, subtitle, alignment | Section starters |
| 4 | **Feature grid** | 2/3/4 columns · icon / image / numbered | Why us, benefits |
| 5 | **Stats counter** | 2–4 stats, count-up animation | Trust strip, impact |
| 6 | **Course carousel** | source: `featured` · `subject` · `tag` · `manual` · `newest`; card size S/M/L | Home, subject pages |
| 7 | **Learning-path showcase** | stepper · cards | Home, paths |
| 8 | **Q&A highlights** | latest / manual, 3–6 items | Home |
| 9 | **Instructor spotlight** | single (big) · grid | About, home |
| 10 | **Testimonials** | carousel · masonry wall · single quote | Social proof |
| 11 | **Timeline / Goals** | vertical · horizontal; status per item (done / in progress / planned) | Our goals, history |
| 12 | **Image + text split** | image left/right, optional CTA | Storytelling |
| 13 | **Gallery** | grid · masonry · lightbox | Institute photos |
| 14 | **Video embed** | any VideoAsset or YouTube; optional caption | Pages, articles |
| 15 | **Quote / Pull quote** | with author and avatar | Articles |
| 16 | **Callout** | `note` · `tip` · `warning` · `important` · `exam-tip` | Lessons |
| 17 | **Code** | language, filename, line highlights | Computer courses |
| 18 | **Math** | KaTeX block | Maths and science lessons |
| 19 | **Table** | striped, responsive scroll | Notes, fee tables |
| 20 | **Accordion / FAQ** | outputs FAQPage JSON-LD | FAQ sections |
| 21 | **Tabs** | 2–6 tabs of nested simple blocks | Comparisons, multi-language notes |
| 22 | **Download / Resource list** | document cards with size and type | Lessons, pages |
| 23 | **CTA banner** | `simple` · `with-image` · `gradient`; up to 2 buttons | Section breaks |
| 24 | **UPI donation card** | QR (generated from the VPA in SiteSettings) + "Pay with UPI app" deep link (mobile) + copy VPA + suggested amounts | Donate page, footer of articles |
| 25 | **Impact / goal progress** | goal title, target, current (manual), progress bar | Donate page |
| 26 | **Program card(s)** | offline programs with fees, timings, "Enquire" / WhatsApp | Institute page |
| 27 | **Enquiry form** | fields configurable; creates an `Enquiry` | Institute, contact |
| 28 | **Contact & map** | address, hours, phone, WhatsApp, "Get directions" link to Google Maps (no embedded map, slice 017) | Contact, institute |
| 29 | **Announcement bar** | info / success / urgent; dismissible; date range | Site-wide (snippet) |
| 30 | **Logo / partner strip** | grayscale → colour on hover | About |
| 31 | **Newsletter signup** | inline · card | Footer, articles |
| 32 | **Divider / spacer** | line · dots · wave · space | Layout |
| 33 | **Columns** | 2/3 columns of nested simple blocks | Layout |
| 34 | **Continue learning** | optional heading; empty for Visitors, filled in the browser for Learners with a course in progress (slice 005) | Home |
| 35 | **Supporters wall** | donors who asked to be shown and an Admin approved: name, message, month (never an amount) | Donate page |
| 36 | **Institute gallery** | tabs: institute photos, student work (filter by program), films (play on tap); from `/institute/gallery` | Institute page |
| 37 | **Article list** (slice 018, built) | source: `latest` · `category` · `tag` · `manual`; 3–6 cards; grid · list; "More articles"; nothing while the blog is a draft | Home ("From the blog"), articles, any page |
| 38 | **Section** (slice 018a, built) | optional heading; layout `1` · `1-1` · `2-1` · `1-2` · `1-1-1` · `1-1-1-1` (stack on phones, follow the width they have); align top · centre · bottom; optional background photo under the `--section-overlay` token; 1–4 column streams | Landing pages, articles (text column) |
| 39 | **Saved block** (slice 018a, built) | a chooser for a `SavedBlock` snippet (one block, reviewed like pages, translated); the API sends the block it holds, live version, reader's language else English, else nothing | Any page, article or Section column |
| 40 | **Button row** (slice 018a, built) | 1–3 buttons (style, size, icon); align start · centre · end | Pages, articles, Columns, Section columns |

**Lesson-only subset:** Rich text, Callout, Code, Math, Table, Tabs, Image, Video embed, Quote,
Download list, Accordion. These keep lessons consistent and printable.

**Article block set (slice 018, built: `ArticleBodyBlock`):** the lesson subset plus Heading + intro, Image + text split, Gallery, Columns,
Divider, CTA banner, Course carousel, Article list and UPI donation card. Page-level blocks (Hero, Announcement,
Continue learning, institute and donation-page blocks) stay out of articles.

## Layout tools (slice 018a, built; owner, 2026-12-05)
More layout freedom for editors **inside** the design system: editors choose and arrange, the tokens decide the look.
No free colours, fonts or sizes (AA contrast, Devanagari line-height and the JS budget stay guaranteed).
- **Section** (#38) extends what block 33 Columns does (Columns stays for existing content).
- **Saved block** (#39): edit it once (Saved blocks menu, submitted for review); every page placing it shows the new
  live version after publishing (the website refetches, 10 s rule). A saved block can't hold Hero, Announcement,
  Continue learning or another placement.
- **Button styles** for every CMS button (hero, CTA banner, image + text, button row): `solid` · `outline` · `ghost` ·
  `link`, sizes S/M/L, optional icon from a fixed list (arrows after the label, others before).
- **Card styles** for feature grid, testimonials, instructor spotlight (grid), goal progress and supporters wall:
  `plain` · `outlined` · `elevated` (default).

| Where | Section | Saved block | Button row |
|---|---|---|---|
| Pages (`PageBodyBlock`) | ✓ (columns: page set minus Hero, Announcement, Continue learning, Section, Columns) | ✓ | ✓ |
| Articles (`ArticleBodyBlock`) | ✓ in the text column (columns: article set minus Section, Columns) | ✓ | ✓ |
| Section columns | — (never nested; a saved block holding a Section is refused there) | ✓ | ✓ |
| Columns (#33) | — | — | ✓ |
| Lessons, course about | — | — | — |

New ideas for blocks keep coming through development (`new-cms-block`), tested in both languages and themes.

## Design guidelines
- Each block renders well in **all** themes and in both languages (Devanagari line-height).
- Blocks never set their own font sizes or colours, only tokens.
- Interactive blocks (carousel, tabs, accordion) are keyboard- and screen-reader-accessible.
- Heavy blocks (gallery lightbox, map, video) load lazily or on click.
- Each block ships with a Storybook-like preview route `/dev/blocks` (dev only) that shows all variants × themes.

## Page templates (starting compositions the admin can clone)
Home · About · Our Goals & Donate · Institute · Subject landing · Contact · Campaign/landing page.
**Slice 018c (built, `cms/starters.py`):** About, Contact, Subject landing and Campaign/landing are a "Start from"
choice on a new standard page (Home, Donate and Institute are single pages that already exist). Each saves and
publishes unchanged, so blocks that would need a choice or a photo start in a form that needs none:

| Template | Blocks |
|---|---|
| About | Hero (centred) · Rich text (our story) · Feature grid (3 values) · Instructor spotlight (all, grid) · Timeline (3 goals) · Testimonials (latest) · CTA banner |
| Contact | Heading + intro · Contact & map · FAQ (3) · CTA banner |
| Subject landing | Hero · Course carousel (newest; its heading asks to choose the subject) · Learning-path showcase (empty until chosen) · Q&A highlights (latest) · FAQ · CTA banner |
| Campaign / landing | Hero · Section 1-1 (two text columns; add a picture) · Feature grid · Stats (3) · Testimonials · FAQ · Button row |
**Article templates (slice 018):** Tutorial / How-to · News · Story · Photo essay · List ("7 ways to…"); a new
article can start from one of them.

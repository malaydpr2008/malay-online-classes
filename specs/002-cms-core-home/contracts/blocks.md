# Contract: Block library v1

Wire format: `{ "type": "<name>", "id": "<uuid>", "value": { …fields…, "options": CommonOptions } }`.
Types are generated into OpenAPI (`<Name>Block` components) from `apps/api/cms/blocks/*`; web components
live in `apps/web/src/blocks/<Name>.tsx`. `?` = optional/blank allowed. Rich text values are sanitised HTML strings.

`CommonOptions`: `theme` default|muted|brand|accent|dark|gradient · `spacing` none|sm|md|lg|xl (default md) ·
`width` narrow|default|wide|full-bleed · `anchor_id?` (slug) · `visible_on` all|desktop|mobile.

| # | `type` | Component | Fields | Variants / notes | Browser JS |
|---|---|---|---|---|---|
| 1 | `hero` | Hero | `variant` centered\|split-image\|gradient-mesh, `eyebrow?`, `title`, `subtitle?`, `primary_cta?` Cta, `secondary_cta?` Cta, `image?` Image (split-image) | h1; LCP is text; image `fetchpriority=high`. `video-bg` → slice 004 | none |
| 2 | `rich_text` | RichText | `body` rich text | prose styles, Devanagari line-height | none |
| 3 | `heading` | HeadingIntro | `eyebrow?`, `title`, `subtitle?`, `align` start\|center, `level` h2\|h3 | | none |
| 4 | `feature_grid` | FeatureGrid | `columns` 2\|3\|4, `style` icon\|image\|numbered, `heading?`, `items[1..12]{icon?, image?, title, body?, link?}` | `icon` from a curated Lucide set (contracts: `FEATURE_ICONS`) | none |
| 5 | `stats` | StatsCounter | `items[2..4]{value int, prefix?, suffix?, label}` | CSS `@property` count-up; none under reduced motion; real value in text for AT | none |
| 10 | `testimonials` | Testimonials | `variant` carousel\|masonry\|single, `heading?`, `source` latest\|manual, `count` 1–12, `items[]` Testimonial snippets (manual) | API resolves to `[{quote, name, role, photo?}]` in locale; carousel = scroll-snap, focusable region | none |
| 11 | `timeline` | Timeline | `variant` vertical\|horizontal, `heading?`, `items[1..20]{title, date_label?, body?, status done\|in_progress\|planned}` | status = icon + text, not colour only | none |
| 12 | `image_text` | ImageTextSplit | `image` Image, `image_position` left\|right, `eyebrow?`, `title`, `body?` rich text, `cta?` Cta | stacks on mobile | none |
| 13 | `gallery` | Gallery | `variant` grid\|masonry\|lightbox, `heading?`, `items[1..30]{image, caption?}` | lightbox = native `popover` (open / previous / next / close buttons, Esc, light dismiss; images load when opened) | none (research R16) |
| 14 | `video` | VideoEmbed | `provider` youtube, `url` (validated → `video_id`), `title`, `caption?`, `poster?` Image | click-to-load facade: YouTube link upgraded by an inline script to the youtube-nocookie player | inline only (R16) |
| 15 | `quote` | Quote | `style` quote\|pull, `text`, `author?`, `role?`, `avatar?` Image | `<figure><blockquote>` | none |
| 16 | `callout` | Callout | `kind` note\|tip\|warning\|important\|exam-tip, `title?`, `body` rich text | icon + label per kind (role=note) | none |
| 20 | `faq` | Accordion | `heading?`, `items[1..30]{question, answer rich text}`, `faq_schema` bool (default true) | `<details>`; FAQPage JSON-LD (plain-text answers) | none |
| 23 | `cta_banner` | CtaBanner | `variant` simple\|with-image\|gradient, `title`, `body?`, `buttons[0..2]` Cta, `image?` Image | | none |
| 29 | `announcement` | AnnouncementBar | `message`, `link?` Link, `level` info\|success\|urgent, `dismissible` bool | same component as the site-wide snippet; dismiss = inline script (`localStorage`) | inline only |
| 32 | `divider` | Divider | `style` line\|dots\|wave\|space | decorative (`aria-hidden` / `role=separator` for line) | none |
| 33 | `columns` | Columns | `ratio` 1-1\|2-1\|1-2\|1-1-1, `columns[2..3]{blocks: [rich_text\|heading\|callout\|quote\|video\|image_text]}` | nested blocks render without their own width/spacing frame | per nested block |

Shared shapes: `Cta = {link: Link, style: primary|secondary}`; `Link`, `Image` as in cms-api.md.

Unknown `type` on the web: skipped, `console.warn` once per type (FR-020).

## Themes (block scope)
`theme` sets `data-theme-block="<theme>"` on the block frame; `tokens.css` re-maps `--color-bg/surface/text/muted/border/accent` inside that scope (`dark` and `brand` use the dark palette; `gradient` = brand gradient with dark-palette text). Every pair is in the contrast test (AA).

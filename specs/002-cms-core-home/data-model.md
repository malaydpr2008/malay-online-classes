# Data Model: CMS Core + Home (Slice 002)

All models live in `apps/api/cms/`. Wagtail supplies `Page`, `Locale`, `Site`, revisions, workflows, logs, `Image`, `Document`, `PagePreview` (headless-preview) and localize's translation tables.

## Pages (`wagtail.models.Page` subclasses)

### BasePage (abstract; `HeadlessPreviewMixin`, `Page`)
| Field | Type | Rules |
|---|---|---|
| `body` | StreamField(`PageBodyBlock`) | blank allowed; only library blocks |
| `social_image` | FK `wagtailimages.Image`, null | used for OG (1200×630 rendition) |
| `noindex` | bool, default False | "hide from search engines" |
| (Wagtail) `title`, `slug`, `seo_title`, `search_description`, `locale`, `translation_key`, `live`, `last_published_at` | | `slug` not in `RESERVED_SLUGS` when the parent is a HomePage |

Translatable fields (localize): `title`, `seo_title`, `search_description`, and all text inside `body`. `slug` is synchronized (not translated).

### HomePage(BasePage)
- `parent_page_types = ["wagtailcore.Page"]` (root only), at most one per locale (`can_create_at` checks the locale).
- `subpage_types = [StandardPage, LegalPage]`.

### StandardPage(BasePage)
- `parent_page_types = [HomePage, StandardPage]`, `subpage_types = [StandardPage, LegalPage]`.

### LegalPage(BasePage)
| Field | Type | Rules |
|---|---|---|
| `version` | Char(20) | required, e.g. `0.1`; help text: keep `LEGAL_*_VERSION` in sync |
| `last_updated` | Date | required |
- `parent_page_types = [HomePage, StandardPage]`, `subpage_types = []`.

`RESERVED_SLUGS` (top level): `courses, answers, institute, donate, me, auth, admin, cms-admin, cms-preview, cms-revalidate, dev, api, accounts, media, static, uploads, portal, staff, paths, subjects, masterclass, hi, en, sitemap.xml, robots.txt`. `legal` is allowed (the seed creates `/legal` as a StandardPage container).

## Snippets (`TranslatableMixin`, registered via snippet viewsets)

| Model | Fields | Rules |
|---|---|---|
| `Testimonial` | `quote` Text(600), `name` Char(80), `role` Char(120, blank), `photo` FK Image null, `created_at` | `photo` needs alt via the image's title fallback → the API uses `name` as alt |
| `NavigationMenu` | `key` Choice(`header`), `items` StreamField(ListBlock(`LinkBlock`), max 6) | unique (`key`, `locale`) |
| `Footer` | `about` Text(300), `columns` StreamField(ListBlock(`FooterColumn{title, links: ListBlock(LinkBlock, max 8)}`), max 3), `copyright` Char(120) | one per locale (unique `locale`) |
| `Announcement` | `message` Char(200), `link` (`LinkBlock` fields: `link_label`, `link_page` FK Page null, `link_url` URL blank), `level` Choice(info/success/urgent), `starts_at` DateTime, `ends_at` DateTime, `dismissible` bool, `updated_at` | `ends_at > starts_at`; active = `starts_at ≤ now < ends_at`; newest `starts_at` wins; the dismiss key = `{translation_key}:{updated_at epoch}` |

## Settings (`wagtail.contrib.settings.BaseGenericSetting`, not translated)

`SiteSettings`: `contact_email`, `phone`, `whatsapp` (E.164 digits), `address` Text, `facebook_url`, `youtube_url`, `instagram_url`, `upi_vpa` (regex `^[\w.\-]{2,256}@[a-zA-Z]{2,64}$`, blank), `like_threshold` PositiveSmallInt (default 10). Admin-only edit permission.

## Blocks (StreamField values; full catalogue in contracts/blocks.md)

Shared sub-blocks:
- `CommonOptions{theme, spacing, width, anchor_id, visible_on}`. Every library block has it as the child `options`.
- `Link{label, page?, url?}` with exactly one of page/url.
- `Image{image, alt, decorative}`, with alt required unless decorative.
- `Cta{link: Link, style: primary|secondary}`.

`PageBodyBlock` (StreamBlock): `hero, rich_text, heading, feature_grid, stats, testimonials, timeline, image_text, gallery, video, quote, callout, faq, cta_banner, announcement, divider, columns`.
`ColumnsBlock.columns[].blocks` (nested StreamBlock): `rich_text, heading, callout, quote, video, image_text`.

## State transitions

Page: draft → (Editor) submitted for review (workflow task "Moderators approval": Reviewer/Admin) → approved = published → (edit) draft revision over live → published; unpublish → not live. Every transition writes a `PageLogEntry` (FR-005) and, on publish/unpublish/move/delete, schedules revalidation.

Snippets and settings: a save writes a `ModelLogEntry` and schedules revalidation.

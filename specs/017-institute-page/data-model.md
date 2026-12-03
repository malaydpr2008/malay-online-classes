# Data Model: Shreeji Tutorials Page (Slice 017)

All in `apps/api/institute/` unless noted. Migrations: `institute/0003_*` (fields + gallery page).

## PartnerInstitute (exists, slice 016) — changes

| Field | Type | Rules |
|---|---|---|
| `map_link` | `URLField(max_length=300, blank=True)` | **new**, synchronised; `https` only; host one of `maps.app.goo.gl`, `goo.gl` (path `/maps/…`), `google.com` / `www.google.com` (path starts `/maps`), `maps.google.com`; help text "Paste the institute's Google Maps share link" |
| `phone` | exists | setup fills `+91 94687 39118` only when empty (research R2) |

Derived (API only, `institute.api`): `tel_href` (`tel:+<digits>` or None), `directions_href` (map link, else a maps
search for the address, else None).

## InstitutePage (exists) — changes

- `subpage_types = ["institute.InstituteGalleryPage"]`.
- `page_type` = `institute`; its page payload carries `institute` (see contracts/site-api.md).
- Default body: `institute.content.institute_body(texts, teachers, gallery_page)` (contracts/institute-composition.md).
- Setup lifecycle (research R8): missing → created; `first_published_at is None` → body written + published (en, then
  hi translation published); published once → never touched (dev `--force` resets).

## InstituteGalleryPage (new)

| Field | Type | Rules |
|---|---|---|
| (BasePage) | title, slug, `body`, social image, noindex | slug must be `gallery`; parent `InstitutePage`; max one; no children |
| `photos` | `StreamField([("photo", GalleryPhotoBlock)])` | institute photos; ≤ 60 |
| `student_work` | `StreamField([("work", StudentWorkBlock)])` | ≤ 120 |
| `films` | `StreamField([("film", FilmBlock)])` | ≤ 24 |

Created empty as a **draft** by the setup; the Owner publishes it when there is content. `page_type` =
`institute_gallery`.

The page's own `body` (editors may add an intro) follows the full gallery: the API puts block #36 with every item
first in the body (`institute.gallery.gallery_block`). The item blocks live in `cms/blocks/institute_gallery.py`.

### GalleryPhotoBlock (StructBlock, `api_component = "InstitutePhoto"`)
`image` (ImageBlock, required, widths 480/800/1200/1600; alt text required, translated), `caption` (Char ≤160,
optional, translated), `shows_students` (bool, synchronised), `guardian_consent` (bool, synchronised).
`clean()`: `shows_students and not guardian_consent` → error on `guardian_consent`. API: image, caption only.

### StudentWorkBlock (extends GalleryPhotoBlock, `api_component = "StudentWork"`)
+ `program` (ChoiceBlock over `INSTITUTE_PROGRAMS` keys, optional; synchronised). API adds `program` (key) and
`program_label` (localised).

### Films
Block #14 `VideoBlock` itself (provider, library video or YouTube URL, title, caption, poster); a film that can't
play (library video not ready, no YouTube id) is dropped from the API list.

## INSTITUTE_PROGRAMS (constant, `institute/content.py`)

| key | en | hi |
|---|---|---|
| `school-english` | School English | स्कूल अंग्रेज़ी |
| `college-english` | College English | कॉलेज अंग्रेज़ी |
| `art` | Sketching, painting and colour theory | स्केचिंग, पेंटिंग और रंग सिद्धांत |
| `animation` | Basic animation | बेसिक एनिमेशन |
| `game-dev` | Game development | गेम डेवलपमेंट |

Replaced by Program records in slice 011 (keys kept as slugs).

## Blocks (cms StreamField library)

- **#28 ContactMapBlock** (`cms/blocks/contact_map.py`, pages only): `heading` (Char, default ""), `show_hours`
  (bool, default true), `show_directions` (bool, default true) + common options. API value adds the resolved
  `institute` object (name, address, hours, whatsapp_href, tel_href, directions_href) in the request language;
  `institute: null` → the web renders nothing.
- **#36 InstituteGalleryBlock** (`cms/blocks/institute_gallery.py`, registered in the page body library, pages only): `heading`
  (Char, default ""), `count` (int 3–12, default 6). API value: `collections` (non-empty only, order photos → work →
  films), each `{kind, items[≤count]}`, `programs` (keys present in the shown work with localised labels and counts),
  `gallery_href` (the live gallery page's path, or null). Gallery page not live → `collections: []`.
- **LinkBlock** (exists): new `call` target (research R2).

## State transitions

`InstitutePage`: missing → draft (016) → **live via setup once** (this slice) → (person) edit / unpublish; setup never
returns. `InstituteGalleryPage`: missing → draft (setup) → live (Owner). The block #36 and "See full gallery" follow
the gallery page's live state.

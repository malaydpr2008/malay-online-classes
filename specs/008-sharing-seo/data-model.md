# Data Model: Sharing & SEO (Slice 008)

One new table. Everything else is derived from published content.

## ShareEvent (`sharing.ShareEvent`, new)

| Field | Type | Rules |
|---|---|---|
| `id` | bigint PK | |
| `kind` | char(12), choices `course`, `lesson`, `path`, `question` | a masterclass is a `course` |
| `key` | UUID | the content's `translation_key` (shared by language versions) |
| `channel` | char(10), choices `whatsapp`, `facebook`, `copy`, `native` | |
| `language` | char(2), choices `en`, `hi` | the page language at share time |
| `campaign` | char(255) | the `utm_campaign` value (locale-less path) |
| `created_at` | timestamptz, default now, indexed | the "at" of `docs/03` |

- Indexes: `(kind, key)`, `(created_at)`.
- No user, IP, user agent, device id or URL (FR-014). Not part of the account data export (it holds nothing about a person).
- Append-only: no update or delete through the API or admin (the report is read-only). Rows only get created by `POST /api/v1/share-events/` after `(kind, key)` resolves to public content.
- No `created_by` / `updated_at`: the project rule "every model has created_at, updated_at, created_by" is waived because the row is anonymous and immutable (plan, Complexity Tracking).

## Derived (not stored as content)

### Card (preview image)

| Input | Source |
|---|---|
| `kind` | `course`, `masterclass`, `lesson`, `path`, `subject`, `question`, `page`, `site` |
| `key` | `translation_key` (or the site card's name: `home`, `courses`, `paths`, `answers`) |
| `locale` | `en` / `hi` |
| `title` | the served title in that locale (fallback: English) |
| `badge` | localized format label (Course, Masterclass, Lesson, Learning path, Subject, Answer) |
| `colour` | the subject colour token (navy default) |
| `picture` | cover / poster rendition id, optional |
| `version` | sha256(template version + the above)[:10] |

File: `MEDIA_ROOT/og/{kind}/{key}/{locale}-{version}.jpg`; older versions of the same `(kind, key, locale)` are deleted when a new one is written.

### Sitemap entry

`{path, lastmod, locales}` per public item; `lastmod` = the latest `last_published_at` of its live language versions; `locales` ⊆ `{en, hi}`, `hi` only for a real live Hindi version.

## Payload changes (existing endpoints)

- `seo.image` on course, lesson, masterclass, path, subject, Question and CMS page payloads: the card (R3) when there is no uploaded social image; never `null` for these types. Shape unchanged (`src`, `width`, `height`, `alt`, `sources`).
- Lesson payload: `lesson.published_at` (first publish of the served page), for VideoObject `uploadDate`.
- `translations` already exists on all detail payloads; the web now uses it for hreflang (R10).

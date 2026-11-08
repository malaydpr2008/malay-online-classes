# Contract: Sharing & SEO endpoints (Slice 008)

All JSON endpoints are in OpenAPI (drf-spectacular) and reach the web through `@moc/api-client` (`just gen-client`).

## POST `/api/v1/share-events/`

Records one share. Anyone (Visitor or signed-in). Session users send the CSRF token as usual (`browserApi()`).

Request:
```json
{ "kind": "course", "key": "0b6f…uuid", "channel": "whatsapp", "language": "hi" }
```

| Status | When |
|---|---|
| 204 | recorded; `campaign` is derived by the server from the content's path |
| 400 | unknown `kind`, `channel` or `language`; malformed `key` (`{"code": "invalid"}`) |
| 404 | `(kind, key)` is not public content |
| 429 | throttle `share` (30/min per client) |

The client never retries and ignores every non-2xx.

## GET `/og/{kind}/{key}/{locale}-{version}.jpg`

Served by Caddy from `MEDIA_ROOT/og/` when the file exists; otherwise proxied to the Django view (not under `/api`, so robots allow it).

| Status | When |
|---|---|
| 200 `image/jpeg`, 1200×630, `Cache-Control: public, max-age=31536000, immutable` | the content is public and `version` is current |
| 301 to the current version | `version` is outdated |
| 404 | unknown kind, or content not public / not found |

`kind`: `course`, `masterclass`, `lesson`, `path`, `subject`, `question`, `page`, `site`. For `site`, `key` ∈ `home|courses|paths|answers`.

## GET `/api/v1/seo/sitemap/`

```json
{ "sections": [ { "name": "courses", "lastmod": "2026-11-09T05:12:00Z", "pages": 1 } ] }
```
Sections: `pages`, `courses`, `lessons`, `paths`, `subjects`, `questions` (a section with no entries is omitted). Public, cache tag `cms` on the web side.

## GET `/api/v1/seo/sitemap/{section}/?page=N`

`page` defaults to 1; each page holds at most `SITEMAP_PAGE_SIZE` (40,000) entries; a page past the end is 404.

```json
{ "entries": [ { "path": "/courses/algebra-basics", "lastmod": "2026-11-09T05:12:00Z", "locales": ["en", "hi"] } ] }
```
`path` is locale-less. Only public, indexable content (FR-019). 404 for an unknown section.

## Changed payloads

- `seo.image` (course, lesson, masterclass, path, subject, Question, CMS page): see `data-model.md`.
- `lesson.published_at`: ISO datetime.

## Web routes (Next.js)

| Route | Content |
|---|---|
| `/robots.txt` | R9; `Disallow: /` when `SEO_INDEXABLE` is off |
| `/sitemap.xml` | `<sitemapindex>` of `/sitemaps/{section}.xml` |
| `/sitemaps/{section}.xml` | `<urlset>` with `<lastmod>` and `xhtml:link rel="alternate" hreflang` (en, hi, x-default) per entry |

## Page head contract (every public page)

`<title>`, `meta description`, `link rel=canonical` (absolute, no query), `link rel=alternate hreflang` (en, hi, x-default; only when both exist), `og:title`, `og:description`, `og:url` (= canonical), `og:type` (`website`; `video.other` on video lessons, masterclasses and Questions), `og:site_name`, `og:locale` + `og:locale:alternate`, `og:image` (absolute) + `og:image:width` 1200 + `og:image:height` 630 + `og:image:alt`, `twitter:card` = `summary_large_image`, `fb:app_id` when configured, and JSON-LD per R11.

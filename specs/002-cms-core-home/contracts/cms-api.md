# Contract: CMS API (`/api/v1/cms/`)

Public, read-only (`AllowAny`), JSON. Documented in the OpenAPI schema; the web uses `serverApi()` only.
Every response renders text in the requested `locale` (`en` | `hi`, default `en`).

## GET `/api/v1/cms/pages/resolve/?path=<path>&locale=<en|hi>`
- `path`: canonical path, leading slash, no locale prefix; trailing slash optional (`/`, `/about`, `/legal/privacy`).
- 200 → `CmsPage`; 404 `{detail}` when no live English page exists at the path.

`CmsPage`:
```json
{
  "id": 3, "page_type": "home" | "standard" | "legal",
  "title": "…", "path": "/about", "locale": "hi",
  "content_locale": "en",          // = locale, or "en" when falling back
  "fallback": true,                 // Hindi requested, English served
  "seo": { "title": "…", "description": "…", "noindex": false, "image": Image | null },
  "translations": [{ "locale": "en", "path": "/about" }, { "locale": "hi", "path": "/about" }],
  "legal": { "version": "0.1", "last_updated": "2026-11-02" } | null,
  "last_published_at": "2026-11-03T10:00:00Z",
  "body": [ PageBodyBlock … ]      // { "type": "hero", "id": "uuid", "value": HeroBlock }
}
```

## GET `/api/v1/cms/pages/paths/`
200 → `[{ "path": "/about", "page_type": "standard", "locales": ["en", "hi"], "last_published_at": "…" }]` (live pages only; home = `/`).

## GET `/api/v1/cms/site/?locale=<en|hi>`
200 → `SiteChrome`:
```json
{
  "settings": { "contact_email": "", "phone": "", "whatsapp": "", "address": "",
                "social": { "facebook": "", "youtube": "", "instagram": "" }, "upi_vpa": "", "like_threshold": 10 },
  "navigation": [ Link ],          // header menu in locale (falls back to en menu, then [])
  "footer": { "about": "", "columns": [{ "title": "", "links": [Link] }], "copyright": "" } | null,
  "announcement": { "id": "key", "message": "", "link": Link | null, "level": "info", "dismissible": true,
                    "ends_at": "…" } | null
}
```

`Link` (everywhere in the API): `{ "label": "…", "href": "/about" | "https://…", "external": false }`. Internal hrefs are canonical paths **without** the locale prefix (the web's `Link` adds it). Rich text HTML is the exception: its internal links already carry the prefix (`/hi/about`).

`Image`: `{ "src": "/media/images/…800.jpg", "width": 800, "height": 450, "alt": "…", "sources": [{ "type": "image/avif", "srcset": "… 480w, … 800w" }, { "type": "image/webp", "srcset": "…" }] }`. `alt` is `""` for decorative images.

## GET `/api/v1/cms/preview/?content_type=<app.model>&token=<token>`
- 200 → `CmsPage` (the draft; `path` is the draft's would-be path), header `Cache-Control: no-store`.
- 404 `{ "detail": "preview_expired" }` for an unknown, expired (> 3600 s) or forged token.

## Caching
Responses are generated per request (no server cache). The web caches with tag `cms` (contracts/revalidation.md).

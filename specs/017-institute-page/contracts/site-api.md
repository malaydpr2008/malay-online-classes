# Contract: API changes (Slice 017)

All additive; regenerate the client with `just gen-client` (never hand-edit `schema.yml` / `schema.d.ts`).

## `Institute` (shared component)

Used by `SiteChrome.institute` (016), the page payload (below) and block #28. Two fields are new:

```ts
Institute = {
  name: string;
  address: string;                  // "" when not set
  phone: string;                    // "" when not set
  whatsapp_href: string | null;
  tel_href: string | null;          // NEW "tel:+919468739118"; null without a phone
  directions_href: string | null;   // NEW map_link, else "https://www.google.com/maps/search/?api=1&query=<address>", else null
  hours: { opens: string; closes: string; days: number[] } | null;
}
```

## `GET /api/v1/cms/pages/resolve/?path=…&locale=…`

- `page_type` enum gains `institute` (`/institute`) and `institute_gallery` (`/institute/gallery`).
- For those two types only, the payload gains `institute: Institute | null` (request language, English fallback),
  used by the floating WhatsApp button and the structured data.
- For `institute_gallery`, the body starts with an `institute_gallery` block holding every item (blocks.md § #36,
  `gallery_href: null`), followed by the page's own body; no extra payload fields.
- `/institute/gallery` answers 404 unless both it and `/institute` are live: Wagtail would serve a live child of an
  unpublished page, so `cms.paths.find_live_page` (and the sitemap) refuse any page with an unpublished ancestor.

## `Link` — new `call` target

A `LinkBlock` with `call: true` resolves to `{ label, href: tel_href, external: false }`, or `null` when the record has
no phone. Exactly one target of page / URL / WhatsApp / call (validation message lists all four).

## `GET /api/v1/seo/sitemap/`

`InstituteGalleryPage` joins the `pages` section under the same public rules (live, not `noindex`); hreflang only
where both languages exist (unchanged helper).

## Admin (not public API)

`PartnerInstitute` gains `map_link` (Settings → Partner institute; synchronised, so edited on the English record).

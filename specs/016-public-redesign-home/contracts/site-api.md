# Contract: CMS site and link payloads (Slice 016)

All changes are additive to existing endpoints; the OpenAPI schema and `@moc/api-client` are regenerated with
`just gen-client`.

## `GET /api/v1/cms/site/?locale={en|hi}` → `SiteChrome`

New top-level field `institute`, `null` when no `PartnerInstitute` record exists:

```ts
institute: {
  name: string;                    // in the requested language (English fallback)
  address: string;                 // "" when not set
  phone: string;                   // "" when not set
  whatsapp_href: string | null;    // "https://wa.me/919468739118?text=…" (message in the requested language); null without a number
  hours: {
    opens: string;                 // "10:00" (24 h, Asia/Kolkata wall clock)
    closes: string;                // "20:00"
    days: number[];                // ISO weekdays 1–7, ascending; [] when not set
  } | null;                        // null unless both times are set
} | null
```

- `settings` (the site's own contact, UPI) is unchanged (FR-012).
- `navigation` items pointing at a non-live page are omitted (existing rule); this is how the Shreeji Tutorials
  menu item hides until `/institute` is published (research R1).

## `Link` (every block link, menus, footer columns)

Shape unchanged: `{ label: string; href: string; external: boolean }`. New source: a `LinkBlock` with `whatsapp: true`
resolves to `{ label, href: whatsapp_href, external: true }` in the request language, or is omitted (`null`) when there
is no partner record or number. Blocks that drop an omitted link already handle `null` (CTA buttons, hero CTAs).

## `GET /api/v1/cms/pages/resolve/?path=/institute&locale=…`

Unchanged endpoint. Returns 404 while the `InstitutePage` is a draft; once live, returns it like any `BasePage`
(`page_type: "standard"`: the existing enum, rendered by the catch-all CMS route; no new page type in the API), with `translations` and `fallback` as usual.

## `GET /api/v1/cms/pages/paths/`

Includes the live `InstitutePage` (for ISR and the sitemap); absent while it is a draft.

## Tests that pin this contract

- `institute/tests/test_api.py`: `institute` null without a record; full shape in en and hi (Hindi name, address and
  message, synchronised number and times); `whatsapp_href` URL-encodes a Hindi message; `hours` null with one time
  missing; `days` sorted.
- `cms/tests/test_links.py` (extended): `whatsapp` link → href from the record per language; `None` without a number;
  validation refuses two targets.
- `institute/tests/test_page.py`: draft page → resolve 404, menu item and CTA omitted; after publish → resolve 200, both
  present; revalidation scheduled on publish and on `PartnerInstitute` save.

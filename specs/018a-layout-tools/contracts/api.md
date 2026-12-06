# Contract: API (Slice 018a)

No new public resource. Page payloads change shape as described in [blocks.md](blocks.md). One staff preview endpoint.

## `GET /api/v1/cms/saved-block-preview/?token={token}` (`cms_saved_block_preview`)
- **Who:** anyone holding a valid token. Tokens are random, created only by `SavedBlock.serve_preview()` for a signed-in
  staff user in `/cms-admin/`, stored in the cache for `CMS_PREVIEW_MAX_AGE` seconds.
- **200:** `{ "language": "en" | "hi", "name": string, "body": PageBodyBlock[] }` — the previewed block (latest form
  data, saved blocks inside resolved with latest revisions), as a one-item stream so the web reuses `BlockStream`.
  `Cache-Control: no-store`; `X-Robots-Tag: noindex`.
- **404 `preview_expired`:** unknown or expired token.
- Excluded from the public OpenAPI filter only if `cms_preview` is; it follows `cms_preview` exactly.

## Web route `/{locale}/cms-preview/saved-block?token=` (beside the existing `cms-preview`)
Server-rendered inside the site shell, `robots: noindex`, no ISR (`dynamic`). Shows a slim notice "Preview of a saved
block: {name}" (`cms.savedPreview.notice`, en + hi) above the block. Expired token → the existing preview-expired
message.

## Revalidation (unchanged endpoint)
`SavedBlock` publish, unpublish and delete call `revalidate.schedule()` → `POST /cms-revalidate` (tag `cms`).

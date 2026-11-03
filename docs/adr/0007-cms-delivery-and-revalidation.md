# ADR-0007 · CMS delivery: own API, generated block schema, single-tag revalidation

**Status:** accepted (slice 002) · **Date:** 2026-11-03

## Context
Wagtail is the headless CMS (ADR-0001). The website and the future mobile app must read CMS content
through one typed API (constitution I), CMS pages must be static and fast (V), and an admin's publish
must reach the site within 10 seconds (slice 002 acceptance).

## Decision
1. **Own DRF endpoints** under `/api/v1/cms/` (resolve by path + language, page paths, site chrome,
   preview) instead of Wagtail API v2. They are documented by drf-spectacular like the rest of the API.
2. **Block shapes are generated** from the Wagtail block definitions (`cms/schema.py`) into the
   OpenAPI document, so `@moc/api-client` has a discriminated union `PageBodyBlock` and one type per
   block. A block without a mappable schema fails loudly at schema generation.
3. **Canonical paths follow the English tree**; `/hi/...` mirrors it. A missing translation falls back
   to English with a notice.
4. **One cache tag (`cms`)** on every CMS read in Next.js. Publish/unpublish/move/delete and snippet or
   settings saves → coalesced Celery task → internal `POST /cms-revalidate` (shared secret, blocked at the
   router) → `revalidateTag("cms", { expire: 0 })` + `revalidatePath("/", "layout")`. A 5-minute
   `revalidate` is the safety net.
5. **Previews** use wagtail-headless-preview tokens rendered on an uncached `/cms-preview` route instead
   of Next draft mode.

## Consequences
- Adding a block = backend class + one React component + registry entry; the types follow from
  `just gen-client`. The `new-cms-block` skill scaffolds the pieces.
- Every publish refreshes all CMS-backed pages (cheap at this site's size; revisit with per-page tags if
  the page count grows into the thousands).
- Course pages (slice 003) reuse the same `cms` tag and catch-all approach.
- The web build never needs the API: CMS reads fail soft during `next build` and pages render on their
  first request.

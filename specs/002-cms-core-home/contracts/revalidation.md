# Contract: CMS → web update signal

## Triggers (Django signals → `cms.signals`)
`page_published`, `page_unpublished`, `post_page_move`, `post_delete(Page subclasses)`, `post_save` / `post_delete` of
`Testimonial`, `NavigationMenu`, `Footer`, `Announcement`, `SiteSettings`.

## Scheduling
`cms.revalidate.schedule()`: `transaction.on_commit` → `cache.add("cms:revalidate", 1, 2)`; when added, enqueue
`cms.revalidate_web` with `countdown=1` (coalesces bursts, e.g. bulk publish). No-op when `CMS_REVALIDATE_SECRET` is empty.

## Task `cms.revalidate_web`
`POST {WEB_REVALIDATE_URL}` (default `http://web:3000/cms-revalidate`), headers `X-Revalidate-Secret: <secret>`,
body `{"tags": ["cms"]}`, timeout 5 s, `autoretry_for` connection errors / 5xx, `max_retries=3`, backoff 2 s.
Manual: `python manage.py cms_revalidate` (`just cms-revalidate`) — e.g. after a deploy.

## Web route handler `POST /cms-revalidate`
- Outside `[locale]`; excluded from the next-intl proxy matcher; Caddy answers 404 for `/cms-revalidate*` (FR-018).
- Secret compared in constant time against `CMS_REVALIDATE_SECRET`; missing/empty secret on the web → 401 always.
- 200 `{ "revalidated": true, "tags": ["cms"], "now": <ms> }` after `revalidateTag("cms", { expire: 0 })`; 401 otherwise.

## Guarantees
Next request after the call re-fetches all CMS data (no stale serve) → visible within 10 s (SC-001). Every CMS fetch also
has `revalidate: 300` (safety net, announcement window accuracy).

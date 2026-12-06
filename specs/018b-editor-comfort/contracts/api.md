# API contract: Editor comfort (Slice 018b)

All changes are additive and appear in OpenAPI (`just gen-client` regenerates `@moc/api-client`).

## `GET /api/v1/me/session/` (changed)
```json
{ "user": { "full_name": "Malay Dixit", "email": "…", "avatar_url": null, "can_admin": true } }
```
- `can_admin`: boolean, required when `user` is present. Visitors: `{ "user": null }` (unchanged).
- Still `Cache-Control: private, no-store`; still always 200.

## `GET /api/v1/me/pages/{id}/edit-link/` (new; operation id `me_page_edit_link`)
| Case | Status | Body |
|---|---|---|
| signed in, `access_admin`, may edit page `id` | 200 | `{ "edit_url": "/cms-admin/pages/12/edit/" }` |
| anonymous, no `access_admin`, page unknown, or may not edit | 404 | `{ "detail": "Not found." }` |

- `Cache-Control: private, no-store`. Throttle scope `edit_link`: 60/min per user (429 beyond).
- `edit_url` is relative to the site origin (Caddy routes `/cms-admin/` to the API), so it works on the tunnel,
  production and the CI stack alike.
- The endpoint never says why it refused (no difference between "not found" and "not allowed").

## Page payloads (changed)
Each gains `page_id: integer` = the Wagtail id of the page version actually served:
`/api/v1/cms/pages/` (CMS page; `id` stays), course, masterclass, lesson, article, blog index, Answers index, Question,
Donate, courses index (the payload behind `/courses`). On a Hindi request served by the English page (`fallback:
true`), `page_id` is the English page's id.

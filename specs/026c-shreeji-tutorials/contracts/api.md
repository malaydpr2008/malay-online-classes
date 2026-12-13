# Contract: API changes (026c)

All existing `/api/v1/setu/…` paths stay as they are (ADR-0020 point 4). Two additions, one change.

## `GET /api/v1/setu/centre/` (new, public)
The institute marked as the brand's own centre, for the door and `/institute/register`.

200
```json
{ "slug": "shreeji-tutorials", "name": "Shreeji Tutorials", "registration_open": true }
```
404 when no institute carries the mark, or it is not approved, or it is paused. `registration_open` is what the
public page of slice 025 already answers for its form (the institute takes registrations and its page is live).
Cached like the institute public page (cache tag of 025's public page); the owner's mark or unmark clears it.
Registered in `core/public_reads.py` (`NOT_CONTENT`: it is no CMS content) so the no-lost-content URL walk knows it.

## Staff action (workspace, `setu.run_setu`)
On an institute's staff page: **"Shreeji Tutorials' own centre"** switch. Turning it on for one institute turns it off for
any other in the same transaction; both are written to `Record` (`brand_centre_set`, `brand_centre_cleared`).
Same as `manage.py setu_brand_centre <slug>` / `--clear`.

## Slug rules (changed)
`setu.services` choosing a slug on apply skips (adds `-2`, `-3`…, as before):
- a reserved name (contracts/addresses.md) and the old `/setu/…` words;
- the slug of a child page of the Shreeji Tutorials page in either language.
Slugs are chosen by the service, never typed, and `rename` keeps the address, so no request is refused for a
name: there is no `name_reserved` answer (implementation note, 2026-12-13). The other way round, a page under the
Shreeji Tutorials page refuses a reserved word (except the gallery's own `gallery`) or an institute's address in
its admin form (`cms.models.reserved_slug_error`).

## Commands
- `manage.py setu_check_names` — prints each collision (`reserved`, `page`, `institute`) and exits 1 when there is one.
  `setup_site` runs it; a failure is reported like its other steps (alert, the new version stays).
- `manage.py setu_brand_centre <slug> | --clear` — the owner's mark, recorded.

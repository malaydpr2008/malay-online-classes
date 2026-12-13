# Data model: 026c

One schema change; no data is moved or renamed.

## `setu.Institute` (changed)
| Field | Type | Rule |
|---|---|---|
| `brand_centre` | boolean, default `false` | At most one row has `true` (`UniqueConstraint(fields=["brand_centre"], condition=Q(brand_centre=True))`). Set only through `services.mark_brand_centre(institute, owner)` / `clear_brand_centre(owner)`, which write `Record` rows |

Migration `setu/0007_brand_centre.py`: `AddField` + the constraint. No data step: production's mark is set once by the
owner (staff switch or `sudo hc-apps manage setu_brand_centre <slug>`), as the quickstart says.

## `setu.Record.Action` (changed)
Adds `brand_centre_set` and `brand_centre_cleared` (labels in both languages in the heads' records page and the staff
screen). Append-only as before; no phone, address or email.

## Names under `/institute` (no table)
- `setu.addresses.RESERVED`: the reserved words (contracts/addresses.md).
- `institute.paths.child_slugs() -> set[str]`: slugs of child pages of every `InstitutePage` (both locales), read for the
  checks; the `institute` app's public function.
- `setu.addresses.name_taken(slug) -> bool`: reserved word or an institute's slug; called by the `InstitutePage` child
  form (lazy import, as the other apps call setu's public functions).

## Unchanged
Every other setu model, table, key and the composite keys of ADR-0019; permission `setu.run_setu`; API paths.

# ADR-0019 · Institutes are kept apart by one guarded entry, not by row-level security
- **Status:** Accepted · 2026-12-11 (slice 024, `docs/11-vidya-setu.md`). Looked at again in slice 031, before institutes
  other than our first join. Still in force after ADR-0020 (2026-12-13): the service now carries the Shreeji Tutorials
  name, and other institutes may still join under it.

## Context
Vidya Setu keeps the records of many institutes in one database. No institute may ever see another's, whatever a page or
a later slice forgets.

## Decision
Three walls in the app `setu`:
1. **One entry.** Every address with an institute in it is an `InstituteView`. It looks for the signed-in *person's place*
   in that institute, never for the institute; without a place the answer is 404.
2. **One way to ask.** Rows that belong to an institute are read with `Model.objects.of(institute)`. `test_source.py`
   reads the app's source and refuses anything else outside a short list of named functions.
3. **The database refuses references across institutes** (from slice 025, where rows point at rows): composite foreign
   keys `(institute, id)`.

`test_apart.py` walks every address of the API as a person of another institute; a new address is tested by existing.

## Rejected (for now)
- **PostgreSQL row-level security:** it needs the institute set in every transaction, task and migration, and a superuser
  skips it. CI's database user is one, so the tests would pass without testing it.
- **A schema or database per institute:** migrations and backups times the number of institutes, for small ones.

## Consequences
A new model with an `institute` gets the tenant manager and stands in `test_source.py`'s list, or CI fails. Staff see
states and totals, never the people or records inside.

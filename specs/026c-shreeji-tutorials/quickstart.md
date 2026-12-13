# Quickstart: checking 026c

Prerequisites: the dev stack (`just dev-up`) with `just seed-cms` and a setu institute (the 024–026 E2E seeds or one opened
by hand); or the CI stack (`just e2e-ci`).

## 1. Name
- `just i18n-check`; `pnpm --filter web vitest run no-old-name` and `cd apps/api && uv run pytest setu/tests/test_old_name.py` pass.
- Signed in, the picture menu and phone Menu read "Shreeji Tutorials" in English and Hindi; the staff menu too.
- `manage.py telegram_fake sent --chat N` after asking a head's code: the text names Shreeji Tutorials.

## 2. Door
- Mark the centre: `docker compose … exec api python manage.py setu_brand_centre <slug>` (dev: `just shell` style; see justfile).
- Open `/institute` and `/hi/institute` at 360 px: three entries; Register opens `/institute/register` with the centre's
  form; "I have a joining slip" opens `/institute/join`; "My Shreeji Tutorials" opens `/institute/work`.
- `manage.py setu_brand_centre --clear`: Register disappears after the cache clears; `/institute/register` → 404.

## 3. Old addresses
- `curl -sI http://127.0.0.1:8080/hi/setu/<slug>/students?q=1` → `308`, `location: /hi/institute/work/<slug>/students?q=1`.
- `curl -sI .../setu/join/ABC` → `/institute/join/ABC`; `.../institutes/<centre>` → `/institute`; each one hop
  (`curl -sIL` shows exactly two responses).
- An old slip PDF's QR (printed before) connects a student end to end (E2E `institute-door.spec.ts`).

## 4. Names
- In `/cms-admin/`, a child page of Shreeji Tutorials with slug `work` or `<an institute slug>`: refused with a message.
- Apply for an institute named "Work" or "Gallery": the slug chosen is not a reserved word (e.g. `work-2`); the owner
  renaming one to a reserved word gets the `name_reserved` message.
- `manage.py setu_check_names` → "no collisions", exit 0.

## 5. Nothing broke
- `just verify` (API tests incl. `test_apart.py`, web unit tests, E2E of 024–026a from the new menu entries, axe).
- Lighthouse legs unchanged (CI with `full-ci`).

## Go-live (production)
1. Deploy as usual (CI green on `main`). `setup_site` runs `setu_check_names`; an alert means a collision to rename.
2. Once: `sudo hc-apps manage setu_brand_centre <Shreeji's slug>`.
3. Scan one old printed slip and open one old Telegram link: each lands on its new page.

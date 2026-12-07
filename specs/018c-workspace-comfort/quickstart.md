# Quickstart: Workspace comfort (Slice 018c)

Prerequisites: dev VM running (`sudo hc-dev start`, `sudo hc-dev exec malay-online-classes -- just dev-up`), seeds
`just seed-cms`, `just seed-courses`, `just seed-blog`, `just seed-workspace`. Sign in to `/cms-admin/` as the seeded
Admin (TOTP via `just totp`).

1. **Templates:** Pages → English home → Add child page → Standard page; title "About us", Start from = About; Save
   draft. Expect the About blocks in order with English placeholders. Repeat under the Hindi home: Hindi
   placeholders. Edit the page: no Start from. Publish unchanged: the site's `/about-us` renders.
2. **List search:** Courses → Tags, type part of a tag name: found. Content → Announcements → filter Scheduled.
   Saved blocks → filter by purpose.
3. **Hindi to update:** edit and publish an English page that has a Hindi version. Dashboard: "Hindi to update · 1".
   Open it, press Up to date: count 0, the Hindi page's history shows "Marked up to date with English". Publish the
   English again: back to 1; publish the Hindi: 0. Run `just yt-sync --fixtures-variant v2`: count unchanged.
4. **Quick actions:** the dashboard's first row shows six buttons for the Admin; sign in as the seeded Writer: only
   the two article buttons.
5. **Checks:** `just verify --fast` while iterating, `just verify` before pushing; `just gen-client` → no diff;
   `just seed-workspace --hindi 2000` then `just workspace-load` (dashboard and list timings, SC-004).

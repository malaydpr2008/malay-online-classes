# Quickstart: CMS Core + Home (Slice 002)

Prereqs: the slice-001 dev stack (`just dev-up`), a staff account with Admin role and TOTP (`just seed` creates the dev admin; set up 2FA at `/me/security`).

```bash
just migrate          # Wagtail + cms tables, hi locale, role permissions, workflow
just seed-cms         # home (en+hi), legal pages, navigation, footer, settings — idempotent
```

## US1 · CMS home in English and Hindi
1. Open `http://127.0.0.1:8080/` → hero "Learn for free…", stats, why-us grid, institute CTA, FAQ.
2. Open `/hi` → the same blocks in Hindi; DevTools: `<html lang="hi">`, Devanagari font.
3. `just lighthouse` (advisory locally; CI decides) → ≥ 90, budgets met.

## US2 · Edit and publish (≤ 10 s)
1. `/cms-admin/` → sign in on the website, 2FA → Pages → Home → edit the hero title → **Publish**.
2. Reload `/` within 10 s → new title. Wagtail "History" lists the publish with your name.
3. Grant a second account `Content Editor` (`/admin/` or `manage.py grant_role`), set up 2FA, edit → only "Submit for moderation"; the live page is unchanged until an Admin approves in the dashboard.
4. Without 2FA in this session, `/cms-admin/` redirects to the code step. `/cms-admin/users/` → 404.

## US3 · Preview
1. Edit the home hero without saving → Preview panel (or "Preview in new tab") → the website renders the draft.
2. Wait > 1 h (or tamper the token) → "This preview has expired".

## US4 · Blocks and gallery
1. Open `/dev/blocks` → every block × variant × theme; toggle dark mode and `/hi/dev/blocks`.
2. In the admin, add one of each block to a test Standard page; publish; view it.

## US5 · Pages, chrome, translations
1. Pages → Home → Add child page → Standard page "About" (slug `about`), add 3–5 blocks → Publish → `/about`.
2. Page "⋯" menu → **Translate** → Hindi → translate the strings → Publish → `/hi/about`. Before translating, `/hi/about` shows English with the Hindi notice.
3. Snippets → Navigation menus → header (English) → add "About" → Publish → visible in the header within 10 s.
4. Snippets → Announcements → add one starting now (dismissible) → visible above the header on every page; dismiss → stays hidden after reload.
5. Settings → Site settings → contact email/WhatsApp → footer shows them.
6. Try creating a top-level page with slug `courses` → refused.

## Ops
- `just cms-revalidate` — force the website to refetch all CMS content (e.g. after a deploy or a direct DB fix).
- Renditions are generated on first API use into the `media` volume; originals are never served by Caddy.

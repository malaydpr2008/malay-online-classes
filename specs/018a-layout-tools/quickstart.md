# Quickstart: Layout tools for editors (Slice 018a)

Validation guide. Shapes: [contracts/blocks.md](contracts/blocks.md); model: [data-model.md](data-model.md).

## Setup (dev VM)
```bash
sudo hc-dev start && sudo hc-dev exec malay-online-classes -- just dev-up
just migrate && just seed-cms && just seed-courses
docker compose -f infra/docker/compose.dev.yml exec api python manage.py seed_cms --layout-sample
```
Open `http://<dev VM>:8080/landing-sample` and `/hi/landing-sample`; `/dev/blocks`, `/dev/ui`.

## Scenarios
1. **Existing pages unchanged (US2-1, SC-002):** before switching branches run `just ui-shots home-shell institute
   donate blog` on `main`, copy `.verify/ui-shots/` aside; on the slice branch run it again and compare. Vitest
   `legacy-markup` passes (byte-identical markup for legacy buttons and default cards).
2. **Section (US1):** in `/cms-admin/` add a Section to a page, try every layout, theme, alignment and a background
   photo; add a 4th column to a ½+½ layout → refused; publish; check phone and desktop widths, light/dark, en/hi.
3. **Buttons and cards (US2):** change a hero's buttons through style × size × icon; set a feature grid to plain,
   outlined, elevated; keyboard-tab through the page (focus ring visible).
4. **Saved block (US3):** as a Content Editor create a saved block (CTA banner), submit; as a Reviewer preview and
   publish; place it on two pages and one article; change its title, publish → all three update within 10 s; translate
   to Hindi → `/hi/...` shows Hindi; open the saved block's "Usage"; delete → confirmation lists the pages; pages render
   without it.
5. **Landing page (US4, SC-001):** the Owner builds a page like `/landing-sample` from scratch, timing it; record in
   `validation.md`.
6. **Checks:** `just verify --fast` while iterating; `just verify` before pushing; `just e2e-ci` runs the `layout`
   group axe checks; `just lighthouse` (advisory locally, gating in CI: `/landing-sample`).
7. **API cost (SC-006):** `just layout-load` prints the median time for `/api/v1/cms/pages/?path=/landing-sample` vs
   the same content with saved blocks inlined; record in `validation.md`.

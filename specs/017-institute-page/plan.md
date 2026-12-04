# Implementation Plan: Shreeji Tutorials Page (Slice 017)

**Branch**: `017-institute-page` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/017-institute-page/spec.md`

## Summary

`/institute` becomes a live CMS page composed from library blocks and filled with the owner's facts only (en + hi),
published once by the site setup after the owner's sign-off (merging = go-live). Two new server-only blocks: **#28
Contact & map** (address, hours, WhatsApp, Call, "Get directions" link; no embedded map) and **#36 Institute gallery**
(tabs for institute photos, student work with a CSS-only program filter, and films that play on tap), fed by a new
draft page `/institute/gallery` that holds the full collections. `LinkBlock` gains a "Call" target; the Partner
institute record gains a map link and the phone number. A round WhatsApp button (server markup) floats above the phone
tab bar on the two institute pages. Structured data adds an EducationalOrganization. Photos showing students need a
recorded guardian-consent confirmation. A coordination request asks the server to run `setup_site` on every deploy,
because production never received 016's content (research R9).

## Technical Context

**Language/Version**: Python 3.13, TypeScript strict

**Primary Dependencies**: Django 5.2, DRF, drf-spectacular, Wagtail 8.1, wagtail-localize; Next.js 16, next-intl
(all existing). No new dependency.

**Storage**: PostgreSQL: `institute_partnerinstitute.map_link` (new column), new table
`institute_institutegallerypage`. No Redis change.

**Testing**: pytest, Vitest, Playwright + axe, Lighthouse CI (new `/institute` leg)

**Target Platform**: Docker in the server's dev VM; production on the home server (deploys `main` after green CI)

**Project Type**: Web application (`apps/api`, `apps/web`, `packages/api-client`)

**Performance Goals**: home JS unchanged (~0 B); `/institute` LCP ≤ 2.0 s (hero headline), CLS ≤ 0.1; zero map
requests; no player request before a tap

**Constraints**: blocks are server components; no new shell-script handler (tabs/video reused, filter is CSS); kit +
tokens only; `Link` with `prefetch={false}` for "See full gallery"; WhatsApp/tel/directions hrefs built by the API

**Scale/Scope**: 5 stories, 26 FRs; 2 new blocks, 1 new page type, 1 LinkBlock target, 2 record fields, 1 composition,
1 shell-free floating button, 1 JSON-LD builder, 1 coordination request

## Constitution Check

*Gate: passed before Phase 0, re-checked after Phase 1 design.*

| Principle | How this slice complies | Status |
|---|---|---|
| I. API-first | WhatsApp, tel and directions hrefs, gallery collections, program labels and counts come from the API ([contracts/site-api.md](contracts/site-api.md), [contracts/blocks.md](contracts/blocks.md)); the web renders | ✅ |
| II. Vertical slices | Spec Kit flow; branch = spec folder; demoable with `just seed-cms` | ✅ |
| III. Test-first | Consent validation, link resolution, setup publish-once rule, directions builder, payloads: pytest with the code; every story has E2E (below) | ✅ |
| IV. Bilingual, structured | Composition en + hi from one content module; record and gallery texts via wagtail-localize; new UI strings in both files; library blocks only, each with one React component | ✅ |
| V. Premium, accessible, fast | Kit and tokens; axe on both pages en/hi × light/dark; no new client code; Lighthouse leg for `/institute` | ✅ |
| VI. Secure, private | Guardian-consent confirmation before a photo showing students can be saved (DPDP); consent flags never leave the API; no personal data collected; no new third-party origin (CSP unchanged) | ✅ |
| VII. Self-hosted | No map or third-party service; R29 keeps production content reproducible via `setup_site` | ✅ |
| VIII. Simplicity | Reuses blocks, tabs/video handlers, the 016 record and link rules; filter in CSS; deviations below | ✅ |
| IX. Automate | `/new-cms-block` for #28 and #36; `seed_cms --gallery-sample` (dev/CI) for repeatable gallery checks; `ui-shots` group `institute` | ✅ |

Post-design re-check: no new violations.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| A second page type (`InstituteGalleryPage`) with typed collection fields | one place for photos used by two pages (FR-016, FR-019) and one publish switch for the gallery (R4) | a gallery snippet adds admin screens; two copies drift |
| Setup publishes a page once (`first_published_at` rule) | owner decision: sign-off at wrap-up is the go-live; no server flag (R8) | a manual publish was offered and declined |
| Home reset when no person ever saved it (R10, owner to confirm) | production's home predates 016 and lacks the band | always-reset destroys edits; never-reset leaves the go-live half done |

## Project Structure

### Documentation (this feature)

```text
specs/017-institute-page/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md (next)
├── contracts/site-api.md · contracts/blocks.md · contracts/institute-composition.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
apps/api/
├── institute/
│   ├── models.py            # PartnerInstitute.map_link; InstitutePage.subpage_types; InstituteGalleryPage
│   ├── blocks.py            # GalleryPhotoBlock, StudentWorkBlock, FilmBlock, InstituteGalleryBlock (#36)
│   ├── gallery.py           # collections payload (live page only, count, program counts)
│   ├── api.py               # tel_href(), directions_href(), institute_payload() gains both
│   ├── content.py           # INSTITUTE_PROGRAMS, INSTITUTE_PAGE texts, institute_body(), ensure_institute_pages()
│   ├── migrations/0003_*    # map_link, gallery page
│   └── tests/               # test_gallery, test_consent, test_setup_publish, test_directions, test_composition
├── cms/blocks/contact_map.py  # #28
├── cms/blocks/common.py       # LinkBlock.call
├── cms/blocks/__init__.py     # register #28, #36 in the page body library
├── cms/api.py · serializers.py  # page_type institute/institute_gallery; payload `institute`, `gallery`
├── cms/management/commands/seed_cms.py  # institute pages; `--gallery-sample`; home upgrade rule (R10)
├── sharing/sitemap.py         # InstituteGalleryPage
└── workspace/menu.py          # unchanged unless a new top-level item appears (none planned)

apps/web/src/
├── blocks/ContactMap.tsx · blocks/InstituteGallery.tsx · blocks/registry.ts · blocks/fixtures.ts
├── components/institute/InstituteWhatsApp.tsx   # floating button (server)
├── app/[locale]/(site)/[[...slug]]/page.tsx     # FAB + JSON-LD for institute page types
├── lib/jsonld.ts              # educationalOrganization()
├── styles/globals.css         # program filter :has() rules, FAB clearance
└── messages: en.json, hi.json (namespace `institute`)

apps/web/tests/unit/  contact-map.test.ts · institute-gallery.test.ts · jsonld-institute.test.ts
apps/web/e2e/         institute-page.spec.ts · institute-gallery.spec.ts · institute-links.spec.ts (rewritten: links show once live) · helpers/routes.ts (ui-shots group, a11y routes)
.github/workflows/ci.yml       # Lighthouse leg `/institute`; mirrored in scripts/gate/steps.sh if a step is added
docs/                          # 05, 06 (#28, #36 status), 07, 08 (017 status), CLAUDE.md (slice 017 section)
```

**Structure Decision**: the institute app owns the gallery page, its blocks and the composition (slice 011 extends the
same app); block #28 lives in the CMS block library because it is placeable on any page (e.g. `/contact`).

## How each acceptance criterion is proven

| Spec item | Proof |
|---|---|
| US1, FR-001–011, SC-001–002 | `test_composition` (order, block kinds, link targets, texts ⊂ allow-list = SC-006); E2E `institute-page` en/hi at 390×844 (first screen contents, section order, 5 program cards in 2 groups, teachers, no empty sections, no donation block); owner timing at wrap-up (SC-001) |
| US1 sc. 6, 8, FR-012–013 | pytest: WhatsApp/tel links omitted without number/phone; E2E: hrefs equal the API's, FAB only on institute pages and phone width, absent without a number, never covers the last button |
| US2, FR-003, FR-015a, SC-007 | `test_setup_publish`: fresh → live en+hi; second run no-op; edited/unpublished → untouched; `--force` resets; phone filled only when empty; `setup_site` twice is safe; E2E `institute-links` (header/Menu/hero/band links present) |
| US3, FR-016–020 | `test_consent` (save refused, message); `test_gallery` (live-only, count, order, programs ≥ 2, unavailable film dropped, flags not exposed); E2E `institute-gallery` with `--gallery-sample` (tabs, filter, tap-to-play, full page, 404 while draft, no-JS) |
| US4, FR-014–015 | `test_directions` (map link validation, fallback search URL, none); Vitest `contact-map` (no iframe, hidden buttons when null, new-tab hint); E2E request log: no map host |
| US5, FR-024 | Vitest `jsonld-institute`; pytest sitemap includes the gallery page only when live; Rich Results via `just share-tunnel` at wrap-up |
| FR-021–023, SC-005 | `just i18n-check`; axe (`ui-a11y.spec.ts` routes); `ui-kit-guard`, `ui-tokens-guard`; `/ui-review /institute` |
| FR-025, SC-003–004 | Lighthouse CI: home leg unchanged, new `/institute` leg (LCP ≤ 2.0 s, CLS ≤ 0.1); E2E request log (no player before tap) |

## Performance budgets

Nothing new reaches the home page's JavaScript: #28 and #36 are server components (registry entries only), the filter
is CSS, tabs and films reuse the shell script's existing handlers, and the floating button is server markup. The
`globals.css` additions (filter, FAB clearance) are a few hundred bytes of CSS. `/institute`'s LCP element is the hero
headline (text); gallery images sit below the fold, lazy, with `sizes` and fixed aspect ratios. A Lighthouse leg for
`/institute` is added to CI.

## Production and coordination

- **R29 (App → Server)** in home-cloud `docs/07-coordination.md`: run `just setup-site` after `up` on every deploy
  (idempotent; never overwrites a person's edits) — research R9. Opened at wrap-up with the PR; until done, ask the
  server to run it once after the merge so `/institute` goes live.
- Production today: no Partner institute record, pre-016 home, no `/institute` (checked 2026-12-04 via the public API).
  After setup runs: record + teachers + `/institute` live, gallery draft; home upgraded only if no person ever saved
  it (R10).

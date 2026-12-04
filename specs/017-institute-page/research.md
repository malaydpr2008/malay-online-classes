# Research: Shreeji Tutorials Page (Slice 017)

Decisions made while planning, each with the alternatives weighed. Reuses 016 research R1 (links hide while a page
is not live), R3 (WhatsApp links built by the API) and R9 (owner facts in `institute/content.py`).

## R1. The page is composed from library blocks plus two new blocks

- **Decision:** the default `/institute` body uses existing blocks for hero (#1), achievements (#5 stats), teachers
  (#9 spotlight `chosen`), programs (#3 heading + two #4 feature grids, one per group), results timeline (#11, not in
  the default: no years yet), testimonials (#10 `manual`, empty in the default), upcoming (#23 CTA banner `simple`),
  FAQ (#20). Two new blocks: **#28 Contact & map** and **#36 Institute gallery**.
- **Rationale:** constitution IV (one block library) and VIII (no page-specific template); editors can reorder or
  remove sections like on any page. A block with nothing to show already takes no space (016 globals.css rule).
- **Alternatives:** a fixed page template with typed fields (rejected: editors lose the block options, two systems to
  maintain); block 26 now (rejected: 011 owns live program data).

## R2. "Call" is a fourth `LinkBlock` target

- **Decision:** `LinkBlock` gains `call` (boolean, "Call the partner institute"), exclusive with page / URL /
  WhatsApp. The API resolves it to `tel:+<digits>` from the record's phone, or drops the link when there is no phone
  (like WhatsApp). The setup fills the phone with `+91 94687 39118` only where it is empty (spec FR-015a).
- **Rationale:** the same "contact comes from one record" rule as WhatsApp (FR-012); the button hides by itself.
- **Alternatives:** an editor-typed `tel:` URL (rejected: duplicates the number, drifts when it changes).

## R3. Directions are a link the API builds; no map is embedded

- **Decision:** `PartnerInstitute.map_link` (optional, synchronised, `https` only, host `maps.app.goo.gl`,
  `goo.gl`, `google.com`/`www.google.com` with path `/maps…`, or `maps.google.com`). `institute.api.directions_href()`
  returns it when set, else `https://www.google.com/maps/search/?api=1&query=<address, url-encoded>`, else None.
  The link opens in a new tab (`target=_blank rel=noopener`, with an "opens in a new tab" hint); on phones the OS
  hands it to the Maps app.
- **Rationale:** owner decision (clarify 2026-12-04): no third-party origin, no CSP change, zero bytes.
- **Alternatives:** OpenStreetMap or Google embed after a tap (rejected by the owner); storing latitude/longitude
  (rejected: owners paste share links, not coordinates).

## R4. Collections live on the gallery page; `/institute` shows a selection

- **Decision:** a new page type `InstituteGalleryPage` (slug `gallery`, only child of `InstitutePage`, max one) has
  three StreamField-backed lists: `photos` (institute), `student_work` (each with a `program`), `films` (a library
  video or a YouTube link with title and optional poster). Block #36 on `/institute` reads the **live** gallery page
  and shows up to `count` items per collection (default 6) plus "See full gallery"; the gallery page renders the
  same component with every item. When the gallery page is not live (or every collection is empty) the block renders
  nothing.
- **Rationale:** one place to maintain photos (FR-016, FR-019); publishing the gallery page is the Owner's single
  switch for the whole gallery; no new snippet type.
- **Alternatives:** gallery snippets chosen from both pages (rejected: more admin screens); duplicate galleries on two
  pages (rejected: drift).

## R5. Student-work filter without JavaScript

- **Decision:** a radio group (kit `Radio`, `fieldset` + `legend`, "All" first) before the grid; CSS in
  `globals.css` hides items whose `data-program` differs from the checked radio using `:has()`. The five program
  keys are fixed (`INSTITUTE_PROGRAMS` in `institute/content.py`, labels in en/hi), so the CSS is static. Each
  radio's label carries its count ("Basic animation (4)"), so a screen-reader user hears the result size when
  choosing; no live region is needed. Shown only when the work spans two or more programs.
- **Rationale:** FR-017, FR-022 with zero bytes added to the shell script or any bundle; works with JavaScript off;
  radios are natively keyboard and screen-reader operable.
- **Alternatives:** a `data-enhance="filter"` handler (rejected: the shell script ships on every page); client
  component (rejected: route-local client code for a five-way filter).
- **Check:** `:has()` is in every browser the site supports (Baseline 2023); where unsupported, all work shows.

## R6. Tabs and films reuse the shell's `tabs` and `video` handlers

- **Decision:** block #36 renders the same markup as block #21 (`data-enhance="tabs"`, stacked panels with titles
  before upgrade) and each film as the existing video facade (`data-enhance="video"`, poster link to
  `/embed/video/{token}` or YouTube's facade). One collection → no tab list.
- **Rationale:** no new script; tap-to-play already proven (004); no-JS fallback built in.

## R7. Consent is a per-photo confirmation validated on save

- **Decision:** every gallery item (photos and student work) has `shows_students` and `guardian_consent` booleans;
  the block's `clean()` refuses a value with `shows_students` true and `guardian_consent` false ("Confirm that a
  guardian's consent is recorded before showing students"). Both are synchronised (not translated). The API never
  exposes these flags.
- **Rationale:** FR-020, DPDP (constitution VI); refusing at save also blocks publishing; revisions keep who
  confirmed and when (Wagtail revision log + auditlog).
- **Alternatives:** a custom image model with consent fields (rejected: migration of all images, consent belongs to
  where a photo is shown, not to the file).

## R8. The setup publishes `/institute` once; untouched pages get the current default

- **Decision:** `ensure_institute_page()` (016) becomes `ensure_institute_pages()`: it creates the page if missing;
  when the page **has never been published** (`first_published_at is None`) it writes the default body (en) and
  publishes it, then creates or refreshes the Hindi translation and publishes it. Once published (by the setup or a
  person) it is never touched again, even after an unpublish. The gallery page is created empty as a **draft**.
  `seed_cms --force` (dev/CI only) resets both languages to the default.
- **Rationale:** owner decision (clarify 2026-12-04): sign-off at wrap-up = go-live at merge; `first_published_at`
  is Wagtail's own, durable record that someone has put the page live.
- **Alternatives:** an `--publish-institute` flag the server must pass (rejected: needs a server change and a person
  to remember it).

## R9. Production must run `setup_site` on every deploy (coordination request)

- **Finding (2026-12-04):** production's deploy steps are build → backup → migrate → up → health; `setup_site` ran
  only at the first deploy (2026-11-11). So 016's content never reached production: `GET /api/v1/cms/site/` has
  `institute: null`, the home page still has the pre-016 composition, and `/institute` is 404.
- **Decision:** open **R29 (App → Server)** in the home-cloud coordination file: run `just setup-site` after `up` on
  every deploy (it is idempotent and never overwrites a person's edits; a failure is logged and does not roll back).
  The app side: `setup_site` gets a test that it is safe to run twice and on a site where a person edited pages.
  Until the server does it, the wrap-up asks the server to run it once by hand.
- **Alternatives:** a `post_migrate` handler that writes content during `migrate` (rejected: hidden side effect,
  runs in tests); a data migration (rejected: Wagtail pages in historical models are fragile).

## R10. Production's home page: upgrade only if no person has edited it

- **Decision (owner to confirm at plan review):** `seed_cms` (and so `setup_site`) resets the home page to the current
  default composition when **every revision of it was made by the setup** (`Revision.user is None` for all), i.e.
  no person ever saved it. A home page any person has saved is left alone, and the wrap-up tells the owner how to add
  the band by hand.
- **Rationale:** production's home still has the pre-016 default; without this, the band (and its "See Shreeji
  Tutorials" button) never appears there, and the slice's go-live is half done.
- **Alternatives:** leave production's home alone (owner adds the band by hand in `/cms-admin/`); always reset
  (rejected: would destroy edits).

## R11. Floating WhatsApp button is server markup on the two institute page types

- **Decision:** the catch-all route renders `<InstituteWhatsApp href>` (server component, kit `buttonClasses`, round,
  `fixed` above the phone tab bar via the existing `--tabbar-height` token, hidden from `md` up, `aria-label`
  "WhatsApp Shreeji Tutorials") when `page.page_type` is `institute` or `institute_gallery` and the payload's
  `institute.whatsapp_href` is set. The page gets bottom padding equal to the button so the last section is never
  covered. `page_type` gains `institute` and `institute_gallery`; the page payload gains `institute` (the same
  object as `SiteChrome.institute`, plus `tel_href` and `directions_href`) for those two types only.
- **Rationale:** FR-013 without client code or a shell change; other pages unaffected.

## R12. Structured data

- **Decision:** `@/lib/jsonld` gains `educationalOrganization(institute, teachers, locale, path)`:
  `EducationalOrganization` + `LocalBusiness` types, name, url, address (`PostalAddress`, `streetAddress` = the
  record's address, `addressCountry` IN), `telephone`, `openingHoursSpecification` (times; days when set),
  `employee` (the spotlight's teachers by name and job title), `parentOrganization` → the site's Organization `@id`.
  Plus breadcrumbs, and the first FAQ block's FAQPage (existing `firstFaqSchemaOnly`).
- **Rationale:** FR-024; local search in Dungarpur.

## R13. Performance

- `/institute`: the LCP element is the hero headline (text); photos below the fold are lazy with `sizes`; block #36
  and #28 add no client code; tabs/video reuse shell handlers; the filter is CSS. Home: unchanged (only a new block
  type in the registry, server-only). Expected home JS delta 0 B (checked by CI); `/institute` gets a Lighthouse
  entry in the CI matrix (LCP ≤ 2.0 s, CLS ≤ 0.1).

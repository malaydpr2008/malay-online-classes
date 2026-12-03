# Tasks: Shreeji Tutorials Page (Slice 017)

**Input**: `specs/017-institute-page/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside
the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` = can run in parallel (different files, no unfinished
dependency).

**Where to run**: the server's dev VM (`sudo hc-dev exec malay-online-classes -- …`). Run `just dev-restart` after
switching to the branch. Use `/new-cms-block` for blocks #28 and #36.

## Phase 1: Setup

- [X] T001 [P] Add the `institute` message namespace to `apps/web/messages/en.json` and `apps/web/messages/hi.json` with every key of contracts/blocks.md § Messages (`visitUs`, `whatsapp`, `call`, `directions`, `newTab`, `gallery`, `tabPhotos`, `tabWork`, `tabFilms`, `filter`, `all`, `fullGallery`, `fab`); list `institute` in the namespaces of `apps/web/src/components/shell/LocaleDocument.tsx` only if a client component needs it (none planned: blocks read it with `getTranslations` on the server); run `just i18n-check`
- [X] T002 [P] Add `INSTITUTE_PROGRAMS` to `apps/api/institute/content.py` (data-model.md table: keys `school-english`, `college-english`, `art`, `animation`, `game-dev` with en/hi labels) and a helper `program_label(key, language) -> str | None`

## Phase 2: Foundational (blocks all stories)

- [X] T003 Write `apps/api/institute/tests/test_models.py` additions, then in `apps/api/institute/models.py` add `PartnerInstitute.map_link = models.URLField(max_length=300, blank=True, help_text="Paste the institute's Google Maps share link")` with a validator: `https` only; host `maps.app.goo.gl`, `goo.gl` (path starts `/maps`), `google.com` / `www.google.com` (path starts `/maps`) or `maps.google.com` ("Paste a Google Maps link (https://maps.app.goo.gl/… or https://www.google.com/maps/…)."); add `SynchronizedField("map_link")` to `override_translatable_fields`; expose it in the snippet edit panels (`apps/api/institute/wagtail_hooks.py`)
- [X] T004 Write `apps/api/institute/tests/test_consent.py`, then create `apps/api/institute/blocks.py`: `GalleryPhotoBlock` (`api_component = "InstitutePhoto"`; `image` ImageBlock widths 480/800/1200/1600 with required alt text, `caption` Char ≤ 160 default "", `shows_students` Boolean, `guardian_consent` Boolean; `clean()` raises on `guardian_consent` "Confirm that a guardian's consent is recorded before showing students." when `shows_students and not guardian_consent`; API representation drops both flags), `StudentWorkBlock(GalleryPhotoBlock)` (`api_component = "StudentWork"`, `program` ChoiceBlock over `INSTITUTE_PROGRAMS`, optional; API adds `program` and localised `program_label`), `FilmBlock` (`api_component = "InstituteFilm"`, the fields and API shape of `cms.blocks.video.VideoEmbedBlock`, reusing its representation); flags synchronised for wagtail-localize (not translatable segments). Tests: refused save message, accepted with consent, flags absent from the API value
- [X] T005 In `apps/api/institute/models.py` add `InstituteGalleryPage(BasePage)`: `parent_page_types = ["institute.InstitutePage"]`, `subpage_types = []`, `max_count_per_parent = 1`, `clean()` refusing any slug but `gallery` ("The gallery page's slug must be “gallery”."), `intro = TextField(blank=True, max_length=300)`, and three StreamFields `photos` (≤ 60), `student_work` (≤ 120), `films` (≤ 24) using the blocks of T004; set `InstitutePage.subpage_types = ["institute.InstituteGalleryPage"]`; tests in `apps/api/institute/tests/test_page.py` (slug rule, one per parent, only under InstitutePage); `just makemigrations` → `apps/api/institute/migrations/0003_*.py`
- [X] T006 Write `apps/api/institute/tests/test_api.py` additions, then in `apps/api/institute/api.py` add `tel_href(record)` (`"tel:+" + digits of phone`, None when empty), `directions_href(record)` (`map_link`, else `"https://www.google.com/maps/search/?api=1&query=" + quote(address)` when an address is set, else None) and include `tel_href` and `directions_href` in `institute_payload()`; update `PartnerInstituteSerializer` in `apps/api/cms/serializers.py`; tests: tel formatting, map link preferred, address fallback URL-encoded (Hindi too), None with neither
- [X] T007 Add the `call` target to `LinkBlock` in `apps/api/cms/blocks/common.py`: `call = blocks.BooleanBlock(required=False, label="Call the partner institute", help_text="Calls the phone number from Settings → Partner institute")`; exactly one of page / URL / WhatsApp / call ("Choose a page, enter a URL, or tick WhatsApp or Call (exactly one)."); `link_payload()` resolves it to `{label, href: tel_href, external: False}` or None; tests in `apps/api/cms/tests/test_links.py` (href, None without phone, two targets refused)
- [X] T008 `page_type` gains `institute` and `institute_gallery` in `apps/api/cms/api.py` (`_page_types`) and both `ChoiceField`s in `apps/api/cms/serializers.py`; the resolve payload adds `institute: Institute | null` for those two types, and for `institute_gallery` also `intro` and `gallery` (all items, `gallery_href: null`) from T019's builder (stub returning empty collections until T015); tests in `apps/api/institute/tests/test_page.py`; `just gen-client`
- [X] T009 Use `/new-cms-block ContactMap` for **#28** (contracts/blocks.md § #28): `apps/api/cms/blocks/contact_map.py` (`heading` default "", `show_hours` default True, `show_directions` default True, pages only; API value adds `institute` from `institute_payload(get_language())`), register it in the page body library; `apps/web/src/blocks/ContactMap.tsx` (server, kit `SectionHeading`/`buttonClasses`, `<address>`, hours via `@/lib/hours`, buttons left out when their href is null, "Get directions" `target="_blank" rel="noopener"` with visually hidden `institute.newTab`, full-width buttons under 400 px, ≥ 44 px targets; nothing when `institute` is null), registry, fixtures, `/dev/blocks`; Vitest `apps/web/tests/unit/contact-map.test.ts` (no `<iframe>`, no third-party `src`, null hrefs hide buttons, new-tab hint present); pytest for the API value

**Checkpoint**: `just verify --fast` green; `/dev/blocks` shows #28 in every theme.

## Phase 3: User Story 1 - A parent finds teachers, programs, address and WhatsApp in under a minute (P1) 🎯 MVP

**Goal**: the composed `/institute` page in en and hi with every WhatsApp entry point. **Independent test**: `just seed-cms --force`, open `/institute` and `/hi/institute` at 390×844, check sections, hrefs and the floating button.

- [X] T010 [US1] Write `apps/api/institute/tests/test_composition.py`, then add to `apps/api/institute/content.py` the `INSTITUTE_PAGE` texts (en/hi, SEO title and description) and `institute_body(texts, teachers)` building blocks 1–7, 9–11 of contracts/institute-composition.md (exact texts, themes, spacings, link targets: WhatsApp / call); tests: block order and kinds, every WhatsApp/call link target, both languages, and SC-006: every text equals an entry of an allow-list taken from the contract (no fee, age, timing or invented claim)
- [X] T011 [P] [US1] Create `apps/web/src/components/institute/InstituteWhatsApp.tsx` (server): round kit button, `aria-label` = `institute.fab`, `fixed` above the phone tab bar (existing tab-bar height token), hidden from `md`, renders nothing without `href`; add the clearance padding rule to `apps/web/src/styles/globals.css` (page bottom padding equal to the button on institute pages at phone width)
- [X] T012 [US1] In `apps/web/src/app/[locale]/(site)/[[...slug]]/page.tsx` render `InstituteWhatsApp` with `page.institute?.whatsapp_href` when `page.page_type` is `institute` or `institute_gallery` (no other page type); keep `CmsPageView` unchanged for other pages
- [X] T013 [US1] E2E `apps/web/e2e/institute-page.spec.ts` (imports `test`/`expect` from `e2e/helpers/test.ts`): en and hi at 390×844 — first screen contains eyebrow, name, "Dungarpur", what is taught, "April 2027", "WhatsApp us", "Call"; section order hero → stats → teachers → programs (2 groups, 5 cards) → upcoming → FAQ → visit us; both teachers; no donation block; no empty heading; every `wa.me` href equals the API's `whatsapp_href` and the Hindi greeting on `/hi`; the floating button shows on `/institute` only at phone width and never overlaps the last section's buttons; at 1280 px no floating button; JavaScript disabled → all links present
- [X] T014 [US1] Add `/institute` (and `/hi/institute`) to the route groups in `apps/web/e2e/helpers/routes.ts` (a11y routes and a new `institute` ui-shots group)

**Checkpoint**: US1 works on a dev DB after `just seed-cms --force`; commit `feat: institute page composition (017 US1)`.

## Phase 4: User Story 2 - The page goes live made only of real facts, after the Owner's sign-off (P1)

**Goal**: setup fills and publishes `/institute` once (en + hi); phone filled; home upgraded only when no person ever saved it. **Independent test**: fresh DB → `setup_site` → page live, links visible; edit/unpublish → rerun → unchanged.

- [X] T015 [US2] Write `apps/api/institute/tests/test_setup_publish.py`, then replace `ensure_institute_page()` with `ensure_institute_pages(teachers)` in `apps/api/institute/content.py` (research R8): create the page if missing; when `first_published_at is None`, set the default body (en), SEO fields, publish, then create or refresh the Hindi translation (wagtail-localize, the `hi` texts) and publish it; never touch a page published once (even if now unpublished); create `InstituteGalleryPage` (slug `gallery`, title "Gallery"/"गैलरी") as an empty **draft** with a Hindi draft; `ensure_partner()` sets `phone = "+91 94687 39118"` only where it is empty (FR-015a). Tests: fresh → live en + hi; rerun no-op; edited → untouched; unpublished → stays unpublished; existing 016 draft (never published, empty body) → filled and published; phone not overwritten
- [X] T016 [US2] Update `apps/api/cms/management/commands/seed_cms.py`: call `ensure_institute_pages()`; `--force` (explicit only; never passed by `setup_site`) resets `/institute` en + hi to the default and publishes them; home rule (research R10): when every `Revision` of the English home has `user is None`, reset en + hi home to the current default composition (log "Home page upgraded to the current default composition."); tests in `apps/api/cms/tests/test_seed.py` (person-saved home untouched; setup-only home upgraded) and `apps/api/core/tests/test_setup_site.py` (`setup_site` twice is safe; no demo content)
- [X] T017 [US2] Rewrite `apps/web/e2e/institute-links.spec.ts` for the live page, and update `apps/web/e2e/home-band.spec.ts` (its "See Shreeji Tutorials" now shows) plus any other E2E asserting the institute links are hidden (`grep -rn "draft\|toHaveCount(0)" apps/web/e2e`): header/Menu link, home hero "Visit Shreeji Tutorials" and band "See Shreeji Tutorials" present and pointing at `/institute` (en) and `/hi/institute` (hi); keep the "hidden while not live" case as a pytest (`apps/api/institute/tests/test_page.py`: unpublish → links omitted, resolve 404; a live gallery page under an unpublished `/institute` → resolve 404, FR-019)
- [X] T018 [P] [US2] Update the CMS docs comment in `apps/api/institute/models.py` (`InstitutePage` docstring: published once by setup) and `apps/api/core/management/commands/setup_site.py` docstring (institute page live, gallery draft, home upgrade rule)

**Checkpoint**: commit `feat: setup publishes the institute page once (017 US2)`.

## Phase 5: User Story 3 - Galleries and films, with students' privacy protected (P2)

**Goal**: block #36 on `/institute` and the full `/institute/gallery`. **Independent test**: `just seed-cms --gallery-sample`, publish the gallery page, check tabs, filter, films, full page, 404 while draft.

- [X] T019 [US3] Write `apps/api/institute/tests/test_gallery.py`, then implement `apps/api/institute/gallery.py`: `gallery_payload(language, count: int | None)` reading the **live** `InstituteGalleryPage` (translation in `language`, English fallback) → `collections` (non-empty only, order photos → work → films, each limited to `count`), `programs` (keys present in shown work with localised labels and counts; `[]` when fewer than 2), `gallery_href` (the gallery page path in `language`, or None when `count is None`); films whose video is unavailable are dropped (existing Playable rules); gallery page not live → `collections: []`. Wire it into T008's resolve payload (`count=None`)
- [X] T020 [US3] Use `/new-cms-block InstituteGallery` for **#36**: `apps/api/institute/blocks.py` `InstituteGalleryBlock` (`heading` default "", `count` Integer 3–12 default 6, pages only; API value = `gallery_payload(get_language(), count)` + heading) registered in the page body library; add block 8 (contracts/institute-composition.md) to `institute_body()` and its test
- [X] T021 [US3] `apps/web/src/blocks/InstituteGallery.tsx` (server; contracts/blocks.md § #36): nothing when `collections` is empty; ≥ 2 collections → block #21's tab markup (`data-enhance="tabs"`, stacked titled panels before upgrade), 1 → sub-heading; photo/work grid with API renditions, `srcset`/`sizes`, `loading="lazy"`, fixed aspect ratio, captions, block #13's popover lightbox; work filter: `fieldset`/`legend` (`institute.filter`), kit `Radio`s "All (n)" and "Label (n)", items with `data-program`; films via block #14's facade (`data-enhance="video"`); "See full gallery" kit outline button with `Link` `prefetch={false}` when `gallery_href`; registry, fixtures, `/dev/blocks`
- [X] T022 [US3] Program filter CSS in `apps/web/src/styles/globals.css`: for each of the five keys, `[data-gallery]:has(input[value="<key>"]:checked) [data-program]:not([data-program="<key>"]) { display: none }` (tokens only; "All" shows everything); Vitest `apps/web/tests/unit/institute-gallery.test.ts` (empty → null, one collection → no tablist, filter only with ≥ 2 programs, plus a pytest `apps/api/institute/tests/test_filter_css.py` that reads `apps/web/src/styles/globals.css` and checks a rule exists for every `INSTITUTE_PROGRAMS` key)
- [X] T023 [US3] Gallery page rendering: in `apps/web/src/app/[locale]/(site)/[[...slug]]/page.tsx` render `page_type === "institute_gallery"` as title + intro + `InstituteGallery` with `page.gallery` (all items) + body blocks; the floating button from T012 applies
- [X] T024 [US3] Dev/CI sample: `seed_cms --gallery-sample` (refuses production via `core.seeding.refuse_in_production`) adds generated Pillow images (no media in git) to the gallery page: 4 institute photos (1 with `shows_students` + consent), 6 student works across `art` and `animation`, 1 film using a seeded library video or a YouTube URL from `ytsync` fixtures, then publishes the gallery page
- [X] T025 [US3] E2E `apps/web/e2e/institute-gallery.spec.ts`: before the sample → no gallery section, `/institute/gallery` 404; after → three tabs (keyboard arrows), filter by "Basic animation" shows only animation pieces, "All" restores; film: no player/YouTube request before the tap, plays after; "See full gallery" → `/institute/gallery` with all items; `/hi/institute/gallery` Hindi labels; JavaScript disabled → panels stacked and radios still filter; add `/institute/gallery` to `e2e/helpers/routes.ts`

**Checkpoint**: commit `feat: institute gallery and films (017 US3)`.

## Phase 6: User Story 4 - The visit-us section helps a parent reach the institute (P2)

**Goal**: directions, call and hours from the one record. **Independent test**: change the record in Settings; the page follows; no map request.

- [X] T026 [US4] Revalidation: confirm `apps/api/institute/signals.py` revalidates on `PartnerInstitute` save (016) and extend its test for `map_link`/`phone` changes
- [X] T027 [US4] E2E additions in `apps/web/e2e/institute-page.spec.ts`: "Get directions" href = maps search for the address (no map link in the seed), opens in a new tab; "Call" href `tel:+919468739118`; request log on `/institute` has no request to `google.com`, `maps.*`, `goo.gl` or any map host; without a WhatsApp number (API fixture via Settings change in a serial test) every WhatsApp button and the floating button disappear

**Checkpoint**: commit `feat: contact and directions block (017 US4)`.

## Phase 7: User Story 5 - Search engines and shares present the institute correctly (P3)

- [X] T028 [P] [US5] Write `apps/web/tests/unit/jsonld-institute.test.ts`, then add `educationalOrganization()` to `apps/web/src/lib/jsonld.ts` (research R12: `@type: ["EducationalOrganization", "LocalBusiness"]`, name, url, `PostalAddress` (streetAddress, addressCountry IN), telephone, `openingHoursSpecification`, `employee` from the spotlight block, `parentOrganization` → the site Organization `@id`); render it with breadcrumbs and `firstFaqSchemaOnly` in the catch-all route for `page_type === "institute"`
- [X] T029 [P] [US5] `apps/api/sharing/sitemap.py`: add `InstituteGalleryPage` to the `pages` section types; test in `apps/api/sharing/tests/` (listed only when live; hreflang only with both languages)
- [X] T030 [US5] Metadata: `generateMetadata` for both page types uses `pageMetadata()` with the API's `seo`, `translations` and `fallback` (verify, no new code if the catch-all already does; add a unit test that `/institute` metadata carries the API image)

**Checkpoint**: commit `feat: institute structured data and sitemap (017 US5)`.

## Phase 8: Polish & cross-cutting

- [X] T031 Lighthouse: add a `/institute` leg to the matrix in `.github/workflows/ci.yml` (same gates as other pages, not advisory); if a gate step is added, mirror it in `scripts/gate/steps.sh` (`check-gate-parity.mjs`)
- [X] T032 [P] Docs: `docs/06-cms-blocks.md` (status slice 017: #28 built, new #36 Institute gallery, LinkBlock `call`), `docs/05-information-architecture.md` (§ Shreeji Tutorials page: directions link instead of a map; gallery page), `docs/07-institute.md` (phone = WhatsApp number; map link), `apps/web/src/config/upcoming-routes.ts` (drop `/institute/gallery` if listed), `CLAUDE.md` (a short "Institute page (slice 017)" section: composition in `institute/content.py`, publish-once rule, gallery page, consent flag, no map embed)
- [ ] T033 Coordination: draft **R28 (App → Server)** text for home-cloud `docs/07-coordination.md` (run `just setup-site` after `up` on every deploy; idempotent; never overwrites edits; what it does to production today: record, teachers, `/institute` live, gallery draft, home upgrade only if never saved by a person); open it by PR in that repo at wrap-up (edit only our rows + a Log line)
- [ ] T034 `just verify` (full, with E2E); `/ui-review /institute` and `/ui-review /institute/gallery` (with the sample) in en/hi × light/dark at 390 and 1280; `just ui-shots institute` for the owner; the owner's under-a-minute phone check in en and hi (SC-001); record measurements in `specs/017-institute-page/validation.md`; roadmap 017 → ✅ at merge (`docs/08-slice-roadmap.md`)

## Dependencies & execution order

- Phase 1 → Phase 2 (T003–T009) → US1 (T010–T014) → US2 (T015–T018) → US3 (T019–T025) → US4 (T026–T027) → US5 (T028–T030) → Polish.
- US2 depends on US1's `institute_body()`; US3 adds block 8 to it; US4's E2E needs the composition; US5 is independent after Phase 2 (T028, T029 can run any time after T008).
- Within Phase 2: T003, T004, T006 touch different files ([P] in practice once T002 is done); T005 needs T004's blocks; T008 needs T005; T009 needs T006.

## Parallel examples

- Phase 1: T001 ∥ T002.
- US1: T011 ∥ T010 (web vs API).
- US5: T028 ∥ T029.
- Polish: T032 ∥ T031.

## Implementation strategy

MVP = Phases 1–4 (US1 + US2): a live, fact-only `/institute` with WhatsApp, Call, directions and the visit-us block,
published by setup. US3 (gallery) ships in the same slice but renders nothing until the owner sends photos. Commit per
story (`feat: … (017 USx)`), `just verify --fast` after each, full `just verify` before pushing.

## Phase 9: Convergence

- [X] T035 Write `apps/api/institute/tests/test_gallery.py` for `institute.gallery.gallery_payload` (live page only, English fallback, per-collection `count`, order photos → work → films, `programs` only with ≥ 2 programs, unplayable films dropped, `gallery_href` null on the gallery page) per T019, FR-017, FR-018 (missing)
- [X] T036 Update `data-model.md`, `contracts/site-api.md` and `contracts/blocks.md` to the built shape (gallery block first in the gallery page body instead of `intro`/`gallery` fields; blocks in `cms/blocks/institute_gallery.py`; messages under `blocks.contactMap`, `blocks.instituteGallery`, `institute.fab`) per plan: project structure (partial)

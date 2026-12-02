# Tasks: Public Redesign & Home Page (Slice 016)

**Input**: `specs/016-public-redesign-home/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

**Where to run**: the dev PC (Docker Desktop, database hub) or the CI stack. Run `just dev-restart` after switching to the branch.

## Phase 1: Setup

- [X] T001 Create the `institute` app (`apps/api/institute/` with `__init__.py`, `apps.py` (`InstituteConfig`, `ready()` imports `signals`), `models.py`, `tests/__init__.py`, `tests/conftest.py` clearing the cache like `apps/api/donations/tests/conftest.py`), add `"institute"` to `INSTALLED_APPS` in `apps/api/config/settings/base.py` after `"cms"` and before `"wagtail.admin"`
- [X] T002 [P] Add the contract strings to `apps/web/messages/en.json` and `apps/web/messages/hi.json` (contracts/ui.md § Strings): change `nav.institute` to "Shreeji Tutorials" / "श्रीजी ट्यूटोरियल्स"; add `footer.partnerInstitute`, `footer.whatsapp`, `footer.call`, `footer.everyDay`, `donate.supportLine.text`, `donate.supportLine.cta`; run `just i18n-check`

## Phase 2: Foundational (blocks all stories)

- [X] T003 Write `apps/api/institute/tests/test_models.py`, then add to `apps/api/institute/models.py` (data-model.md): `InstitutePage(BasePage)` with `parent_page_types = ["cms.HomePage"]`, `subpage_types: list[str] = []`, `max_count_per_parent = 1`, `clean()` refusing any slug but `institute` ("The institute page's slug must be “institute”."), `verbose_name = "Institute page"`; and `PartnerInstitute(TranslatableMixin, models.Model)` with `name` Char(80) required, `address` Text(max_length=300) blank, `whatsapp_message` Char(200) default "Hello Shreeji Tutorials, I would like to know about your classes.", `whatsapp` Char(15) blank with `cms.models.whatsapp_validator` ("Digits only, with country code (e.g. 919876543210)."), `phone` Char(20) blank, `opens_at` Time null/blank, `closes_at` Time null/blank, `open_days` `ArrayField(PositiveSmallIntegerField(choices=ISO weekdays 1–7), default=list, blank=True)`; `override_translatable_fields` = `SynchronizedField` for `whatsapp`, `phone`, `opens_at`, `closes_at`, `open_days`; `clean()`: `closes_at` after `opens_at` when both set, `open_days` unique; unique constraint on `locale` (`institute_partner_locale`); `__str__` = name + locale. Tests: validation messages, synchronised fields after a Hindi translation sync, one record per locale; `just makemigrations` → `apps/api/institute/migrations/0001_initial.py`
- [X] T004 In `apps/api/cms/models.py` set `RESERVED_SLUG_OWNERS = {"donate": "donations.DonatePage", "institute": "institute.InstitutePage"}`; test in `apps/api/institute/tests/test_page.py` that a `StandardPage` can't take `institute` and an `InstitutePage` can, and a second `InstitutePage` under home is refused
- [X] T005 Write `apps/api/institute/tests/test_api.py`, then implement `apps/api/institute/api.py`: `partner(language) -> PartnerInstitute | None` (the record in `language`, falling back to English like `cms.api._in_language`); `whatsapp_href(record) -> str | None` = `"https://wa.me/" + whatsapp + "?text=" + quote(whatsapp_message, safe="")` (None without a number); `institute_payload(language) -> dict | None` with the exact shape of contracts/site-api.md (`name`, `address`, `phone`, `whatsapp_href`, `hours` = `{opens: "HH:MM", closes: "HH:MM", days: sorted}` or None unless both times are set). Tests: None without a record; en and hi shape; Hindi message percent-encoded as UTF-8; `hours` None with one time missing; `days` sorted
- [X] T006 Add `institute` to the site chrome: `apps/api/cms/api.py` `site_payload()` gets `"institute": institute_payload(language)`; `apps/api/cms/serializers.py` adds a typed `PartnerInstituteSerializer` (+ `HoursSerializer`) and `institute = PartnerInstituteSerializer(allow_null=True)` on `SiteChromeSerializer`; test in `apps/api/cms/tests/` that `/api/v1/cms/site/?locale=hi` returns it; `just gen-client`
- [X] T007 Create `apps/api/institute/content.py` (research R9) with the owner facts of `docs/07-institute.md` and functions used by seeds and setup, all idempotent: `ensure_partner()` (English record: name "Shreeji Tutorials", address "BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan", whatsapp "919468739118", opens 10:00, closes 20:00, open_days empty until the owner confirms; Hindi translation with name "श्रीजी ट्यूटोरियल्स" and a Hindi message), `ensure_teachers()` (Instructor "Padmja Dixit", title "English · Class 9 to 12 and college"; "Malay Dixit", title "Art, animation and game development"; no photos; Hindi titles), `ensure_institute_page()` (English `InstitutePage` draft under home, slug `institute`, title "Shreeji Tutorials", never published here), and `BAND` text in en and hi (contracts/home-composition.md § Band content); tests `apps/api/institute/tests/test_content.py` (idempotent; page stays a draft on rerun; no images)

**Checkpoint**: `just verify --fast` green; `/api/v1/cms/site/` shows `institute` after `ensure_partner()`.

## Phase 3: User Story 1 - A Visitor meets Shreeji Tutorials on the home page and contacts it (P1) 🎯 MVP

**Goal**: the band on the default home page with a working "WhatsApp us". **Independent test**: `just seed-cms --force`, open `/` and `/hi` on phone and desktop sizes, check the band and the WhatsApp href.

- [X] T008 [US1] Extend `LinkBlock` in `apps/api/cms/blocks/common.py`: new `whatsapp = blocks.BooleanBlock(required=False, label="WhatsApp chat with the partner institute")`; `clean()` requires exactly one of page, URL, WhatsApp when the link isn't empty ("Choose a page, enter a URL or tick WhatsApp (exactly one)."); `link_payload()` gains a `whatsapp` argument resolved with `institute.api.partner(get_language())` → `{label, href: whatsapp_href, external: True}` or None; update `get_api_representation` and keep the OpenAPI `Link` schema unchanged. Tests in `apps/api/cms/tests/test_links.py`: href per language (inside `translation.override("hi")`), None without a record or number, two targets refused, existing page/URL behaviour unchanged
- [X] T009 [US1] Rewrite `home_body()` and the `HOME` en/hi texts in `apps/api/cms/seed_content.py` to the order and options of contracts/home-composition.md (hero secondary → `InstitutePage` page link, featured `course_carousel`, band = `heading` + `stats` + `instructor_spotlight` (chosen: the two teachers) + `cta_banner` (button 1 → `InstitutePage`, button 2 → WhatsApp link) all `theme: accent`, `path_showcase`, `qa_highlights`, `testimonials`, `upi_donation` compact, `faq`); drop the old institute CTA banner and the "why" feature grid (research R10); make `seed_cms` call `ensure_partner()`, `ensure_teachers()`, `ensure_institute_page()` before building the body; test `apps/api/cms/tests/test_seed.py`: block types in exact order, band blocks share `accent`, link kinds as above, band facts equal `institute.content`
- [X] T010 [US1] Make `apps/api/core/management/commands/setup_site.py` (production) call the same three `ensure_*` functions and write the same default composition when it creates the home page (it must not overwrite an existing home); test in `apps/api/core/tests/` (idempotent, institute page stays a draft, partner record present)
- [X] T011 [US1] Verify each band block renders correctly on the `accent` theme with `spacing` `none`/`sm` in `apps/web/src/blocks/` (`Heading`, `Stats`, `InstructorSpotlight`, `CtaBannerBlock`): the four read as one band (no doubled padding between them), teacher cards without photos show the no-photo layout, buttons are ≥ 44 px; fix only CSS/markup in those server components, no client code; add the band to the `/dev/blocks` fixtures in `apps/web/src/blocks/fixtures.ts`
- [X] T012 [US1] Write `apps/web/e2e/home-band.spec.ts` (import `test`/`expect` from `e2e/helpers/test.ts`): after `seed-cms --force`, on `/` and `/hi` the band follows the featured-courses section and shows the label, name, three numbers, both teacher names, "New batches from April 2027" (and Hindi), "WhatsApp us" whose `href` starts `https://wa.me/919468739118?text=`; "See Shreeji Tutorials" is absent (draft page); at 360 × 740 the band starts within 5 viewport heights, `scrollWidth <= clientWidth`, every band button ≥ 44 px tall; axe clean in light and dark

**Checkpoint**: US1 works on its own. `just verify` (has E2E). Commit `feat: Shreeji Tutorials band on the home page (016 US1)`.

> **Verified on the Linux laptop (2026-11-28)** with a local toolchain (uv + Python 3.13, Node 24 + pnpm, `just`,
> a private Postgres 17 + pgvector on port 55432; no Docker, so no Caddy, Redis or video worker). Migrations
> regenerated with `makemigrations` (cms 0014, courses 0013, donations 0006, qa 0006, institute 0001), client
> regenerated. Fixes found by running: `HomePage.subpage_types` lists `InstitutePage`; `seed_cms` refreshes the home
> after adding `/institute` under it (stale tree fields). E2E (desktop Chromium, `next start` against `runserver`):
> `home-band`, `cms-home`, `cms-blocks` green. Mobile WebKit, Lighthouse and the CI stack are still owed to CI.
>
> Additions made while implementing: `CtaBannerBlock` drops hidden buttons from its API value (a draft page link
> was `null` inside `buttons`); empty block sections are hidden by CSS (`section[data-block]:has(> div:empty)`);
> `BlockFrame` sets `data-spacing`, and consecutive unspaced accent sections get an even gap (globals.css).

## Phase 4: User Story 2 - An Admin keeps the institute's contact details in one place (P1)

**Goal**: one translatable "Partner institute" record drives the band and the footer. **Independent test**: edit the record in `/cms-admin/`, see the footer change in en and hi within a minute.

- [X] T013 [US2] Register `PartnerInstitute` in `apps/api/institute/wagtail_hooks.py` with a `SnippetViewSet` (`add_to_settings_menu = True`, menu label "Partner institute", icon `site`, panels grouped "Institute" (name, address), "Contact" (whatsapp with the validator's help text, phone), "Opening hours" (opens_at, closes_at, open_days as checkboxes), "WhatsApp message"); make it translatable through wagtail-localize like `Footer`; confirm `apps/api/workspace/tests/test_menu.py::test_every_item_is_grouped` still passes (it sits inside "settings"); test in `apps/api/institute/tests/test_admin.py` that an Admin can edit it and a Content Editor can't (docs/04 roles)
- [X] T014 [US2] Create `apps/api/institute/signals.py`: `post_save` and `post_delete` of `PartnerInstitute` call `cms.revalidate.schedule()`; test in `apps/api/institute/tests/test_signals.py` (schedule called on save and delete; mock `cms.revalidate.schedule` the way the existing `cms` signal tests do)
- [X] T015 [P] [US2] Write `apps/web/tests/unit/hours.test.ts`, then implement `apps/web/src/lib/hours.ts` (server only, contracts/ui.md § Hours formatter): `formatHours(hours, locale)` with `Intl.DateTimeFormat` for `en-IN`/`hi-IN`; minutes only when not `:00`; consecutive ISO days collapse to ranges, gaps give lists, all seven → `footer.everyDay` label passed in, `[]` → times only. Cases: en and hi; Mon–Sat; Mon–Wed, Fri; all days; no days; 10:30 opening
- [X] T016 [US2] Add the partner group to `apps/web/src/components/shell/Footer.tsx` (server component; contracts/ui.md § Footer): shown when `chrome.institute` isn't null, beside the site's contact; lines for label, name, address, `formatHours`, WhatsApp (`whatsapp_href`, plain `<a>`) and phone (`tel:`), each only when set; pass `chrome.institute` from `apps/web/src/components/shell/SiteShell.tsx`; tokens only; no change to `contactLinks()` for the site's own contact (FR-012)
- [X] T017 [US2] Write `apps/web/e2e/footer-institute.spec.ts`: footer on `/` shows "Our partner institute", "Shreeji Tutorials", the address, "10 am – 8 pm", WhatsApp href `https://wa.me/919468739118?text=…`; `/hi` shows the Hindi label and name; the site's own contact links are unchanged

**Checkpoint**: commit `feat: partner institute contact in settings and footer (016 US2)`.

## Phase 5: User Story 3 - Visitors find Shreeji Tutorials from anywhere on the site (P2)

**Goal**: header/Menu link and hero button, hidden until `/institute` is live. **Independent test**: publish and unpublish the draft institute page; watch the three links appear and disappear.

- [X] T018 [US3] Seed the header menu item "Shreeji Tutorials" / Hindi as a page link to the `InstitutePage` (between Answers and Donate) in `apps/api/cms/seed_content.py` and `setup_site`; drop `/institute` from `PRIMARY_NAV` in `apps/web/src/config/nav.ts` (research R6)
- [X] T019 [US3] Write `apps/api/institute/tests/test_page.py` (extends T004): with the page a draft, `/api/v1/cms/site/` `navigation` has no `/institute` item, the home body's hero secondary CTA and band button 1 are omitted, `/api/v1/cms/pages/resolve/?path=/institute` is 404, `/api/v1/cms/pages/paths/` lacks it; after `save_revision().publish()` all four are present and `revalidate.schedule` was called; after unpublish they are gone again
- [X] T020 [US3] Include `InstitutePage` wherever `StandardPage` is listed for public reach: `PagePathsView` / `paths_payload()` in `apps/api/cms/api.py` (`.type(HomePage, StandardPage, LegalPage, InstitutePage)`), `apps/api/sharing/sitemap.py`, `apps/api/sharing/cards.py`; confirm the CMS preview renders it (`apps/api/cms/views.py` `PreviewView`); tests in `apps/api/sharing/tests/` (in sitemap and card only when live)
- [X] T021 [P] [US3] Write `apps/web/tests/unit/menu-order.test.ts`, then add `menuOrder(items: NavItem[]): NavItem[]` to `apps/web/src/config/nav.ts` (items with href `/institute`, then `/donate`, first; the rest in order) and use it in `apps/web/src/components/shell/SiteShell.tsx` for the Menu's items only (server side; `MenuSheet`, `NavLinks`, `MobileTabBar` source unchanged — if `MobileTabBar` passes its `navItems` to the sheet, pass it the ordered list)
- [X] T022 [US3] Write `apps/web/e2e/institute-links.spec.ts`: on the seeded site (draft page) the header, hero and band have no Shreeji Tutorials link and `/institute` returns the not-found page; at 360 × 740 the Menu's first item is Donate and the tab bar shows Home, Courses, Answers, My Learning, Menu; (publish/unpublish is covered by T019 to keep parallel E2E free of shared-state races)

**Checkpoint**: commit `feat: Shreeji Tutorials navigation, hidden until the page is live (016 US3)`.

## Phase 6: User Story 4 - Donations are easy to find but never in the way (P2)

**Goal**: small, predictable donation prompts. **Independent test**: find Donate from home, a course, a lesson and the Menu; measure the strip; finish a course's last lesson.

- [X] T023 [P] [US4] Create `apps/web/src/components/donations/SupportLine.tsx` (server component, no client code, fixed size): one line `donate.supportLine.text` + link `donate.supportLine.cta` → `/donate` (`Link` from `@/i18n/navigation`, `prefetch={false}`), `data-testid="support-line"`; render it on the lesson page `apps/web/src/app/[locale]/(site)/courses/[course]/[lesson]/page.tsx` where the "Next lesson" link would be when `next` is null
- [X] T024 [US4] Write `apps/web/e2e/donations-placement.spec.ts`: on `/` the compact card (`upi_donation`) sits right before the FAQ, has no QR (`role="img"`) and no amounts, and its height ≤ the height of the featured-courses card row at 360 and 1280 px (skip the comparison with a note if the seed has no featured courses); the last lesson of `algebra-basics` shows `support-line` linking to `/donate`, other lessons don't; the course page still shows `support-card`; Donate is in the header (desktop), the Menu (phone) and the footer; no `dialog` or `[role=dialog]` is open after load and after scrolling

**Checkpoint**: commit `feat: donation placement on home and the last lesson (016 US4)`.

## Phase 7: User Story 5 - The Owner decides on the redesign library with measured numbers (P2)

**Goal**: ADR-0015 with reproducible numbers; no Mantine in the app. **Independent test**: run `just mantine-measure` on the CI stack; read the ADR; `git diff main -- apps/web/package.json` is empty.

- [X] T025 [P] [US5] Write `apps/web/tests/unit/no-mantine.test.ts` (contracts/mantine-measurement.md § Guard): fails if `apps/web/package.json` lists any `@mantine/` package or any file under `apps/web/src` imports one
- [X] T026 [US5] Create `scripts/experiments/mantine/variant-a.patch`, `variant-b.patch`, `variant-c.patch` (research R8: A = `MantineProvider` in the locale layout and `@mantine/core/styles.css` on every page; B = layered base styles on every page, provider only in route layouts that would use Mantine; C = provider and styles only in the route groups `/me`, `/auth`, `/answers/ask`, `/donate/tell-us`), each also rendering one Mantine `Button` on a page of its scope so the code isn't tree-shaken away; keep them applying cleanly to `HEAD`
- [X] T027 [US5] Create `scripts/experiments/mantine/measure.sh` and the `just mantine-measure runs="5"` recipe in `justfile` (contracts/mantine-measurement.md § Command): refuse to run outside the CI stack; throwaway worktree outside the repo; exact pinned `@mantine/core` and `@mantine/hooks` versions (current stable at the time of writing, recorded in the script); base + A/B/C; Lighthouse real throttling via `apps/web/lighthouserc.lcp.json` on `/` and `/hi`; print and write `.verify/mantine-measure.tsv` (variant, page, script_B, style_B, lcp_median_ms, cls_max, runs); remove the worktree on exit (trap)
- [X] T028 [US5] Run `just mantine-measure` on the CI stack (dev PC `moc-ci` WSL or the gate toolbox) and write `docs/adr/0015-mantine-public-site.md` (status Proposed; sections of contracts/mantine-measurement.md § ADR-0015: context, measurements with date/commit/version/runs, options A/B/C against the 153,600 B home budget, recommendation and proposed budget, consequences for the adoption slice)

**Checkpoint**: commit `docs: measure Mantine and propose ADR-0015 (016 US5)`.

> **Done 2026-12-02.** Measured on `moc-ci` 2026-11-30 (`ea68271`, Mantine 9.8.2). The Owner then chose shadcn/ui, so the
> ADR is `docs/adr/0015-public-ui-library.md`, status **Accepted** (not "Mantine on the public site", Proposed).

> **T028 is owed on the dev PC (2026-11-28).** The Linux laptop has no Docker, so `just mantine-measure` refuses
> to run there (by design). All three patches apply to `HEAD` and build with Mantine 9.8.2, and the guard fails on
> a patched tree. Advisory local script sizes (gzip, `scripts/home-js.mjs`, not Lighthouse): base `/` 189,241 B;
> A `/` +15,331 B; B and C `/` +0 B; `/me` +22.6 KB for all three. Write ADR-0015 from the CI-stack numbers only.

## Phase 8: Polish & cross-cutting

- [X] T029 [P] Docs: `docs/03-domain-model.md` (§ Institute: `InstitutePage`, `PartnerInstitute`), `docs/06-cms-blocks.md` ("Status (slice 016)": `LinkBlock` WhatsApp target, the band composition), `CLAUDE.md` new § "Home & partner institute (slice 016)" (rules: institute links point at the `InstitutePage` and hide while it's a draft; WhatsApp URLs only from `institute.api`; contact only in the Partner institute record; no Mantine until ADR-0015 is accepted and the adoption slice removes the guard)
- [X] T030 Run `/ui-review /` in en and hi (light and dark, 360 and 1280 px); if the four band blocks don't read as one band, replace them with one `PartnerBand` block via `/new-cms-block PartnerBand` (research R4 fallback) and update T009's composition and tests
- [X] T031 Run `just verify` and `just lcp-compare` (home `/` and `/hi`); record home script bytes (target: unchanged from ~153,563 B), LCP and CLS in `specs/016-public-redesign-home/validation.md` (format: `specs/005-learner-progress/validation.md` § CI); if script bytes grew, find and remove the cause rather than raising the budget
- [ ] T032 Set slice 016 to ✅ in `docs/08-slice-roadmap.md` once CI (or the backup gate) is green; then `/slice-wrapup`

## Dependencies

- Setup (T001–T002) → Foundational (T003–T007) → stories.
- US1 (T008–T012) needs T005 (WhatsApp href) and T007 (content, draft page). It is the MVP.
- US2 (T013–T017) needs T003, T005, T006; independent of US1 except that its E2E reads the seeded record (T007).
- US3 (T018–T022) needs T004 and T007; T019 also checks the band's button from T009.
- US4 (T023–T024) needs only Setup (T002 strings); its E2E reads the US1 composition (T009).
- US5 (T025–T028) is independent of all other stories; T028 needs the CI stack.
- Polish (T029–T032) last; T030 can change T009.

## Parallel examples

- Setup: T001 beside T002.
- Foundational: T004 beside T005 once T003 exists.
- US2: T015 (formatter) beside T013/T014.
- US3: T021 beside T019/T020.
- US4: T023 beside any US2/US3 work.
- US5: T025, T026 beside everything; T027 after T026.

## Implementation strategy

MVP = Setup + Foundational + US1: the home page introduces Shreeji Tutorials with a working WhatsApp button, which is the
owner's main request. Then US2 (contact in one place), US3 (navigation), US4 (donations), US5 (Mantine record; can start
any time on the CI stack), Polish. Commit per story, `just verify --fast` while iterating and `just verify` at each
checkpoint, then `/slice-wrapup`.

## Phase 9: Convergence

- [X] T033 Correct `contracts/site-api.md` § resolve: a live `InstitutePage` is served with `page_type: "standard"` (the existing enum and catch-all route), not `"institute.InstitutePage"` per contracts/site-api.md (contradicts)

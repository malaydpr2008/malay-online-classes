# Tasks: Donations + Goals/About (Slice 009)

**Input**: `specs/009-donations-goals-about/` (spec, plan, research, data-model, contracts, quickstart)

**Tests**: required by constitution III and the plan's acceptance table. Domain tests are written before or alongside the code.

**Format**: `- [ ] Tnnn [P] [USx] description with path`. `[P]` means it can run in parallel (different files, no unfinished dependency).

## Phase 1: Setup

- [X] T001 Create the `donations` app (`apps/api/donations/` with `apps.py`, `models.py`, `tests/`, `tests/conftest.py` clearing the cache), add it to `INSTALLED_APPS` and the throttle scope `"donation": "5/hour"` in `apps/api/config/settings/base.py`, and mount `donations.urls` under `/api/v1/donations/` in `apps/api/config/urls.py`
- [X] T002 [P] Add to `cms.SiteSettings` in `apps/api/cms/models.py`: `upi_payee_name` Char(60) blank, `upi_note` Char(50) blank with default "Donation to Malay Online Classes" and a validator allowing only "ASCII letters, digits, spaces and `.,-`", `upi_prefill_amounts` Boolean default False ("Prefill amounts in payment links"); group the four UPI fields in a "Donations (UPI)" `MultiFieldPanel`; audit-log changes with `auditlog.register(SiteSettings, include_fields=["upi_vpa", "upi_payee_name", "upi_note", "upi_prefill_amounts"])` in `apps/api/cms/apps.py` (constitution VI: changing the UPI ID redirects donations) and a test in `apps/api/cms/tests/` that a VPA change creates a log entry with the actor; `just makemigrations`
- [X] T003 [P] Add `jsqr` as a devDependency in `apps/web/package.json` (exact version), run `just dev-up` so the dev container gets it
- [X] T004 [P] Add the `touch` custom variant (`@media (hover: none) and (pointer: coarse)`) and a `logo-mono` utility (greyscale + opacity, colour on `:hover`/`:focus-visible`, always colour under `(hover: none)`, no transition under `prefers-reduced-motion`) in `apps/web/src/styles/` (where Tailwind v4 custom variants live today)
- [X] T005 [P] Add the plan § en/hi strings (`blocks.upi`, `blocks.goals`, `blocks.logos`, `donate.support`, `donate.tellUs`) to `apps/web/messages/en.json` and `hi.json`; `just i18n-check`
- [X] T006 [P] Extend the ESLint `no-restricted-imports` group in `apps/web/eslint.config.*` so `src/blocks/**` and `src/components/shell/**` can't import `@/components/donations/client/*` or `@/lib/donations` (routes are covered by the guard test); the guard test `apps/web/tests/unit/donations-guards.test.ts` (only `app/[locale]/donate/tell-us` may import the island) is written in T024, once the island exists

## Phase 2: Foundational (blocks all stories)

- [X] T007 Write `apps/api/donations/tests/test_upi.py` and implement `apps/api/donations/upi.py` (research R2, R3, R7): `upi_payload(settings) -> UpiPayload | None` (None when `upi_vpa` is blank); `link` = `upi://pay?pa={vpa}&pn={payee}&cu=INR&tn={note}` with RFC 3986 quoting (`%20` for spaces, UTF-8, `@` literal in `pa`), payee fallback "Malay Online Classes"; `qr_text == link`; `amount_link(payload, rupees)` adds `am={rupees}.00`; `IOS_APPS` = gpay `gpay://upi/pay?`, phonepe `phonepe://pay?`, paytm `paytmmp://pay?`, other = generic link, all with the same query and never an amount. Tests: exact URIs, encoding of `&`, spaces and Hindi, no `am` anywhere when prefill is off, `am=500.00` on amount links when on, QR text never has `am`
- [X] T008 Expose `settings.upi` (`UpiPayload | null`) in the site chrome: `apps/api/cms/api.py` and `apps/api/cms/serializers.py` (typed serializer so OpenAPI has `UpiPayload`); test in `apps/api/cms/tests/` (null without VPA; fields with VPA); `just gen-client`; read it in `apps/web/src/lib/cms.ts` types if needed

**Checkpoint**: `just verify --fast` green; `/api/v1/cms/site/` shows `settings.upi` after setting a VPA.

## Phase 3: User Story 1 - A Donor pays through UPI from the donation card (P1) 🎯 MVP

**Goal**: `/donate` shows a working UPI card. **Independent test**: set a VPA, open `/donate` on desktop, Pixel and iPhone emulation; check links, QR decode, Copy.

- [X] T009 [US1] Use `/new-cms-block UpiDonation` to create block #24 `UpiDonationBlock` in `apps/api/cms/blocks/upi_donation.py` (`variant` full|compact, `heading` ≤ 120 default "", `appeal` Text ≤ 300 default "", `amounts` ListBlock of IntegerBlock "1–100000", 0–6 items) whose `get_api_representation` adds `upi` (from `SiteSettings.load()` via `donations.upi`), `amounts[{rupees, link|null}]` (link only when prefill is on), `donate_href`, `tell_us_href`; register it in the page stream (not the lesson subset); tests in `apps/api/cms/tests/test_blocks_009.py` (representation with/without VPA, prefill on/off)
- [X] T010 [US1] Implement `apps/web/src/blocks/UpiDonation.tsx` (server component, contracts/blocks.md): full and compact variants; amounts as links or hints; pay controls `touch:` only inside `data-enhance="upi"` with `[data-upi-generic]` (visible) and `[data-upi-ios]` (hidden) lists; QR via `uqr` `renderSVG(qr_text, {ecc: "M", border: 4})` inline in a fixed 220 px `bg-white` square (comment why), `role="img"` + `aria-label` (`blocks.upi.qrAlt`), open on non-touch and inside `<details>` on touch; UPI ID in `<code>` inside a `data-enhance="copy"` wrapper with hidden `[data-copy]` button and `[data-status]` polite region (`data-copied`); no-app hint; "I donated — tell us" link with `data-keep-utm`; `upi === null` → full renders nothing, except in CMS preview where it shows the `blocks.upi.missing` notice (preview mode = a new optional `preview` prop threaded from `app/[locale]/cms-preview/page.tsx` through `CmsPageView` and `BlockStream` into `BlockProps`; public routes never set it), compact renders appeal + "Ways to give"; add `suppressHydrationWarning` where the shell script changes elements; register in `blocks/registry.ts`, types in `blocks/types.ts`, fixtures (full, compact, no VPA, prefill on) in `blocks/fixtures.ts`
- [X] T011 [P] [US1] Write `apps/web/tests/unit/upi-qr.test.ts`: render the QR for a sample payload with `uqr` `encode`, rasterise the module matrix to RGBA (4 px per module, 4-module white border), decode with `jsqr` → equals `qr_text`; payload with Hindi payee decodes exactly; output never contains `am=`
- [X] T012 [US1] Add the `upi` handler to `apps/web/src/components/shell/enhance-script.ts` (contracts/blocks.md § shell): iOS test (`/iP(hone|od|ad)/` UA, or `navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1`) hides `[data-upi-generic]` and shows `[data-upi-ios]`; copies `utm_source|utm_medium|utm_campaign` from `location.search` onto every `a[data-keep-utm]`; document it in the header comment; tests in `apps/web/tests/unit/enhance-script.test.ts` (iOS UA, iPadOS, Android UA unchanged, UTM copy ignores other params)
- [X] T013 [US1] Create `donations.DonatePage` in `apps/api/donations/models.py` (`BasePage` body/SEO fields, `parent_page_types = ["cms.HomePage"]`, `subpage_types = []`, `max_count_per_parent = 1`, slug must be `donate`); exempt it from `reserved_slug_error` in `apps/api/cms/models.py` (only this type may use `donate`); make the page resolve through the existing `/api/v1/cms/pages/resolve/` like other pages; `apps/api/donations/site_setup.py` `ensure_donate_page()` (live English page + live Hindi translation via `cms.site_setup.ensure_translation`, idempotent); tests `apps/api/donations/tests/test_site_setup.py` (idempotent, hi translation, other page types can't take `donate`, second DonatePage refused); add `DonatePage` to the CMS page types in `apps/api/sharing/sitemap.py` (`.type(HomePage, StandardPage, LegalPage)`) and `apps/api/sharing/cards.py` (`.type(StandardPage, LegalPage)`) so `/donate` is in the sitemap and gets a preview card, with tests in `apps/api/sharing/tests/`; `just makemigrations`
- [X] T014 [US1] Create `apps/web/src/app/[locale]/donate/page.tsx`: `revalidate = 300`, reads `getPage("/donate", locale)` (cms tag), `notFound()` when missing, renders `BlockStream` with the page body and the Hindi fallback notice like the catch-all route, `generateMetadata` via `pageMetadata()` with the API's `seo`, `translations` and `fallback`; make sure the CMS preview route renders `DonatePage` too
- [X] T015 [US1] Create `apps/api/donations/management/commands/seed_donations.py` (dev/CI only; this story: UPI settings only, VPA `test@upi`, payee "Malay Online Classes"; `--no-vpa` clears the VPA for the missing-VPA test; idempotent), the `just seed-donations` recipe in `justfile`, and call it from the CI/E2E seed step. Write `apps/web/tests/e2e/donate.spec.ts` (US1 part): desktop shows QR and hides pay controls; Pixel project shows the generic link visible on load (one tap from the page, SC-003) whose `href` equals the API `settings.upi.link`; WebKit iPhone project shows Google Pay / PhonePe / Paytm / Other and hides the generic button; amounts are hints with prefill off (prefill-on and no-VPA rendering are covered by `tests/unit/upi-donation.test.tsx` and the API tests: switching Site settings mid-run would race parallel E2E and ISR); Copy puts the VPA on the clipboard and announces "Copied"; QR has `role="img"` with label and a white surface in dark theme; `/hi/donate` labels in Hindi; axe clean in light and dark

**Checkpoint**: US1 works on its own. `just verify` (has E2E). Commit `feat: UPI donation card and /donate (009 US1)`.

## Phase 4: User Story 2 - Visitors understand the goals and progress (P1)

**Goal**: Donate and About pages tell the story. **Independent test**: seeded `/donate`, `/about`, `/hi/...`, and `/dev/blocks`.

- [X] T016 [P] [US2] Use `/new-cms-block GoalProgress` for block #25 in `apps/api/cms/blocks/goal_progress.py` (`heading`, `goals` 1–4 of `{title ≤ 80, description ≤ 200 default "", target Integer ≥ 1, current Integer ≥ 0}` in rupees) with representation `target_paise`, `current_paise`, `percent` (floor, may exceed 100), `reached`; web `apps/web/src/blocks/GoalProgress.tsx` with `Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", maximumFractionDigits: 0})`, a bar `role="progressbar"` with `aria-valuenow` = min(percent, 100) and `aria-valuetext` "₹12,500 of ₹50,000 (25%)", "Goal reached" text when reached; API tests (0 %, 25 %, 125 %, target 0 refused) and a Vitest render test
- [X] T017 [P] [US2] Use `/new-cms-block InstructorSpotlight` for block #9 in `apps/api/cms/blocks/instructor_spotlight.py` (`variant` single|grid, `source` chosen|all, `instructors` ≤ 12 `SnippetChooserBlock(Instructor)`, `heading`) resolving cards with `courses.api.instructor_ref(full=True)` in the request language via `translation_key`, skipping missing ones, "all" = sort order up to 12; web `apps/web/src/blocks/InstructorSpotlight.tsx` (single large card, grid of cards; renders nothing when empty); tests: Hindi translation used, missing skipped, `user` never in the payload
- [X] T018 [P] [US2] Use `/new-cms-block LogoStrip` for block #30 in `apps/api/cms/blocks/logo_strip.py` (`heading`, `logos` 2–24 of `{image (required), alt Char ≤ 120 required, url URL optional default ""}`, rendition `max-160x64` WebP); web `apps/web/src/blocks/LogoStrip.tsx` with `logo-mono`, explicit width/height, `loading="lazy"`, links `target="_blank" rel="noopener"` with visually hidden `blocks.logos.opensNewTab`; tests: alt required, counts, rendition shape
- [X] T019 [US2] Check block #11 Timeline (`apps/api/cms/blocks/timeline.py`, `apps/web/src/blocks/Timeline.tsx`) against spec US2 scenario 3 (status icon + text in both variants and languages); fix only gaps found and note the result in `research.md` if anything changed
- [X] T020 [US2] Add the About and Donate compositions (en + hi) to `apps/api/cms/seed_content.py` and seed them from `apps/api/cms/management/commands/seed_cms.py`: About `StandardPage` `/about` (heading, rich text, instructor spotlight "all" grid, CTA to `/courses`; no logo strip: the seed never invents partners, Editors add it with real logos); Donate via `ensure_donate_page()` (heading, goal progress 1 goal ₹50,000 with ₹0 raised (honest placeholder: the seed claims nothing), UPI card full with amounts 100/500/1000, timeline done/in progress/planned, FAQ; the supporters wall is added by T028); add "About" (`/about`) to the footer's first column; keep "Donate" in the nav; idempotent; tests in `apps/api/cms/tests/test_seed.py`
- [X] T021 [US2] Write `apps/web/tests/e2e/about.spec.ts` and extend `donate.spec.ts`: seeded `/about`, `/hi/about`, `/donate` render each block, goal text "₹0 of ₹50,000" and bar value, timeline status text, logo links open new tabs, axe clean; extend the `/dev/blocks` gallery E2E to include blocks 9, 24, 25, 30, 35

**Checkpoint**: `just verify`. Commit `feat: goals, instructor spotlight and logo strip blocks with About and Donate pages (009 US2)`.

## Phase 5: User Story 3 - A Donor tells the site about a donation (P2)

**Goal**: optional anonymous report. **Independent test**: submit as Visitor and Learner; find it in the database/admin.

- [X] T022 [US3] Use `/new-api-resource donations DonationIntent` to create the model in `apps/api/donations/models.py` (data-model.md: `amount_paise` PositiveInteger null "100 … 100,000,000", `name` Char(60) blank, `message` Char(280) blank, `show_on_wall` default False, `utm_source`/`utm_medium`/`utm_campaign` Char(100) blank, `flagged` default False, `verified_at`/`verified_by` (SET_NULL), `wall_approved_at`/`wall_approved_by` (SET_NULL), `created_at`, `updated_at`; partial index on `wall_approved_at` not null; ordering `-created_at`; custom permission `review_donationintent`; `__str__` without donor text), `auditlog.register(DonationIntent, include_fields=["amount_paise", "verified_at", "wall_approved_at"])` in `apps.py`; migration 0002 grants `review_donationintent`, `change_donationintent`, `delete_donationintent` to the Admin group
- [X] T023 [US3] Write `apps/api/donations/tests/test_intents.py` and implement `donations.services.create_intent()` (strip text, remove control characters, rupees → paise, `flagged` when name/message has a URL-like token or a blocked word via `engagement.profanity` and `SiteSettings.blocked_words`) plus `serializers.py`, `views.py` (`AllowAny`, `ScopedRateThrottle` scope `donation`, bot trap `website` → 400 `{"code": "rejected"}` and nothing saved, 400 `{"code": "invalid", "fields": …}`, 201 `{"ok": true}`) and `urls.py` (`intents/`); tests: all fields, empty body, amount 0 / negative / 3 decimals / > 1,000,000, name > 60, message > 280, bot trap, throttle 429, flagging, Visitor and signed-in with CSRF, the model's field list has no user/email/IP field; `extend_schema` + `just gen-client`
- [X] T024 [US3] Create `apps/web/src/lib/donations.ts` (`reportDonation()` via `browserApi()`) and `apps/web/src/components/donations/client/TellUsForm.tsx` (labels as props; amount, name, message, wall checkbox with note, hidden `website` field off-screen with `tabIndex={-1}` and `autocomplete="off"`, UTM read from `location.search` at submit, field errors from the API, thank-you state, 429 → `donate.tellUs.later`); page `apps/web/src/app/[locale]/donate/tell-us/page.tsx` (server: title, intro, labels from `getTranslations("donate.tellUs")`, `noindex` metadata, link back to `/donate`)
- [X] T025 [US3] Extend `apps/web/tests/e2e/donate.spec.ts`: "I donated — tell us" from `/donate?utm_source=whatsapp` carries the UTM; submit with fields → thanks; empty submit → thanks; invalid amount shows the field error; stubbed 429 shows "Please try again later."; axe clean; Hindi labels on `/hi/donate/tell-us`

**Checkpoint**: `just verify`. Commit `feat: donation reports (009 US3)`.

## Phase 6: User Story 4 - An Admin reviews reports and runs the supporters wall (P2)

**Goal**: Admin queue + public wall. **Independent test**: reports in every state; Admin vs Editor; wall output.

- [X] T026 [US4] Write `apps/api/donations/tests/test_services.py` and implement in `apps/api/donations/services.py`: `verify(intent_id, actor, amount_paise=None)` (idempotent, optional correction), `approve_for_wall(intent_id, actor)` (refuses with a clear error unless `show_on_wall` and `name`), `remove_from_wall(intent_id, actor)`; each does a locked read (`select_for_update`) then `save()` so auditlog records actor and change; tests include audit entries
- [X] T027 [US4] Write `apps/api/donations/tests/test_wall.py` and implement `apps/api/donations/selectors.py` `wall(limit)` → `[{name, message, month}]` (opted in, named, approved; newest approval first; `month` = `YYYY-MM` in Asia/Kolkata) and `apps/api/donations/signals.py` (on save/delete, schedule `cms.revalidate.schedule()` only when the row's wall visibility changed or an on-wall row was deleted); tests: eligibility matrix, order, limit, payload keys exactly `{name, message, month}`, revalidation scheduled only when visibility changes
- [X] T028 [US4] Use `/new-cms-block SupportersWall` for block #35 in `apps/api/cms/blocks/supporters_wall.py` (`heading`, `limit` 6–60 default 24; representation `entries` from `donations.selectors.wall`) and `apps/web/src/blocks/SupportersWall.tsx` (list of name, message, localized month; renders nothing when empty); add the wall (heading, limit 24) after the timeline in the Donate composition in `apps/api/cms/seed_content.py` (en + hi) and its seed test
- [X] T029 [US4] Write `apps/api/donations/tests/test_admin.py` and implement `apps/api/donations/wagtail_hooks.py` (research R9, slice 006 pattern): `SnippetViewSet` "Donations" (menu icon, Admin-only via a permission policy on `donations.review_donationintent`), list columns (date, amount ₹, name, message excerpt, wall choice, flagged, verified, on wall), filters (verified, unverified, waiting for wall approval, on wall, flagged), no create, edit form with `amount` only and donor text read-only, bulk actions "Mark verified", "Approve for wall", "Remove from wall" calling `services` (skipping and reporting ineligible rows); tests: Admin list/filter/actions, Content Editor and Reviewer get 403 and no menu, staff 2FA policy applies, audit entries visible to Admin
- [X] T030 [US4] Extend `apps/api/donations/management/commands/seed_donations.py` (from T015) with 12 reports across states, incl. 2 approved for the wall, 1 opted in but unapproved, 1 opted in without a name and 1 flagged; idempotent
- [X] T031 [US4] Extend `apps/web/tests/e2e/donate.spec.ts`: approved seed entries appear on `/donate` wall, unapproved and unnamed do not, the wall section contains no "₹" amount

**Checkpoint**: `just verify`. Commit `feat: donations admin queue and supporters wall (009 US4)`.

## Phase 7: User Story 5 - A gentle donation prompt on home and course pages (P3)

**Goal**: compact card on home, support card on courses. **Independent test**: home and a course page on phone and desktop; budgets.

- [X] T032 [US5] Add a compact `UpiDonationBlock` before the FAQ in the default home composition in `apps/api/cms/seed_content.py` (en + hi appeal); test in `apps/api/cms/tests/test_seed.py` (order)
- [X] T033 [P] [US5] Create `apps/web/src/components/donations/SupportCard.tsx` (server: `donate.support.*`, link to `/donate` with `prefetch={false}`) and render it after the course content in `apps/web/src/app/[locale]/courses/[course]/page.tsx`
- [X] T034 [US5] Extend `apps/web/tests/e2e/donate.spec.ts`: home (after `seed-cms --force` in the E2E seed) shows the compact card without QR and requests no script whose URL contains `donations` (the budget itself is Lighthouse's job); course page card links to `/donate` and `/hi/donate`; no-VPA compact card has no pay link

**Checkpoint**: `just verify`. Commit `feat: home and course donation prompts (009 US5)`.

## Phase 8: Polish & cross-cutting

- [X] T035 [P] Add `http://127.0.0.1:3100/donate` to `collect.url` in `apps/web/lighthouserc.json`
- [X] T036 [P] Docs: `docs/06-cms-blocks.md` (add #35 Supporters wall to the catalogue, "Status (slice 009)"), `docs/03-domain-model.md` § Donations (fields as built, DonatePage), `docs/05-information-architecture.md` (`/donate/tell-us`), `CLAUDE.md` § Donations (slice 009) with the rules: UPI links only from `donations.upi`, QR on the server, island only on `/donate/tell-us`, wall needs Admin approval, `just seed-donations`
- [ ] T037 Run `just verify` and `just lcp-compare` (home and `/donate`); record JS sizes (home, `/donate/tell-us` island gzip) and the report submission time (SC-005: median of 20 `POST /api/v1/donations/intents/` from the host, target < 1 s) for `validation.md`
- [ ] T038 Real-device acceptance at wrap-up (research R14): production build, real VPA in Site settings, `just share-tunnel`; owner checks Android (generic button, amounts with prefill on and off) and iPhone (each app button, Other) to the payment screen, and scans the laptop QR with ≥ 3 apps in light and dark theme; record in `specs/009-donations-goals-about/validation.md`; `just share-tunnel down`; restore settings

## Dependencies

- Setup (T001–T006) → Foundational (T007–T008) → stories.
- US1 (T009–T015) first: it creates `DonatePage`, `/donate` and the card used by US2's seed and US5.
- US2 depends on US1 (T013 page, T009 block) for the Donate composition; its blocks T016–T018 are independent of US1.
- US3 depends on Setup only (T022–T025), but its link lives on the US1 card.
- US4 depends on US3 (the model); T028 also adds the wall to the Donate composition seeded in US2.
- US5 depends on US1 (compact variant).

## Parallel examples

- Setup: T002, T003, T004, T005, T006 together.
- US1: T011 (QR test) beside T012 (shell handler) once T010 exists.
- US2: T016, T017, T018 together (separate block files).
- US5: T033 beside T032.

## Implementation strategy

MVP = Setup + Foundational + US1: a Donate page with a working UPI card, which already meets the roadmap acceptance.
Then US2 (content), US3 + US4 (reports and wall), US5 (prompts), Polish. Commit per story, `just verify --fast` while
iterating and `just verify` at each checkpoint, then `/slice-wrapup`.

## Phase 9: Convergence

- [X] T039 Render `SupportCard` after the content of the masterclass landing `apps/web/src/app/[locale]/masterclass/[course]/page.tsx` (a masterclass is a course) and cover it in `apps/web/e2e/donate.spec.ts` per FR-022 (partial)
- [X] T040 Add Hindi translations of the donation API's field errors (`donations/serializers.py` gettext strings) to `apps/api/locale/hi/LC_MESSAGES/django.po` and compile them per plan § en/hi strings (partial) — resolved by decision: the API has no translation catalogue yet and the web never shows API error text (it shows its own en/hi messages per field), so a first gettext toolchain for invisible strings is not worth it now; recorded in `validation.md`
- [X] T041 Test that an Admin can delete a report from the Donations admin (audit-logged) and a Content Editor can't, in `apps/api/donations/tests/test_admin.py`, per contracts/permissions.md (partial)
- [ ] T042 Record in `validation.md` that the About seed has no partner strip (the seed never invents organisations; Editors add block #30 with real partners) per FR-020 (contradicts)
